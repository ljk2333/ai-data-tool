import pandas as pd


LEVEL_ORDER = ["A", "B", "C", "D"]


def get_quality_level(score: float) -> str:
    if score >= 90:
        return "A"
    elif score >= 75:
        return "B"
    elif score >= 60:
        return "C"
    return "D"


def downgrade_level(current_level: str, max_level: str) -> str:
    current_idx = LEVEL_ORDER.index(current_level)
    max_idx = LEVEL_ORDER.index(max_level)
    return LEVEL_ORDER[max(current_idx, max_idx)]


def normalize_value(value):
    if pd.isna(value):
        return None
    if isinstance(value, bool):
        return str(value).strip().lower()
    return str(value).strip().lower()


def detect_dataset_profile(df: pd.DataFrame) -> dict:
    cols = set(df.columns)

    # Titanic 规则
    if {"survived", "pclass", "sex", "age", "fare", "embarked"}.issubset(cols):
        return {
            "name": "Titanic Passenger Data",
            "critical_columns": ["survived", "pclass", "sex", "age", "fare", "embarked"],
            "rules": [
                {"column": "survived", "type": "enum", "allowed": [0, 1], "desc": "生存标记应为 0 或 1"},
                {"column": "pclass", "type": "enum", "allowed": [1, 2, 3], "desc": "船舱等级应为 1/2/3"},
                {"column": "sex", "type": "enum", "allowed": ["male", "female"], "desc": "性别字段应为 male/female"},
                {"column": "age", "type": "range", "min": 0, "max": 100, "desc": "年龄应在 0~100"},
                {"column": "fare", "type": "min", "min": 0, "desc": "票价不应为负数"},
                {"column": "sibsp", "type": "min", "min": 0, "desc": "兄弟姐妹/配偶数量不应为负"},
                {"column": "parch", "type": "min", "min": 0, "desc": "父母/子女人数不应为负"},
                {"column": "embarked", "type": "enum", "allowed": ["C", "Q", "S"], "desc": "登船港口应为 C/Q/S"},
            ],
            "cross_rules": [
                {
                    "name": "survived_alive_consistency",
                    "type": "pair_map",
                    "left": "survived",
                    "right": "alive",
                    "mapping": {"0": "no", "1": "yes"},
                    "desc": "survived 与 alive 应保持一致"
                },
                {
                    "name": "pclass_class_consistency",
                    "type": "pair_map",
                    "left": "pclass",
                    "right": "class",
                    "mapping": {"1": "first", "2": "second", "3": "third"},
                    "desc": "pclass 与 class 应保持一致"
                },
                {
                    "name": "embarked_town_consistency",
                    "type": "pair_map",
                    "left": "embarked",
                    "right": "embark_town",
                    "mapping": {"c": "cherbourg", "q": "queenstown", "s": "southampton"},
                    "desc": "embarked 与 embark_town 应保持一致"
                },
                {
                    "name": "adult_male_sex_consistency",
                    "type": "conditional_equals",
                    "when_column": "adult_male",
                    "when_equals": True,
                    "then_column": "sex",
                    "then_equals": "male",
                    "desc": "adult_male 为 True 时，sex 应为 male"
                },
                {
                    "name": "adult_male_who_consistency",
                    "type": "conditional_equals",
                    "when_column": "adult_male",
                    "when_equals": True,
                    "then_column": "who",
                    "then_equals": "man",
                    "desc": "adult_male 为 True 时，who 应为 man"
                },
            ]
        }

    # WSN / 传感器类规则
    if {"Residual_Energy", "Detection_Accuracy"}.issubset(cols):
        return {
            "name": "Wireless Sensor / WSN Data",
            "critical_columns": ["Node_ID", "Residual_Energy", "Detection_Accuracy"],
            "rules": [
                {"column": "Residual_Energy", "type": "min", "min": 0, "desc": "剩余能量不应小于 0"},
                {"column": "Detection_Accuracy", "type": "range", "min": 0, "max": 100, "desc": "检测精度应在 0~100"},
                {"column": "Temperature", "type": "range", "min": -40, "max": 100, "desc": "温度应在合理范围"},
                {"column": "Humidity", "type": "range", "min": 0, "max": 100, "desc": "湿度应在 0~100"},
                {"column": "Energy_Consumption", "type": "min", "min": 0, "desc": "能耗不应为负数"},
            ],
            "cross_rules": [
                {
                    "name": "energy_consistency",
                    "type": "less_equal",
                    "left": "Residual_Energy",
                    "right": "Initial_Energy",
                    "desc": "剩余能量不应大于初始能量"
                }
            ]
        }

    return {
        "name": "Generic CSV Dataset",
        "critical_columns": [],
        "rules": [],
        "cross_rules": []
    }


def evaluate_single_field_rules(df: pd.DataFrame, rules: list):
    violations_by_column = {}
    invalid_row_mask = pd.Series(False, index=df.index)

    for rule in rules:
        col = rule["column"]
        if col not in df.columns:
            continue

        series = df[col]
        non_null = series.notna()
        invalid_mask = pd.Series(False, index=df.index)

        if rule["type"] == "range":
            invalid_mask = non_null & ((series < rule["min"]) | (series > rule["max"]))

        elif rule["type"] == "min":
            invalid_mask = non_null & (series < rule["min"])

        elif rule["type"] == "enum":
            allowed = set(str(x).strip().lower() for x in rule["allowed"])
            invalid_mask = non_null & (~series.astype(str).str.strip().str.lower().isin(allowed))

        violations_by_column[col] = int(invalid_mask.sum())
        invalid_row_mask = invalid_row_mask | invalid_mask

    return violations_by_column, invalid_row_mask


def evaluate_cross_field_rules(df: pd.DataFrame, cross_rules: list):
    violations_by_column = {}
    invalid_row_mask = pd.Series(False, index=df.index)
    violation_details = []

    for rule in cross_rules:
        invalid_mask = pd.Series(False, index=df.index)

        if rule["type"] == "pair_map":
            left = rule["left"]
            right = rule["right"]
            if left not in df.columns or right not in df.columns:
                continue

            left_norm = df[left].apply(normalize_value)
            right_norm = df[right].apply(normalize_value)

            mapping = {str(k).strip().lower(): str(v).strip().lower() for k, v in rule["mapping"].items()}
            expected_right = left_norm.map(mapping)

            # 只有左右字段都非空时才做一致性比较
            comparable = left_norm.notna() & right_norm.notna() & expected_right.notna()
            invalid_mask = comparable & (right_norm != expected_right)

            count = int(invalid_mask.sum())
            if count > 0:
                violations_by_column[left] = violations_by_column.get(left, 0) + count
                violations_by_column[right] = violations_by_column.get(right, 0) + count
                violation_details.append(f"{rule['desc']}：{count} 行")

        elif rule["type"] == "conditional_equals":
            when_col = rule["when_column"]
            then_col = rule["then_column"]
            if when_col not in df.columns or then_col not in df.columns:
                continue

            when_expected = normalize_value(rule["when_equals"])
            then_expected = normalize_value(rule["then_equals"])

            when_actual = df[when_col].apply(normalize_value)
            then_actual = df[then_col].apply(normalize_value)

            triggered = when_actual == when_expected
            invalid_mask = triggered & (then_actual != then_expected)

            count = int(invalid_mask.sum())
            if count > 0:
                violations_by_column[when_col] = violations_by_column.get(when_col, 0) + count
                violations_by_column[then_col] = violations_by_column.get(then_col, 0) + count
                violation_details.append(f"{rule['desc']}：{count} 行")

        elif rule["type"] == "less_equal":
            left = rule["left"]
            right = rule["right"]
            if left not in df.columns or right not in df.columns:
                continue

            comparable = df[left].notna() & df[right].notna()
            invalid_mask = comparable & (df[left] > df[right])

            count = int(invalid_mask.sum())
            if count > 0:
                violations_by_column[left] = violations_by_column.get(left, 0) + count
                violations_by_column[right] = violations_by_column.get(right, 0) + count
                violation_details.append(f"{rule['desc']}：{count} 行")

        invalid_row_mask = invalid_row_mask | invalid_mask

    return violations_by_column, invalid_row_mask, violation_details


def merge_violation_counts(base: dict, extra: dict) -> dict:
    merged = dict(base)
    for k, v in extra.items():
        merged[k] = merged.get(k, 0) + v
    return merged


def detect_numeric_outliers(df: pd.DataFrame) -> dict:
    outlier_counts = {}
    numeric_cols = df.select_dtypes(include=["number"]).columns

    for col in numeric_cols:
        series = df[col].dropna()

        # 排除枚举/低唯一值数值列，避免把正常分类列当异常值
        if len(series) < 4 or series.nunique() <= 5:
            outlier_counts[col] = 0
            continue

        q1 = series.quantile(0.25)
        q3 = series.quantile(0.75)
        iqr = q3 - q1

        if iqr == 0:
            outlier_counts[col] = 0
            continue

        lower = q1 - 1.5 * iqr
        upper = q3 + 1.5 * iqr
        count = ((series < lower) | (series > upper)).sum()
        outlier_counts[col] = int(count)

    return outlier_counts


def build_issue_summary(
    duplicate_rows: int,
    critical_missing_rows: int,
    missing_values: dict,
    rule_violations_by_column: dict,
    cross_rule_details: list
) -> list:
    summary = []

    if duplicate_rows > 0:
        summary.append(f"发现 {duplicate_rows} 条重复记录，建议优先执行去重。")

    if critical_missing_rows > 0:
        summary.append(f"共有 {critical_missing_rows} 行存在关键字段缺失，建议谨慎处理关键字段缺失记录。")

    missing_fields = sorted(
        [(k, v) for k, v in missing_values.items() if v > 0],
        key=lambda x: x[1],
        reverse=True
    )
    if missing_fields:
        top_missing = "、".join([f"{k}（{v}）" for k, v in missing_fields[:3]])
        summary.append(f"缺失最严重字段：{top_missing}。")

    violation_fields = sorted(
        [(k, v) for k, v in rule_violations_by_column.items() if v > 0],
        key=lambda x: x[1],
        reverse=True
    )
    if violation_fields:
        top_violation = "、".join([f"{k}（{v}）" for k, v in violation_fields[:3]])
        summary.append(f"规则违规重点字段：{top_violation}。")

    if cross_rule_details:
        summary.extend(cross_rule_details[:3])

    if not summary:
        summary.append("未发现显著质量问题，数据整体较干净。")

    return summary


def build_recommended_actions(analysis: dict) -> list:
    actions = []

    if analysis["duplicate_rows"] > 0:
        actions.append("删除重复记录")
    if analysis["critical_missing_rows"] > 0:
        actions.append("优先处理关键字段缺失记录")
    if analysis["rule_violation_rows"] > 0:
        actions.append("移除领域规则违规记录")
    if not actions:
        actions.append("保留当前数据，仅做结果归档")

    return actions


def analyze_dataframe(df: pd.DataFrame) -> dict:
    rows = len(df)
    cols = len(df.columns)

    missing_values = df.isnull().sum().to_dict()
    duplicate_rows = int(df.duplicated().sum())
    column_types = df.dtypes.astype(str).to_dict()

    profile = detect_dataset_profile(df)
    critical_columns = [c for c in profile["critical_columns"] if c in df.columns]

    if critical_columns:
        critical_missing_mask = df[critical_columns].isnull().any(axis=1)
        critical_missing_rows = int(critical_missing_mask.sum())
    else:
        critical_missing_rows = 0

    single_rule_counts, single_invalid_mask = evaluate_single_field_rules(df, profile["rules"])
    cross_rule_counts, cross_invalid_mask, cross_rule_details = evaluate_cross_field_rules(df, profile["cross_rules"])

    rule_violations_by_column = merge_violation_counts(single_rule_counts, cross_rule_counts)
    invalid_row_mask = single_invalid_mask | cross_invalid_mask
    rule_violation_rows = int(invalid_row_mask.sum())

    outlier_counts = detect_numeric_outliers(df)

    total_cells = rows * cols if rows > 0 and cols > 0 else 0
    total_missing = int(df.isnull().sum().sum()) if total_cells > 0 else 0
    total_outliers = sum(outlier_counts.values())

    missing_rate = (total_missing / total_cells * 100) if total_cells > 0 else 0
    duplicate_rate = (duplicate_rows / rows * 100) if rows > 0 else 0
    critical_missing_rate = (critical_missing_rows / rows * 100) if rows > 0 else 0
    rule_violation_rate = (rule_violation_rows / rows * 100) if rows > 0 else 0
    outlier_rate = (total_outliers / rows * 100) if rows > 0 else 0

    # 更有解释力的评分逻辑
    missing_penalty = min(missing_rate * 0.25, 10)
    duplicate_penalty = min(duplicate_rate * 1.2, 25)
    critical_penalty = min(critical_missing_rate * 1.0, 30)
    rule_penalty = min(rule_violation_rate * 1.5, 20)
    outlier_penalty = min(outlier_rate * 0.25, 15)

    quality_score = round(
        max(0, 100 - missing_penalty - duplicate_penalty - critical_penalty - rule_penalty - outlier_penalty),
        2
    )
    quality_level = get_quality_level(quality_score)

    if critical_missing_rate > 10 or duplicate_rate > 10:
        quality_level = downgrade_level(quality_level, "B")
    if critical_missing_rate > 20 or rule_violation_rate > 10:
        quality_level = downgrade_level(quality_level, "C")
    if duplicate_rate > 12 and critical_missing_rate > 15:
        quality_level = downgrade_level(quality_level, "D")

    issue_summary = build_issue_summary(
        duplicate_rows,
        critical_missing_rows,
        missing_values,
        rule_violations_by_column,
        cross_rule_details
    )

    recommended_actions = build_recommended_actions({
        "duplicate_rows": duplicate_rows,
        "critical_missing_rows": critical_missing_rows,
        "rule_violation_rows": rule_violation_rows
    })

    return {
        "rows": rows,
        "cols": cols,
        "profile_name": profile["name"],
        "critical_columns": critical_columns,
        "missing_values": missing_values,
        "duplicate_rows": duplicate_rows,
        "column_types": column_types,
        "outlier_counts": outlier_counts,
        "rule_violations_by_column": rule_violations_by_column,
        "critical_missing_rows": critical_missing_rows,
        "rule_violation_rows": rule_violation_rows,
        "missing_rate": round(missing_rate, 2),
        "duplicate_rate": round(duplicate_rate, 2),
        "critical_missing_rate": round(critical_missing_rate, 2),
        "rule_violation_rate": round(rule_violation_rate, 2),
        "quality_score": quality_score,
        "quality_level": quality_level,
        "chart_labels": list(missing_values.keys()),
        "chart_values": list(missing_values.values()),
        "issue_summary": issue_summary,
        "recommended_actions": recommended_actions,
        "cross_rule_details": cross_rule_details
    }


def clean_dataframe(
    df: pd.DataFrame,
    remove_duplicates: bool = True,
    drop_missing_critical: bool = False,
    remove_invalid: bool = False
):
    cleaned_df = df.copy()
    profile = detect_dataset_profile(cleaned_df)
    critical_columns = [c for c in profile["critical_columns"] if c in cleaned_df.columns]

    duplicate_removed = 0
    critical_missing_removed = 0
    invalid_removed = 0

    if remove_duplicates:
        before = len(cleaned_df)
        cleaned_df = cleaned_df.drop_duplicates()
        duplicate_removed = before - len(cleaned_df)

    if drop_missing_critical and critical_columns:
        before = len(cleaned_df)
        mask = cleaned_df[critical_columns].isnull().any(axis=1)
        cleaned_df = cleaned_df[~mask].copy()
        critical_missing_removed = before - len(cleaned_df)

    if remove_invalid:
        before = len(cleaned_df)
        single_rule_counts, single_invalid_mask = evaluate_single_field_rules(cleaned_df, profile["rules"])
        cross_rule_counts, cross_invalid_mask, _ = evaluate_cross_field_rules(cleaned_df, profile["cross_rules"])
        invalid_mask = single_invalid_mask | cross_invalid_mask
        cleaned_df = cleaned_df[~invalid_mask].copy()
        invalid_removed = before - len(cleaned_df)

    return cleaned_df, {
        "dataset_profile": profile["name"],
        "critical_columns": critical_columns,
        "duplicate_removed": duplicate_removed,
        "critical_missing_removed": critical_missing_removed,
        "invalid_removed": invalid_removed,
        "remove_duplicates": remove_duplicates,
        "drop_missing_critical": drop_missing_critical,
        "remove_invalid": remove_invalid
    }