from flask import Flask, render_template, request, send_file, redirect, url_for
import os
import pandas as pd

from database import init_db, save_task_history, get_all_history
from utils.data_quality import analyze_dataframe, clean_dataframe
from utils.file_ops import (
    ensure_directories,
    save_uploaded_file,
    allowed_csv,
    CSV_UPLOAD_DIR,
    CLEANED_OUTPUT_DIR
)

app = Flask(__name__)

ensure_directories()
init_db()


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/upload_csv", methods=["POST"])
def upload_csv():
    if "file" not in request.files:
        return "没有检测到文件上传"

    file = request.files["file"]

    if file.filename == "":
        return "请选择一个 CSV 文件"

    if not allowed_csv(file.filename):
        return "目前只支持 CSV 文件"

    filename, file_path = save_uploaded_file(file, CSV_UPLOAD_DIR)

    try:
        df = pd.read_csv(file_path)
    except Exception as e:
        return f"读取文件失败: {str(e)}"

    analysis = analyze_dataframe(df)
    preview_data = df.head(10).to_dict(orient="records")
    columns = df.columns.tolist()

    return render_template(
        "csv_preview.html",
        filename=filename,
        tables=preview_data,
        columns=columns,
        analysis=analysis
    )


@app.route("/clean_csv/<filename>", methods=["POST"])
def clean_csv(filename):
    file_path = os.path.join(CSV_UPLOAD_DIR, filename)

    if not os.path.exists(file_path):
        return "文件不存在"

    try:
        df = pd.read_csv(file_path)
    except Exception as e:
        return f"读取文件失败: {str(e)}"

    drop_na = request.form.get("drop_na") == "on"

    analysis_before = analyze_dataframe(df)
    cleaned_df = clean_dataframe(df, drop_na=drop_na)
    analysis_after = analyze_dataframe(cleaned_df)

    output_filename = f"cleaned_{filename}"
    output_path = os.path.join(CLEANED_OUTPUT_DIR, output_filename)
    cleaned_df.to_csv(output_path, index=False, encoding="utf-8-sig")

    save_task_history(
        task_type="csv",
        file_name=filename,
        original_count=len(df),
        processed_count=len(cleaned_df),
        removed_count=len(df) - len(cleaned_df),
        score_before=analysis_before["quality_score"],
        score_after=analysis_after["quality_score"],
        level_before=analysis_before["quality_level"],
        level_after=analysis_after["quality_level"],
        output_file=output_filename
    )

    result_info = {
        "original_rows": len(df),
        "cleaned_rows": len(cleaned_df),
        "removed_rows": len(df) - len(cleaned_df),
        "score_before": analysis_before["quality_score"],
        "score_after": analysis_after["quality_score"],
        "level_before": analysis_before["quality_level"],
        "level_after": analysis_after["quality_level"]
    }

    return render_template(
        "result.html",
        filename=output_filename,
        result_info=result_info,
        analysis_before=analysis_before,
        analysis_after=analysis_after
    )


@app.route("/download/<filename>")
def download_file(filename):
    file_path = os.path.join(CLEANED_OUTPUT_DIR, filename)
    if not os.path.exists(file_path):
        return "文件不存在"
    return send_file(file_path, as_attachment=True)


@app.route("/history")
def history():
    records = get_all_history()
    return render_template("history.html", records=records)


if __name__ == "__main__":
    app.run(debug=True)