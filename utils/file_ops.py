import os
from werkzeug.utils import secure_filename

CSV_UPLOAD_DIR = os.path.join("uploads", "csv")
IMAGE_UPLOAD_DIR = os.path.join("uploads", "images")
CLEANED_OUTPUT_DIR = os.path.join("outputs", "cleaned")
ARCHIVE_OUTPUT_DIR = os.path.join("outputs", "archives")
REPORT_OUTPUT_DIR = os.path.join("outputs", "reports")


def ensure_directories():
    os.makedirs(CSV_UPLOAD_DIR, exist_ok=True)
    os.makedirs(IMAGE_UPLOAD_DIR, exist_ok=True)
    os.makedirs(CLEANED_OUTPUT_DIR, exist_ok=True)
    os.makedirs(ARCHIVE_OUTPUT_DIR, exist_ok=True)
    os.makedirs(REPORT_OUTPUT_DIR, exist_ok=True)


def save_uploaded_file(file, target_dir):
    filename = secure_filename(file.filename)
    file_path = os.path.join(target_dir, filename)
    file.save(file_path)
    return filename, file_path


def allowed_csv(filename):
    return filename.lower().endswith(".csv")


def allowed_image(filename):
    valid_ext = (".jpg", ".jpeg", ".png", ".bmp", ".webp")
    return filename.lower().endswith(valid_ext)