
import hmac
import html
import os
import secrets
from functools import wraps
from flask import Flask, request, session, redirect, Response
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)

# Session signing key (production mein environment variable FLASK_SECRET_KEY set karein)
app.secret_key = os.environ.get("FLASK_SECRET_KEY") or secrets.token_hex(32)

# Username aur Password setup
AUTH_USERNAME = os.environ.get("AUTH_USERNAME", "poonam")
RAW_PASSWORD = os.environ.get("AUTH_PASSWORD", "poonam@#$_&123")
AUTH_PASSWORD_HASH = os.environ.get("AUTH_PASSWORD_HASH") or generate_password_hash(RAW_PASSWORD)

# Client API calls (/get-command, /upload-result) ke liye token
API_TOKEN = os.environ.get("API_TOKEN") or secrets.token_urlsafe(24)

# Maximum upload size (2 MB)
app.config["MAX_CONTENT_LENGTH"] = 2 * 1024 * 1024

# Cookie security flags
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_SECURE"] = os.environ.get("ENABLE_HTTPS", "0") == "1"

# Default command aur status
current_command = "dir"
latest_output = "Client ka intezaar hai... Command bhejiye."


def is_authorized_request() -> bool:
    """Session login ya API token dono ko verify karta hai."""
    if session.get("authenticated") is True and session.get("user") == AUTH_USERNAME:
        return True

    auth_header = request.headers.get("Authorization", "")
    if auth_header.startswith("Bearer "):
        provided_token = auth_header.split(" ", 1)[1].strip()
        if hmac.compare_digest(provided_token, API_TOKEN):
            return True

    api_token = request.headers.get("X-API-Token", "").strip()
    if api_token and hmac.compare_digest(api_token, API_TOKEN):
        return True

    return False


def require_auth(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not is_authorized_request():
            if request.path.startswith(("/get-command", "/upload-result")):
                return Response("Unauthorized", status=401)
            return redirect("/login")
        return f(*args, **kwargs)
    return decorated


def get_csrf_token() -> str:
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_hex(32)
    return session["csrf_token"]


@app.after_request
def add_security_headers(response: Response) -> Response:
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Cache-Control"] = "no-store"
    return response


@app.route("/login", methods=["GET", "POST"])
def login():
    error_msg = ""
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        valid_user = hmac.compare_digest(username, AUTH_USERNAME)
        valid_pass = check_password_hash(AUTH_PASSWORD_HASH, password)

        if valid_user and valid_pass:
            session.clear()
            session["authenticated"] = True
            session["user"] = AUTH_USERNAME
            session["csrf_token"] = secrets.token_hex(32)
            return redirect("/")
        error_msg = "Invalid username ya password."

    safe_error = html.escape(error_msg)
    return f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>Login - Remote Control</title>
        <style>
            body {{ font-family: monospace; background-color: #0d1117; color: #c9d1d9; padding: 40px; }}
            .box {{ max-width: 420px; margin: auto; background: #161b22; padding: 24px; border-radius: 6px; border: 1px solid #30363d; }}
            input[type="text"], input[type="password"] {{
                width: 100%; box-sizing: border-box; padding: 10px; margin: 10px 0;
                background: #0d1117; border: 1px solid #30363d; color: #fff; border-radius: 4px;
            }}
            input[type="submit"] {{
                width: 100%; padding: 10px; margin-top: 8px; background: #238636;
                border: none; color: #fff; font-size: 15px; border-radius: 4px; cursor: pointer;
            }}
            .err {{ color: #f85149; margin-bottom: 10px; }}
        </style>
    </head>
    <body>
        <div class="box">
            <h2>Login Required</h2>
            {"<div class='err'>" + safe_error + "</div>" if safe_error else ""}
            <form method="POST" action="/login">
                <input type="text" name="username" placeholder="Username" required autofocus>
                <input type="password" name="password" placeholder="Password" required>
                <input type="submit" value="Login">
            </form>
        </div>
    </body>
    </html>
    """


@app.route("/logout", methods=["POST"])
@require_auth
def logout():
    csrf_token = request.form.get("csrf_token", "")
    if not hmac.compare_digest(csrf_token, session.get("csrf_token", "")):
        return Response("Invalid CSRF token", status=403)
    session.clear()
    return redirect("/login")


@app.route("/")
@require_auth
def index():
    safe_cmd = html.escape(current_command)
    safe_output = html.escape(latest_output)
    safe_user = html.escape(session.get("user", ""))
    csrf_token = html.escape(get_csrf_token())

    return f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>Continuous Remote CMD Control</title>
        <style>
            body {{ font-family: monospace; background-color: #0d1117; color: #58a6ff; padding: 20px; }}
            h2 {{ color: #c9d1d9; }}
            .topbar {{ display: flex; justify-content: space-between; align-items: center; margin-bottom: 16px; }}
            .container {{ background-color: #161b22; padding: 20px; border-radius: 6px; border: 1px solid #30363d; margin-bottom: 20px; }}
            pre {{ white-space: pre-wrap; word-wrap: break-word; font-size: 15px; color: #7ee787; }}
            input[type="text"] {{ width: 70%; padding: 10px; background: #0d1117; border: 1px solid #30363d; color: #fff; font-size: 16px; border-radius: 4px; }}
            input[type="submit"] {{ padding: 10px 20px; background: #238636; border: none; color: white; font-size: 16px; border-radius: 4px; cursor: pointer; }}
            input[type="submit"]:hover {{ background: #2ea043; }}
            .logout-btn {{ background: #da3633 !important; padding: 8px 14px !important; font-size: 14px !important; }}
        </style>
    </head>
    <body>
        <div class="topbar">
            <h2>Logged in as: {safe_user}</h2>
            <form action="/logout" method="POST">
                <input type="hidden" name="csrf_token" value="{csrf_token}">
                <input type="submit" class="logout-btn" value="Logout">
            </form>
        </div>

        <div class="container">
            <h2>Command Input Box (Live Loop)</h2>
            <form action="/set-command" method="POST">
                <input type="hidden" name="csrf_token" value="{csrf_token}">
                <input type="text" name="cmd" value="{safe_cmd}" maxlength="500" placeholder="Yahan command likhein (Jaise: ipconfig, dir)">
                <input type="submit" value="Update Command">
            </form>
        </div>

        <div class="container">
            <h2>Live Output Screen</h2>
            <hr>
            <pre>{safe_output}</pre>
        </div>
    </body>
    </html>
    """


@app.route("/set-command", methods=["POST"])
@require_auth
def set_command():
    global current_command
    csrf_token = request.form.get("csrf_token", "")
    if not hmac.compare_digest(csrf_token, session.get("csrf_token", "")):
        return Response("Invalid CSRF token", status=403)

    cmd = request.form.get("cmd", "dir").strip()
    if not cmd:
        cmd = "dir"
    current_command = cmd[:500]
    return redirect("/")


@app.route("/get-command", methods=["GET"])
@require_auth
def get_command():
    return Response(current_command, mimetype="text/plain; charset=utf-8")


@app.route("/upload-result", methods=["POST"])
@require_auth
def upload_result():
    global latest_output
    raw_data = request.data.decode("utf-8", errors="ignore")

    if len(raw_data.strip()) > 0:
        latest_output = raw_data
    else:
        latest_output = "Command execute ho gayi (No text output)."

    return Response("OK", status=200, mimetype="text/plain; charset=utf-8")


if __name__ == "__main__":
    if "API_TOKEN" not in os.environ:
        print(f"[INFO] Client API_TOKEN (is run ke liye): {API_TOKEN}")

    bind_host = os.environ.get("BIND_HOST", "127.0.0.1")
    app.run(host=bind_host, port=5000, debug=False)
