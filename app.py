from flask import Flask, render_template, request, send_file, redirect, url_for, session
import os
import pandas as pd
from functools import wraps
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

from database import (
    init_db,
    create_user,
    get_user_by_username,
    save_task_history,
    get_user_history,
    get_user_history_record,
    delete_user_history,
    user_can_access_output
)
from utils.data_quality import analyze_dataframe, clean_dataframe
from utils.file_ops import ensure_directories, allowed_csv, CSV_UPLOAD_DIR, CLEANED_OUTPUT_DIR

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-secret-key-change-me")

ensure_directories()
init_db()


def login_required(view_func):
    @wraps(view_func)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        return view_func(*args, **kwargs)
    return wrapper


def get_user_upload_dir(user_id: int) -> str:
    path = os.path.join(CSV_UPLOAD_DIR, f"user_{user_id}")
    os.makedirs(path, exist_ok=True)
    return path


def get_user_output_dir(user_id: int) -> str:
    path = os.path.join(CLEANED_OUTPUT_DIR, f"user_{user_id}")
    os.makedirs(path, exist_ok=True)
    return path


@app.route("/")
def index():
    return render_template("index.html", logged_in=("user_id" in session))


@app.route("/register", methods=["GET", "POST"])
def register():
    if "user_id" in session:
        return redirect(url_for("index"))

    error = None

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "").strip()
        confirm_password = request.form.get("confirm_password", "").strip()

        if not username or not password:
            error = "用户名和密码不能为空。"
        elif len(username) < 3:
            error = "用户名至少 3 个字符。"
        elif len(password) < 6:
            error = "密码至少 6 个字符。"
        elif password != confirm_password:
            error = "两次输入的密码不一致。"
        elif get_user_by_username(username):
            error = "该用户名已存在。"
        else:
            password_hash = generate_password_hash(password)
            user_id = create_user(username, password_hash)
            session["user_id"] = user_id
            session["username"] = username
            return redirect(url_for("index"))

    return render_template("register.html", error=error)


@app.route("/login", methods=["GET", "POST"])
def login():
    if "user_id" in session:
        return redirect(url_for("index"))

    error = None

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "").strip()

        user = get_user_by_username(username)

        if user is None or not check_password_hash(user["password_hash"], password):
            error = "用户名或密码错误。"
        else:
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            return redirect(url_for("index"))

    return render_template("login.html", error=error)


@app.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/upload_csv", methods=["POST"])
@login_required
def upload_csv():
    if "file" not in request.files:
        return "没有检测到文件上传"

    file = request.files["file"]

    if file.filename == "":
        return "请选择一个 CSV 文件"

    if not allowed_csv(file.filename):
        return "目前只支持 CSV 文件"

    original_filename = secure_filename(file.filename)
    timestamp = datetime.now().strftime("%Y%m%d%H%M%S%f")
    storage_filename = f"{timestamp}_{original_filename}"

    user_upload_dir = get_user_upload_dir(session["user_id"])
    file_path = os.path.join(user_upload_dir, storage_filename)
    file.save(file_path)

    try:
        df = pd.read_csv(file_path)
    except Exception as e:
        return f"读取文件失败: {str(e)}"

    analysis = analyze_dataframe(df)
    preview_data = df.head(10).to_dict(orient="records")
    columns = df.columns.tolist()

    return render_template(
        "csv_preview.html",
        filename=original_filename,
        storage_filename=storage_filename,
        tables=preview_data,
        columns=columns,
        analysis=analysis
    )


@app.route("/clean_csv/<storage_filename>", methods=["POST"])
@login_required
def clean_csv(storage_filename):
    user_upload_dir = get_user_upload_dir(session["user_id"])
    file_path = os.path.join(user_upload_dir, storage_filename)

    if not os.path.exists(file_path):
        return "文件不存在"

    try:
        df = pd.read_csv(file_path)
    except Exception as e:
        return f"读取文件失败: {str(e)}"

    original_filename = request.form.get("original_filename", storage_filename)

    remove_duplicates = request.form.get("remove_duplicates") == "on"
    drop_missing_critical = request.form.get("drop_missing_critical") == "on"
    remove_invalid = request.form.get("remove_invalid") == "on"

    analysis_before = analyze_dataframe(df)

    cleaned_df, cleaning_stats = clean_dataframe(
        df,
        remove_duplicates=remove_duplicates,
        drop_missing_critical=drop_missing_critical,
        remove_invalid=remove_invalid
    )

    analysis_after = analyze_dataframe(cleaned_df)

    user_output_dir = get_user_output_dir(session["user_id"])
    timestamp = datetime.now().strftime("%Y%m%d%H%M%S%f")
    output_filename = f"{timestamp}_cleaned_{secure_filename(original_filename)}"
    output_path = os.path.join(user_output_dir, output_filename)
    cleaned_df.to_csv(output_path, index=False, encoding="utf-8-sig")

    save_task_history(
        user_id=session["user_id"],
        task_type="csv",
        file_name=original_filename,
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
        "level_after": analysis_after["quality_level"],
        "cleaning_stats": cleaning_stats
    }

    return render_template(
        "result.html",
        filename=output_filename,
        result_info=result_info,
        analysis_before=analysis_before,
        analysis_after=analysis_after
    )


@app.route("/download/<filename>")
@login_required
def download_file(filename):
    if not user_can_access_output(session["user_id"], filename):
        return "无权访问该文件"

    user_output_dir = get_user_output_dir(session["user_id"])
    file_path = os.path.join(user_output_dir, filename)

    if not os.path.exists(file_path):
        return "文件不存在"

    return send_file(file_path, as_attachment=True)


@app.route("/history")
@login_required
def history():
    records = get_user_history(session["user_id"])
    return render_template("history.html", records=records)


@app.route("/delete_history/<int:record_id>", methods=["POST"])
@login_required
def delete_history(record_id):
    record = get_user_history_record(record_id, session["user_id"])
    if record is None:
        return redirect(url_for("history"))

    user_output_dir = get_user_output_dir(session["user_id"])
    output_file_path = os.path.join(user_output_dir, record["output_file"])
    if os.path.exists(output_file_path):
        try:
            os.remove(output_file_path)
        except Exception:
            pass

    delete_user_history(record_id, session["user_id"])
    return redirect(url_for("history"))


if __name__ == "__main__":
    app.run(debug=True)