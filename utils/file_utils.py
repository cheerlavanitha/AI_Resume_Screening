"""
File handling utilities: secure filenames, temp storage, cleanup,
extension checks, and size checks. Uploaded files are treated as
untrusted input throughout.
"""

import os
import re
import time
import uuid

from config import ALLOWED_EXTENSIONS, MAX_FILE_SIZE_BYTES, UPLOAD_FOLDER


def secure_filename(filename: str) -> str:
    """
    Minimal, dependency-free re-implementation of werkzeug's
    secure_filename: strips path components and dangerous characters.
    """
    filename = os.path.basename(filename or "")
    filename = filename.replace("\\", "_").replace("/", "_")
    filename = re.sub(r"[^A-Za-z0-9_.\-]", "_", filename)
    filename = filename.strip("._") or "file"
    return filename[:180]


def allowed_file(filename: str) -> bool:
    if not filename or "." not in filename:
        return False
    ext = filename.rsplit(".", 1)[1].lower()
    return ext in ALLOWED_EXTENSIONS


def get_extension(filename: str) -> str:
    if "." not in filename:
        return ""
    return filename.rsplit(".", 1)[1].lower()


def ensure_dirs():
    os.makedirs(UPLOAD_FOLDER, exist_ok=True)


def save_temp_file(file_storage) -> dict:
    """
    Saves an uploaded file (a Flask FileStorage-like object) to a
    per-session temp location with a randomized prefix to avoid
    filename collisions, and returns metadata about the saved file.
    Raises ValueError on invalid file type/size.
    """
    ensure_dirs()
    original_name = file_storage.filename or "unnamed"
    safe_name = secure_filename(original_name)

    if not allowed_file(safe_name):
        raise ValueError("Unsupported file type.")

    unique_prefix = uuid.uuid4().hex[:12]
    stored_name = f"{unique_prefix}_{safe_name}"
    stored_path = os.path.join(UPLOAD_FOLDER, stored_name)

    file_storage.save(stored_path)

    size_bytes = os.path.getsize(stored_path)
    if size_bytes == 0:
        os.remove(stored_path)
        raise ValueError("Uploaded file is empty.")
    if size_bytes > MAX_FILE_SIZE_BYTES:
        os.remove(stored_path)
        raise ValueError(f"File exceeds maximum size of {MAX_FILE_SIZE_BYTES // (1024*1024)}MB.")

    return {
        "original_name": original_name,
        "stored_name": stored_name,
        "stored_path": stored_path,
        "extension": get_extension(safe_name),
        "size_bytes": size_bytes,
    }


def cleanup_files(paths):
    """Best-effort deletion of temporary files. Never raises."""
    for path in paths:
        try:
            if path and os.path.exists(path):
                os.remove(path)
        except OSError:
            pass


def cleanup_old_uploads(max_age_seconds: int = 3600):
    """Remove stray upload files older than max_age_seconds (housekeeping)."""
    ensure_dirs()
    now = time.time()
    for name in os.listdir(UPLOAD_FOLDER):
        path = os.path.join(UPLOAD_FOLDER, name)
        try:
            if os.path.isfile(path) and (now - os.path.getmtime(path)) > max_age_seconds:
                os.remove(path)
        except OSError:
            pass


def human_readable_size(size_bytes: int) -> str:
    size = float(size_bytes)
    for unit in ("B", "KB", "MB", "GB"):
        if size < 1024:
            return f"{size:.1f} {unit}" if unit != "B" else f"{int(size)} {unit}"
        size /= 1024
    return f"{size:.1f} TB"
