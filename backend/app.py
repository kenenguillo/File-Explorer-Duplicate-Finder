
import os
import re
import sqlite3
import secrets
import smtplib
import mimetypes

from datetime import timedelta
from email.message import EmailMessage
from functools import wraps
from pathlib import Path

from flask import (
    Flask,
    request,
    jsonify,
    send_from_directory,
    send_file,
    session
)

from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)

from backend.file_manager import scan_directory
from backend.personal_vault import PersonalVault

from backend.database import (
    initialize_database,
    create_user,
    get_user_by_email,
    get_user_by_id,
    get_user_by_id_with_password,
    save_scan_results,
    get_all_files,
    get_all_folders,
    get_duplicate_files,
    get_scan_history,
    create_password_reset_token,
    get_valid_password_reset_token,
    update_user_password
)


# ==========================================
# PROJECT CONFIGURATION
# ==========================================

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FRONTEND_FOLDER = os.path.join(BASE_DIR, "frontend")

SKIP_NAMES = {
    "appdata",
    "$recycle.bin",
    "system volume information",
    "windows",
    "program files",
    "program files (x86)",
    "programdata",
    ".git",
    ".venv",
    "venv",
    "__pycache__",
    "node_modules",
}

app = Flask(__name__)

app.secret_key = os.environ.get(
    "SECRET_KEY",
    "development-secret-key-change-before-deployment"
)

app.config["PERMANENT_SESSION_LIFETIME"] = timedelta(days=7)
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_SECURE"] = (
    os.environ.get("COOKIE_SECURE", "").lower() == "true"
)

latest_trees = {}

vault = PersonalVault(vault_dir="secure_vault")

initialize_database()


# ==========================================
# AUTHENTICATION HELPER FUNCTIONS
# ==========================================

def get_current_user():
    user_id = session.get("user_id")

    if not user_id:
        return None

    return get_user_by_id(user_id)


def login_required(function):
    @wraps(function)
    def decorated_function(*args, **kwargs):
        user = get_current_user()

        if not user:
            session.clear()
            return jsonify({
                "success": False,
                "message": "Please log in to continue."
            }), 401

        return function(*args, **kwargs)

    return decorated_function


def public_user_data(user):
    if not user:
        return None

    return {
        "id": user["id"],
        "name": user["name"],
        "email": user["email"]
    }


def send_password_reset_email(email, reset_link):
    """Send a password reset email using SMTP environment settings."""

    smtp_host = os.environ.get("SMTP_HOST")
    smtp_port = int(os.environ.get("SMTP_PORT", "587"))
    smtp_username = os.environ.get("SMTP_USERNAME")
    smtp_password = os.environ.get("SMTP_PASSWORD")
    sender_email = os.environ.get("SMTP_FROM_EMAIL")
    use_tls = os.environ.get("SMTP_USE_TLS", "true").lower() == "true"

    if not all([smtp_host, smtp_username, smtp_password, sender_email]):
        app.logger.error(
            "Password reset email is not configured. "
            "Set SMTP_HOST, SMTP_USERNAME, SMTP_PASSWORD, "
            "and SMTP_FROM_EMAIL."
        )
        return False

    message = EmailMessage()
    message["Subject"] = "Reset Your File Explorer Password"
    message["From"] = sender_email
    message["To"] = email

    message.set_content(
        "Hello,\n\n"
        "We received a request to reset your File Explorer password.\n\n"
        "Use the link below to choose a new password:\n"
        f"{reset_link}\n\n"
        "This link expires in 30 minutes and can only be used once.\n"
        "If you did not request a password reset, you can ignore this email.\n\n"
        "File Explorer Team"
    )

    if use_tls:
        with smtplib.SMTP(smtp_host, smtp_port, timeout=20) as server:
            server.starttls()
            server.login(smtp_username, smtp_password)
            server.send_message(message)
    else:
        with smtplib.SMTP_SSL(
            smtp_host, smtp_port, timeout=20
        ) as server:
            server.login(smtp_username, smtp_password)
            server.send_message(message)

    return True


# ==========================================
# PATH RESOLUTION HELPER
# ==========================================

def is_skipped_path(path: Path) -> bool:
    for part in path.parts:
        low = part.lower()

        if low in SKIP_NAMES:
            return True

        if part.startswith(".") and part not in {".", ".."}:
            return True

    return False


def resolve_target_path(raw_path: str) -> str:
    home = Path.home()
    cleaned = (raw_path or "").strip().strip('"').strip("'")

    if not cleaned:
        docs = home / "Documents"
        return str(docs if docs.exists() else home)

    expanded = Path(os.path.expandvars(os.path.expanduser(cleaned)))

    if expanded.exists():
        target = expanded.parent if expanded.is_file() else expanded

        if is_skipped_path(target):
            raise PermissionError(
                "Scanning system, hidden, or AppData folders is disabled."
            )

        return str(target)

    search_roots = [
        home,
        home / "Desktop",
        home / "Documents",
        home / "Downloads",
        home / "Pictures",
        home / "Videos",
        home / "Music",
        Path(BASE_DIR),
    ]

    for root in search_roots:
        candidate = root / cleaned

        if candidate.exists():
            target = candidate.parent if candidate.is_file() else candidate

            if is_skipped_path(target):
                raise PermissionError(
                    "Scanning system, hidden, or AppData folders is disabled."
                )

            return str(target)

    raise FileNotFoundError(
        f"Could not find '{cleaned}' in your PC's Home, Desktop, "
        "Documents, or Downloads."
    )


# ==========================================
# FRONTEND ROUTES
# ==========================================

@app.route("/")
def home():
    if not get_current_user():
        return send_from_directory(FRONTEND_FOLDER, "login.html")

    return send_from_directory(FRONTEND_FOLDER, "index.html")


@app.route("/login")
def login_page():
    if get_current_user():
        return send_from_directory(FRONTEND_FOLDER, "index.html")

    return send_from_directory(FRONTEND_FOLDER, "login.html")


@app.route("/signup")
def signup_page():
    if get_current_user():
        return send_from_directory(FRONTEND_FOLDER, "index.html")

    return send_from_directory(FRONTEND_FOLDER, "signup.html")


@app.route("/forgot-password")
def forgot_password_page():
    if get_current_user():
        return send_from_directory(FRONTEND_FOLDER, "index.html")

    return send_from_directory(FRONTEND_FOLDER, "forgot_password.html")


@app.route("/reset-password")
def reset_password_page():
    if get_current_user():
        return send_from_directory(FRONTEND_FOLDER, "index.html")

    return send_from_directory(FRONTEND_FOLDER, "reset_password.html")


# ==========================================
# PROTECTED FEATURE PAGES
# ==========================================

def serve_protected_page(filename):
    if not get_current_user():
        return send_from_directory(FRONTEND_FOLDER, "login.html")

    return send_from_directory(FRONTEND_FOLDER, filename)


@app.route("/my-files")
def my_files_page():
    return serve_protected_page("explorer.html")


@app.route("/all-files")
def all_files_page():
    return serve_protected_page("files.html")


@app.route("/duplicates")
def duplicates_page():
    return serve_protected_page("duplicates.html")


@app.route("/storage")
def storage_page():
    return serve_protected_page("storage.html")


@app.route("/history")
def history_page():
    return serve_protected_page("history.html")


@app.route("/vault")
def vault_page():
    return serve_protected_page("vault.html")


# ==========================================
# STATIC FILE ROUTES
# ==========================================

@app.route("/js/<path:filename>")
def javascript_files(filename):
    return send_from_directory(
        os.path.join(FRONTEND_FOLDER, "js"),
        filename
    )


@app.route("/css/<path:filename>")
def css_files(filename):
    return send_from_directory(
        os.path.join(FRONTEND_FOLDER, "css"),
        filename
    )


# ==========================================
# AUTHENTICATION API
# ==========================================

@app.route("/api/auth/signup", methods=["POST"])
def signup():
    data = request.get_json(silent=True) or {}

    name = str(data.get("name", "")).strip()
    email = str(data.get("email", "")).strip().lower()
    password = data.get("password", "")

    if not isinstance(password, str):
        return jsonify({
            "success": False,
            "message": "Invalid password."
        }), 400

    if len(name) < 2 or len(name) > 80:
        return jsonify({
            "success": False,
            "message": "Name must be between 2 and 80 characters."
        }), 400

    if len(email) > 254 or not re.fullmatch(
        r"[^@\s]+@[^@\s]+\.[^@\s]+",
        email
    ):
        return jsonify({
            "success": False,
            "message": "Please enter a valid email address."
        }), 400

    if len(password) < 8:
        return jsonify({
            "success": False,
            "message": "Password must contain at least 8 characters."
        }), 400

    try:
        password_hash = generate_password_hash(password)
        user_id = create_user(name, email, password_hash)

        if not user_id:
            return jsonify({
                "success": False,
                "message": "An account with this email already exists."
            }), 409

        user = get_user_by_id(user_id)

        session.clear()
        session.permanent = True
        session["user_id"] = user["id"]

        return jsonify({
            "success": True,
            "message": "Account created successfully.",
            "user": public_user_data(user)
        }), 201

    except sqlite3.IntegrityError:
        return jsonify({
            "success": False,
            "message": "An account with this email already exists."
        }), 409

    except Exception:
        app.logger.exception("Signup error")

        return jsonify({
            "success": False,
            "message": "Something went wrong while creating your account."
        }), 500


@app.route("/api/auth/login", methods=["POST"])
def login():
    data = request.get_json(silent=True) or {}

    email = str(data.get("email", "")).strip().lower()
    password = data.get("password", "")

    if not email or not isinstance(password, str) or not password:
        return jsonify({
            "success": False,
            "message": "Please enter your email and password."
        }), 400

    user = get_user_by_email(email)

    if not user or not check_password_hash(
        user["password_hash"],
        password
    ):
        return jsonify({
            "success": False,
            "message": "Incorrect email or password."
        }), 401

    session.clear()
    session.permanent = True
    session["user_id"] = user["id"]

    return jsonify({
        "success": True,
        "message": "Login successful.",
        "user": public_user_data(user)
    })


@app.route("/api/auth/logout", methods=["POST"])
def logout():
    session.clear()

    return jsonify({
        "success": True,
        "message": "Logged out successfully."
    })


@app.route("/api/auth/me", methods=["GET"])
@login_required
def current_user():
    user = get_current_user()

    return jsonify({
        "success": True,
        "user": public_user_data(user)
    })


# ==========================================
# FORGOT PASSWORD API
# ==========================================

@app.route("/api/auth/forgot-password", methods=["POST"])
def forgot_password():
    data = request.get_json(silent=True) or {}
    email = str(data.get("email", "")).strip().lower()

    if not email or len(email) > 254:
        return jsonify({
            "success": False,
            "message": "Please enter a valid email address."
        }), 400

    generic_message = (
        "If an account with that email exists, "
        "a password reset link will be sent."
    )

    user = get_user_by_email(email)

    if not user:
        return jsonify({
            "success": True,
            "message": generic_message
        })

    try:
        token = secrets.token_urlsafe(32)

        create_password_reset_token(
            user["id"],
            token,
            expires_in_minutes=30
        )

        base_url = os.environ.get(
            "APP_BASE_URL",
            request.host_url.rstrip("/")
        ).rstrip("/")

        reset_link = f"{base_url}/reset-password?token={token}"

        email_sent = send_password_reset_email(
            user["email"],
            reset_link
        )

        if not email_sent:
            app.logger.error(
                "Password reset email could not be sent because "
                "SMTP is not configured."
            )

    except Exception:
        app.logger.exception("Password reset request error")

    return jsonify({
        "success": True,
        "message": generic_message
    })


# ==========================================
# RESET PASSWORD API
# ==========================================

@app.route("/api/auth/reset-password", methods=["POST"])
def reset_password():
    data = request.get_json(silent=True) or {}

    token = data.get("token", "")
    new_password = data.get("password", "")

    if not isinstance(token, str) or not token:
        return jsonify({
            "success": False,
            "message": "Invalid or expired reset link."
        }), 400

    if not isinstance(new_password, str) or len(new_password) < 8:
        return jsonify({
            "success": False,
            "message": "Password must contain at least 8 characters."
        }), 400

    user_id = get_valid_password_reset_token(token)

    if not user_id:
        return jsonify({
            "success": False,
            "message": "This reset link is invalid or has expired."
        }), 400

    try:
        password_hash = generate_password_hash(new_password)
        updated = update_user_password(user_id, password_hash)

        if not updated:
            return jsonify({
                "success": False,
                "message": "Could not update your password. Please try again."
            }), 400

        session.clear()

        return jsonify({
            "success": True,
            "message": "Your password has been reset. You can now log in."
        })

    except Exception:
        app.logger.exception("Password reset error")

        return jsonify({
            "success": False,
            "message": "Something went wrong. Please try again."
        }), 500


# ==========================================
# FILE SCANNER API
# ==========================================

@app.route("/api/scan", methods=["POST"])
@login_required
def scan():
    user_id = session["user_id"]

    data = request.get_json(silent=True) or {}
    raw_path = data.get("directory_path", "")

    try:
        directory_path = resolve_target_path(raw_path)
        results = scan_directory(directory_path)

        save_scan_results(results, user_id)

        latest_trees[user_id] = {
            "tree": results["tree"],
            "nodes": results["total_tree_nodes"]
        }

        return jsonify({
            "success": True,
            "message": f"Scanned: {directory_path}",
            "root": results["root"],
            "total_files": results["total_files"],
            "total_folders": results["total_folders"],
            "total_duplicate_groups": results["total_duplicate_groups"],
            "total_tree_nodes": results["total_tree_nodes"]
        })

    except (FileNotFoundError, NotADirectoryError) as error:
        return jsonify({
            "success": False,
            "message": str(error)
        }), 400

    except PermissionError as error:
        return jsonify({
            "success": False,
            "message": str(error) or "Permission denied."
        }), 403

    except Exception:
        app.logger.exception("Folder scanning error")

        return jsonify({
            "success": False,
            "message": "An error occurred while scanning the folder."
        }), 500


@app.route("/api/files", methods=["GET"])
@login_required
def files():
    user_id = session["user_id"]

    return jsonify({
        "success": True,
        "files": get_all_files(user_id)
    })


@app.route("/api/folders", methods=["GET"])
@login_required
def folders():
    user_id = session["user_id"]

    return jsonify({
        "success": True,
        "folders": get_all_folders(user_id)
    })


@app.route("/api/duplicates", methods=["GET"])
@login_required
def duplicates():
    user_id = session["user_id"]
    duplicate_groups = get_duplicate_files(user_id)

    return jsonify({
        "success": True,
        "duplicates": duplicate_groups
    })


@app.route("/api/tree", methods=["GET"])
@login_required
def tree():
    user_id = session["user_id"]
    user_tree = latest_trees.get(user_id)

    if user_tree is None:
        return jsonify({
            "success": False,
            "message": "No folder has been scanned yet."
        }), 404

    return jsonify({
        "success": True,
        "tree": user_tree["tree"],
        "total_tree_nodes": user_tree["nodes"]
    })


# ==========================================
# SCAN HISTORY API
# ==========================================

@app.route("/api/history", methods=["GET"])
@login_required
def scan_history():
    user_id = session["user_id"]

    try:
        history = get_scan_history(user_id, limit=100)

        return jsonify({
            "success": True,
            "history": history
        }), 200

    except Exception:
        app.logger.exception("Scan history loading error")

        return jsonify({
            "success": False,
            "message": "Could not load scan history."
        }), 500


# ==========================================
# PERSONAL VAULT ROUTES
# ==========================================

@app.route("/api/vault/status", methods=["GET"])
@login_required
def vault_status():
    return jsonify({
        "success": True,
        "has_pin": vault.has_pin()
    }), 200


@app.route("/api/vault/set-pin", methods=["POST"])
@login_required
def vault_set_pin():
    data = request.get_json(silent=True) or request.form or {}
    pin = (data.get("pin") or "").strip()

    if not pin:
        return jsonify({
            "success": False,
            "error": "Please enter a PIN."
        }), 400

    try:
        result = vault.set_pin(pin)

        return jsonify({
            "success": True,
            **result
        }), 200

    except ValueError as error:
        return jsonify({
            "success": False,
            "error": str(error)
        }), 400

    except PermissionError as error:
        return jsonify({
            "success": False,
            "error": str(error)
        }), 403

    except Exception:
        app.logger.exception("Vault set PIN error")

        return jsonify({
            "success": False,
            "error": "Could not set the Vault PIN."
        }), 500


@app.route("/api/vault/reset-pin", methods=["POST"])
@login_required
def vault_reset_pin():
    data = request.get_json(silent=True) or request.form or {}

    account_password = data.get("account_password", "")
    new_pin = (data.get("new_pin") or "").strip()

    if not account_password or not isinstance(account_password, str):
        return jsonify({
            "success": False,
            "error": "Please enter your account password to reset the Vault PIN."
        }), 400

    if not new_pin:
        return jsonify({
            "success": False,
            "error": "Please enter a new PIN."
        }), 400

    user = get_user_by_id_with_password(session.get("user_id"))

    if not user or not check_password_hash(
        user["password_hash"],
        account_password
    ):
        return jsonify({
            "success": False,
            "error": "Incorrect account password."
        }), 403

    try:
        result = vault.reset_pin(new_pin)

        return jsonify({
            "success": True,
            **result
        }), 200

    except ValueError as error:
        return jsonify({
            "success": False,
            "error": str(error)
        }), 400

    except Exception:
        app.logger.exception("Vault reset PIN error")

        return jsonify({
            "success": False,
            "error": "Could not reset the Vault PIN."
        }), 500


@app.route("/api/vault/files", methods=["POST"])
@login_required
def vault_list():
    data = request.get_json(silent=True) or request.form or {}
    pin = data.get("pin")

    if not pin:
        return jsonify({
            "success": False,
            "error": "Vault PIN is required."
        }), 400

    try:
        files = vault.list_vault_files(pin)

        return jsonify({
            "success": True,
            "status": "success",
            "files": files
        }), 200

    except PermissionError as error:
        return jsonify({
            "success": False,
            "error": str(error)
        }), 403

    except Exception:
        app.logger.exception("Vault list error")

        return jsonify({
            "success": False,
            "error": "Could not load Vault files."
        }), 500


@app.route("/api/vault/delete", methods=["POST"])
@login_required
def vault_delete():
    data = request.get_json(silent=True) or request.form or {}

    pin = data.get("pin")
    filename = data.get("filename")

    if not isinstance(pin, str) or not pin:
        return jsonify({
            "success": False,
            "error": "Vault PIN is required."
        }), 400

    if not isinstance(filename, str) or not filename.strip():
        return jsonify({
            "success": False,
            "error": "Please select a file to delete."
        }), 400

    try:
        result = vault.delete_file(filename, pin)

        return jsonify({
            "success": True,
            **result
        }), 200

    except PermissionError as error:
        return jsonify({
            "success": False,
            "error": str(error)
        }), 403

    except FileNotFoundError as error:
        return jsonify({
            "success": False,
            "error": str(error)
        }), 404

    except ValueError as error:
        return jsonify({
            "success": False,
            "error": str(error)
        }), 400

    except Exception:
        app.logger.exception("Vault delete error")

        return jsonify({
            "success": False,
            "error": "Could not delete the secured file. Please try again."
        }), 500


@app.route("/api/vault/upload", methods=["POST"])
@login_required
def vault_upload():
    if "file" not in request.files:
        return jsonify({
            "success": False,
            "error": "No file uploaded."
        }), 400

    file_obj = request.files["file"]
    pin = request.form.get("pin")

    if not pin:
        return jsonify({
            "success": False,
            "error": "Vault PIN is required."
        }), 400

    try:
        result = vault.store_file(file_obj, pin)

        return jsonify({
            "success": True,
            **result
        }), 200

    except PermissionError as error:
        return jsonify({
            "success": False,
            "error": str(error)
        }), 403

    except Exception:
        app.logger.exception("Vault upload error")

        return jsonify({
            "success": False,
            "error": "Could not upload the secured file."
        }), 500


# ==========================================
# OPEN VAULT FILE API
# ==========================================

@app.route("/api/vault/open", methods=["POST"])
@login_required
def vault_open():
    data = request.get_json(silent=True) or {}

    pin = data.get("pin")
    filename = data.get("filename")

    if not isinstance(pin, str) or not pin:
        return jsonify({
            "success": False,
            "error": "Vault PIN is required."
        }), 400

    if not isinstance(filename, str) or not filename.strip():
        return jsonify({
            "success": False,
            "error": "Please select a file to open."
        }), 400

    try:
        file_path = vault.get_file_path(filename, pin)

        mime_type, _ = mimetypes.guess_type(file_path)

        response = send_file(
            file_path,
            mimetype=mime_type or "application/octet-stream",
            as_attachment=False,
            conditional=True
        )

        response.headers["Content-Disposition"] = "inline"
        response.headers["X-Content-Type-Options"] = "nosniff"

        return response

    except PermissionError as error:
        return jsonify({
            "success": False,
            "error": str(error)
        }), 403

    except FileNotFoundError as error:
        return jsonify({
            "success": False,
            "error": str(error)
        }), 404

    except ValueError as error:
        return jsonify({
            "success": False,
            "error": str(error)
        }), 400

    except Exception:
        app.logger.exception("Vault file opening error")

        return jsonify({
            "success": False,
            "error": "Could not open the selected file."
        }), 500


# ==========================================
# DOWNLOAD VAULT FILE API
# ==========================================

@app.route("/api/vault/download", methods=["POST"])
@login_required
def vault_download():
    data = request.get_json(silent=True) or {}

    pin = data.get("pin")
    filename = data.get("filename")

    if not isinstance(pin, str) or not pin:
        return jsonify({
            "success": False,
            "error": "Vault PIN is required."
        }), 400

    if not isinstance(filename, str) or not filename.strip():
        return jsonify({
            "success": False,
            "error": "Please select a file to download."
        }), 400

    try:
        file_path = vault.get_file_path(filename, pin)

        return send_file(
            file_path,
            as_attachment=True,
            download_name=os.path.basename(file_path),
            conditional=True
        )

    except PermissionError as error:
        return jsonify({
            "success": False,
            "error": str(error)
        }), 403

    except FileNotFoundError as error:
        return jsonify({
            "success": False,
            "error": str(error)
        }), 404

    except ValueError as error:
        return jsonify({
            "success": False,
            "error": str(error)
        }), 400

    except Exception:
        app.logger.exception("Vault download error")

        return jsonify({
            "success": False,
            "error": "Could not download the selected file."
        }), 500


# ==========================================
# RUN SERVER
# ==========================================

if __name__ == "__main__":
    app.run(debug=True, port=5000)
