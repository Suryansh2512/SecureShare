"""SecureShare: upload a file, it is stored encrypted, download it again with its link."""
import io
import re
import secrets
from pathlib import Path

from cryptography.fernet import Fernet, InvalidToken
from flask import Flask, abort, render_template, request, send_file, url_for
from werkzeug.utils import secure_filename

BASE = Path(__file__).parent
UPLOADS = BASE / "uploads"
KEY_FILE = BASE / "key.key"
MAX_MB = 25

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = MAX_MB * 1024 * 1024


def load_key() -> Fernet:
    if not KEY_FILE.exists():
        raise SystemExit("No key yet. Run: python generate_key.py")
    return Fernet(KEY_FILE.read_bytes())


fernet = load_key()
UPLOADS.mkdir(exist_ok=True)


@app.get("/")
def home():
    return render_template("home.html")


@app.route("/upload", methods=["GET", "POST"])
def upload_file():
    if request.method == "GET":
        return render_template("upload.html", max_mb=MAX_MB)
    file = request.files.get("file")
    if not file or not file.filename:
        return render_template("upload.html", max_mb=MAX_MB, error="Choose a file first."), 400
    # The name on disk is random, so nobody can guess it or use it to leave the folder.
    # The real name is encrypted together with the content.
    file_id = secrets.token_urlsafe(24)
    name = secure_filename(file.filename) or "file"
    (UPLOADS / file_id).write_bytes(fernet.encrypt(name.encode() + b"\0" + file.read()))
    return render_template("upload.html", max_mb=MAX_MB, link=url_for("download_file", file_id=file_id, _external=True))


@app.get("/file/<file_id>")
def download_file(file_id):
    if not re.fullmatch(r"[\w-]{32}", file_id):
        abort(404)
    path = UPLOADS / file_id
    if not path.is_file():
        abort(404)
    try:
        name, data = fernet.decrypt(path.read_bytes()).split(b"\0", 1)
    except InvalidToken:
        abort(410)  # changed on disk, or encrypted with another key
    # Decrypted in memory only. The readable file never touches the disk.
    return send_file(io.BytesIO(data), as_attachment=True, download_name=name.decode())


@app.errorhandler(404)
def not_found(_):
    return render_template("home.html", error="There is no file with that link."), 404


@app.errorhandler(410)
def broken(_):
    return render_template("home.html", error="That file was changed or the key is different. It cannot be opened."), 410


@app.errorhandler(413)
def too_big(_):
    return render_template("upload.html", max_mb=MAX_MB, error=f"Too big. The limit is {MAX_MB} MB."), 413


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000)
