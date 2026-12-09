import html                                 import os
import time
from functools import wraps
from flask import Flask, request, redirect, url_for, session
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
                                            # Session ko secure rakhne ke liye secret key
app.secret_key = os.environ.get("SECRET_KEY", os.urandom(32))

# Session cookie security settings
app.config.update(                              SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=os.environ.get("HTTPS_ENABLED", "0") == "1",
)

# Login credentials (production mein env variables se set karein)
AUTH_USERNAME = os.environ.get("PANEL_USER", "shiv")
AUTH_PASSWORD_HASH = os.environ.get(
    "PANEL_PASS_HASH",
    generate_password_hash("shiv@#$_&-+1234"),
)

MAX_ATTEMPTS = 5
LOCKOUT_SECONDS = 60

# डिफ़ॉल्ट कमांड
current_command = "dir"
latest_output = "Client ka intezaar hai... Command bhejiye."


def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not session.get("logged_in"):
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated_function


@app.route('/login', methods=['GET', 'POST'])
def login():
    error = ""
    if request.method == 'POST':
        now = time.time()
        lock_until = session.get("lock_until", 0)
        user = request.form.get('username', '').strip()
        pwd = request.form.get('password', '')

        if now < lock_until:
            remaining = int(lock_until - now)
            error = f"Bahut zyada galat attempts. {remaining}s baad try karein."
        elif user == AUTH_USERNAME and check_password_hash(AUTH_PASSWORD_HASH, pwd):
            session.clear()
            session["logged_in"] = True
            return redirect(url_for("index"))
        else:
            attempts = session.get("failed_attempts", 0) + 1
            if attempts >= MAX_ATTEMPTS:
                session["lock_until"] = now + LOCKOUT_SECONDS
                session["failed_attempts"] = 0
                error = f"5 galat attempts! {LOCKOUT_SECONDS}s ke liye login lock hai."
            else:
                session["failed_attempts"] = attempts
                error = f"Galat username ya password! ({attempts}/{MAX_ATTEMPTS})"

    error_html = (
        f'<div class="error-box">{html.escape(error)}</div>' if error else ""
    )

    return f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>SHIV SYSTEM // Access Portal</title>
        <style>
            * {{
                box-sizing: border-box;
                margin: 0;
                padding: 0;
            }}

            body {{
                font-family: 'Segoe UI', 'Consolas', 'Courier New', monospace;
                background-color: #050811;
                color: #e6edf3;
                min-height: 100vh;
                display: flex;
                justify-content: center;
                align-items: center;
                padding: 20px;
                overflow: hidden;
                position: relative;
            }}

            body::before {{
                content: "";
                position: absolute;
                inset: 0;
                background-image:
                    linear-gradient(rgba(0, 212, 255, 0.06) 1px, transparent 1px),
                    linear-gradient(90deg, rgba(0, 212, 255, 0.06) 1px, transparent 1px);
                background-size: 36px 36px;
                z-index: 0;
            }}

            .glow-orb {{
                position: absolute;
                border-radius: 50%;
                filter: blur(90px);
                z-index: 0;
                pointer-events: none;
            }}

            .orb-1 {{
                width: 320px;
                height: 320px;
                background: rgba(0, 212, 255, 0.16);
                top: -80px;
                left: -80px;
            }}

            .orb-2 {{
                width: 280px;
                height: 280px;
                background: rgba(56, 139, 253, 0.14);
                bottom: -70px;
                right: -70px;
            }}

            .hud-card {{
                position: relative;
                z-index: 1;
                width: 100%;
                max-width: 400px;
                background: rgba(13, 19, 33, 0.86);
                backdrop-filter: blur(14px);
                border: 1px solid rgba(0, 212, 255, 0.28);
                border-radius: 14px;
                padding: 34px 30px;
                box-shadow:
                    0 0 35px rgba(0, 212, 255, 0.10),
                    0 20px 50px rgba(0, 0, 0, 0.65);
            }}

            .hud-header {{
                text-align: center;
                margin-bottom: 26px;
            }}

            .core-ring {{
                width: 58px;
                height: 58px;
                margin: 0 auto 14px;
                border-radius: 50%;
                border: 2px solid rgba(0, 212, 255, 0.45);
                display: flex;
                align-items: center;
                justify-content: center;
                box-shadow: 0 0 20px rgba(0, 212, 255, 0.25), inset 0 0 14px rgba(0, 212, 255, 0.15);
                animation: pulseRing 2.8s infinite ease-in-out;
            }}

            .core-dot {{
                width: 14px;
                height: 14px;
                border-radius: 50%;
                background: #00d4ff;
                box-shadow: 0 0 12px #00d4ff;
            }}

            @keyframes pulseRing {{
                0%, 100% {{
                    transform: scale(1);
                    box-shadow: 0 0 18px rgba(0, 212, 255, 0.22), inset 0 0 12px rgba(0, 212, 255, 0.14);
                }}
                50% {{
                    transform: scale(1.05);
                    box-shadow: 0 0 28px rgba(0, 212, 255, 0.42), inset 0 0 18px rgba(0, 212, 255, 0.25);
                }}
            }}

            .sys-tag {{
                font-size: 11px;
                letter-spacing: 3px;
                text-transform: uppercase;
                color: #00d4ff;
                margin-bottom: 6px;
                opacity: 0.9;
            }}

            .sys-title {{
                font-size: 24px;
                font-weight: 700;
                letter-spacing: 2px;
                color: #f0f6fc;
            }}

            .sys-title span {{
                color: #00d4ff;
            }}

            .input-group {{
                margin-bottom: 16px;
            }}

            .input-group label {{
                display: block;
                font-size: 12px;
                letter-spacing: 1px;
                text-transform: uppercase;
                color: #8b949e;
                margin-bottom: 7px;
            }}

            .input-group input {{
                width: 100%;
                padding: 12px 14px;
                background: rgba(5, 8, 17, 0.85);
                border: 1px solid #263248;
                border-radius: 8px;
                color: #ffffff;
                font-size: 15px;
                font-family: inherit;
                transition: border-color 0.25s ease, box-shadow 0.25s ease;
                outline: none;
            }}

            .input-group input:focus {{
                border-color: #00d4ff;
                box-shadow: 0 0 0 3px rgba(0, 212, 255, 0.16);
            }}

            .btn-login {{
                width: 100%;
                margin-top: 8px;
                padding: 12px 16px;
                background: linear-gradient(135deg, #0099ff 0%, #00d4ff 100%);
                border: none;
                border-radius: 8px;
                color: #04101c;
                font-size: 15px;
                font-weight: 700;
                letter-spacing: 1.5px;
                text-transform: uppercase;
                cursor: pointer;
                transition: transform 0.18s ease, box-shadow 0.25s ease, filter 0.25s ease;
            }}

            .btn-login:hover {{
                transform: translateY(-1px);
                box-shadow: 0 8px 24px rgba(0, 212, 255, 0.35);
                filter: brightness(1.06);
            }}

            .btn-login:active {{
                transform: translateY(0);
            }}

            .error-box {{
                background: rgba(248, 81, 73, 0.12);
                border: 1px solid rgba(248, 81, 73, 0.45);
                color: #ff7b72;
                padding: 10px 12px;
                border-radius: 8px;
                font-size: 13px;
                margin-bottom: 16px;
                text-align: center;
            }}

            .hud-footer {{
                margin-top: 22px;
                padding-top: 14px;
                border-top: 1px solid rgba(255, 255, 255, 0.07);
                display: flex;
                justify-content: space-between;
                font-size: 11px;
                color: #6e7681;
                letter-spacing: 0.8px;
            }}

            .status-online {{
                color: #3fb950;
            }}
        </style>
    </head>
    <body>
        <div class="glow-orb orb-1"></div>
        <div class="glow-orb orb-2"></div>

        <div class="hud-card">
            <div class="hud-header">
                <div class="core-ring">
                    <div class="core-dot"></div>
                </div>
                <div class="sys-tag">Neural Command Interface</div>
                <div class="sys-title">SHIV <span>SYSTEM</span></div>
            </div>

            {error_html}

            <form method="POST" action="/login">
                <div class="input-group">
                    <label for="username">Operator ID</label>
                    <input id="username" type="text" name="username" placeholder="Enter username" required autocomplete="username">
                </div>

                <div class="input-group">
                    <label for="password">Access Key</label>
                    <input id="password" type="password" name="password" placeholder="Enter password" required autocomplete="current-password">
                </div>

                <button type="submit" class="btn-login">Initialize Session</button>
            </form>

            <div class="hud-footer">
                <span>AUTH PROTOCOL: v2.4</span>
                <span class="status-online">● CORE ONLINE</span>
            </div>
        </div>
    </body>
    </html>
    """


@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route('/')
@login_required
def index():
    global latest_output, current_command
    safe_cmd = html.escape(current_command)
    safe_output = html.escape(latest_output)

    return f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>SHIV SYSTEM // AI Command Core</title>
        <style>
            * {{
                box-sizing: border-box;
                margin: 0;
                padding: 0;
            }}

            body {{
                font-family: 'Segoe UI', 'Consolas', 'Courier New', monospace;
                background-color: #040711;
                color: #e6edf3;
                min-height: 100vh;
                padding: 24px 18px 44px;
                position: relative;
                overflow-x: hidden;
            }}

            body::before {{
                content: "";
                position: fixed;
                inset: 0;
                background-image:
                    radial-gradient(circle at 50% 18%, rgba(0, 212, 255, 0.12), transparent 48%),
                    linear-gradient(rgba(0, 212, 255, 0.045) 1px, transparent 1px),
                    linear-gradient(90deg, rgba(0, 212, 255, 0.045) 1px, transparent 1px);
                background-size: 100% 100%, 36px 36px, 36px 36px;
                z-index: 0;
                pointer-events: none;
            }}

            .aura-top {{
                position: fixed;
                width: 440px;
                height: 440px;
                border-radius: 50%;
                background: radial-gradient(circle, rgba(0, 212, 255, 0.16), rgba(124, 58, 237, 0.06), transparent 70%);
                filter: blur(55px);
                top: -150px;
                left: 50%;
                transform: translateX(-50%);
                z-index: 0;
                pointer-events: none;
            }}

            .wrapper {{
                position: relative;
                z-index: 1;
                max-width: 980px;
                margin: 0 auto;
            }}

            .topbar {{
                background: rgba(11, 17, 30, 0.86);
                backdrop-filter: blur(16px);
                border: 1px solid rgba(0, 212, 255, 0.24);
                border-radius: 14px;
                padding: 15px 22px;
                display: flex;
                flex-wrap: wrap;
                justify-content: space-between;
                align-items: center;
                gap: 14px;
                margin-bottom: 22px;
                box-shadow: 0 12px 32px rgba(0, 0, 0, 0.45);
            }}

            .brand {{
                display: flex;
                align-items: center;
                gap: 12px;
            }}

            .brand-title {{
                font-size: 19px;
                font-weight: 700;
                letter-spacing: 2px;
                color: #f0f6fc;
            }}

            .brand-title span {{
                color: #00d4ff;
            }}

            .top-actions {{
                display: flex;
                align-items: center;
                gap: 12px;
            }}

            .status-pill {{
                font-size: 12px;
                color: #3fb950;
                background: rgba(63, 185, 80, 0.12);
                border: 1px solid rgba(63, 185, 80, 0.35);
                padding: 6px 12px;
                border-radius: 999px;
                letter-spacing: 0.8px;
            }}

            .logout-btn {{
                padding: 8px 15px;
                background: rgba(248, 81, 73, 0.14);
                border: 1px solid rgba(248, 81, 73, 0.45);
                color: #ff7b72;
                text-decoration: none;
                border-radius: 8px;
                font-size: 13px;
                font-weight: 600;
                transition: all 0.2s ease;
            }}

            .logout-btn:hover {{
                background: #da3633;
                color: #ffffff;
                border-color: #da3633;
            }}

            /* AI Core Stage Above Input */
            .ai-stage {{
                background: linear-gradient(180deg, rgba(14, 23, 42, 0.92), rgba(9, 15, 29, 0.92));
                backdrop-filter: blur(18px);
                border: 1px solid rgba(0, 212, 255, 0.28);
                border-radius: 18px 18px 0 0;
                border-bottom: none;
                padding: 26px 24px 22px;
                text-align: center;
                box-shadow: 0 -6px 35px rgba(0, 212, 255, 0.08);
            }}

            .ai-orb-wrap {{
                position: relative;
                width: 86px;
                height: 86px;
                margin: 0 auto 14px;
                display: flex;
                align-items: center;
                justify-content: center;
            }}

            .ai-ring-outer {{
                position: absolute;
                inset: 0;
                border-radius: 50%;
                border: 2px dashed rgba(0, 212, 255, 0.55);
                animation: spinSlow 10s linear infinite;
            }}

            .ai-ring-inner {{
                position: absolute;
                inset: 10px;
                border-radius: 50%;
                border: 2px solid rgba(56, 189, 248, 0.38);
                box-shadow: inset 0 0 18px rgba(0, 212, 255, 0.22);
                animation: aiBreath 2.6s ease-in-out infinite;
            }}

            .ai-nucleus {{
                width: 24px;
                height: 24px;
                border-radius: 50%;
                background: radial-gradient(circle, #ffffff 10%, #00d4ff 55%, #0284c7 100%);
                box-shadow: 0 0 22px #00d4ff, 0 0 42px rgba(0, 212, 255, 0.5);
                animation: aiBreath 2.6s ease-in-out infinite;
            }}

            @keyframes spinSlow {{
                from {{ transform: rotate(0deg); }}
                to {{ transform: rotate(360deg); }}
            }}

            @keyframes aiBreath {{
                0%, 100% {{ transform: scale(0.96); opacity: 0.9; }}
                50% {{ transform: scale(1.08); opacity: 1; }}
            }}

            .ai-label {{
                font-size: 11px;
                letter-spacing: 3px;
                text-transform: uppercase;
                color: #00d4ff;
                margin-bottom: 6px;
            }}

            .ai-headline {{
                font-size: 20px;
                font-weight: 700;
                color: #f8fafc;
                letter-spacing: 0.8px;
                margin-bottom: 14px;
            }}

            .ai-headline span {{
                background: linear-gradient(90deg, #00d4ff, #7dd3fc, #38bdf8);
                -webkit-background-clip: text;
                -webkit-text-fill-color: transparent;
            }}

            .wave-bars {{
                display: inline-flex;
                align-items: center;
                justify-content: center;
                gap: 5px;
                height: 24px;
            }}

            .wave-bars i {{
                display: block;
                width: 4px;
                height: 8px;
                border-radius: 999px;
                background: linear-gradient(180deg, #00d4ff, #38bdf8);
                box-shadow: 0 0 8px rgba(0, 212, 255, 0.45);
                animation: wavePulse 1.2s ease-in-out infinite;
            }}

            .wave-bars i:nth-child(2) {{ animation-delay: 0.15s; height: 16px; }}
            .wave-bars i:nth-child(3) {{ animation-delay: 0.30s; height: 22px; }}
            .wave-bars i:nth-child(4) {{ animation-delay: 0.45s; height: 14px; }}
            .wave-bars i:nth-child(5) {{ animation-delay: 0.60s; height: 20px; }}
            .wave-bars i:nth-child(6) {{ animation-delay: 0.75s; height: 12px; }}
            .wave-bars i:nth-child(7) {{ animation-delay: 0.90s; height: 17px; }}

            @keyframes wavePulse {{
                0%, 100% {{ transform: scaleY(0.45); opacity: 0.6; }}
                50% {{ transform: scaleY(1.15); opacity: 1; }}
            }}

            .panel {{
                background: rgba(11, 17, 30, 0.88);
                backdrop-filter: blur(16px);
                border: 1px solid rgba(0, 212, 255, 0.24);
                border-radius: 14px;
                padding: 22px 24px;
                margin-bottom: 20px;
                box-shadow: 0 14px 36px rgba(0, 0, 0, 0.45);
            }}

            .input-dock {{
                border-radius: 0 0 16px 16px;
                border-top: 1px solid rgba(0, 212, 255, 0.16);
                background: rgba(9, 15, 29, 0.94);
            }}

            .panel-header {{
                display: flex;
                justify-content: space-between;
                align-items: center;
                margin-bottom: 14px;
                flex-wrap: wrap;
                gap: 8px;
            }}

            .panel-title {{
                font-size: 13px;
                font-weight: 700;
                letter-spacing: 1.6px;
                text-transform: uppercase;
                color: #00d4ff;
            }}

            .active-cmd-badge {{
                font-size: 12px;
                color: #94a3b8;
                background: rgba(4, 7, 17, 0.85);
                border: 1px solid #1e293b;
                padding: 4px 10px;
                border-radius: 6px;
            }}

            .active-cmd-badge code {{
                color: #7ee787;
            }}

            .cmd-form {{
                display: flex;
                gap: 12px;
                flex-wrap: wrap;
            }}

            .cmd-input {{
                flex: 1;
                min-width: 240px;
                padding: 13px 16px;
                background: rgba(4, 7, 17, 0.92);
                border: 1px solid #263248;
                border-radius: 10px;
                color: #ffffff;
                font-size: 15px;
                font-family: 'Consolas', 'Courier New', monospace;
                outline: none;
                transition: border-color 0.22s ease, box-shadow 0.22s ease;
            }}

            .cmd-input:focus {{
                border-color: #00d4ff;
                box-shadow: 0 0 0 3px rgba(0, 212, 255, 0.18), 0 0 20px rgba(0, 212, 255, 0.12);
            }}

            .btn-send {{
                padding: 13px 24px;
                background: linear-gradient(135deg, #0099ff 0%, #00d4ff 100%);
                border: none;
                border-radius: 10px;
                color: #04101c;
                font-size: 14px;
                font-weight: 700;
                letter-spacing: 1.2px;
                text-transform: uppercase;
                cursor: pointer;
                transition: transform 0.16s ease, box-shadow 0.22s ease;
            }}

            .btn-send:hover {{
                transform: translateY(-1px);
                box-shadow: 0 8px 24px rgba(0, 212, 255, 0.36);
            }}

            .quick-cmds {{
                margin-top: 14px;
                display: flex;
                align-items: center;
                flex-wrap: wrap;
                gap: 8px;
            }}

            .quick-label {{
                font-size: 11px;
                color: #8b949e;
                text-transform: uppercase;
                letter-spacing: 1px;
                margin-right: 4px;
            }}

            .chip {{
                background: rgba(4, 7, 17, 0.85);
                border: 1px solid #263248;
                color: #cbd5e1;
                padding: 5px 11px;
                border-radius: 7px;
                font-size: 12px;
                font-family: 'Consolas', monospace;
                cursor: pointer;
                transition: all 0.2s ease;
            }}

            .chip:hover {{
                border-color: #00d4ff;
                color: #00d4ff;
                box-shadow: 0 0 12px rgba(0, 212, 255, 0.16);
            }}

            .terminal-box {{
                background: #03060d;
                border: 1px solid #1c283b;
                border-radius: 10px;
                padding: 16px 18px;
                max-height: 460px;
                overflow-y: auto;
            }}

            pre {{
                white-space: pre-wrap;
                word-wrap: break-word;
                font-family: 'Consolas', 'Courier New', monospace;
                font-size: 14px;
                line-height: 1.55;
                color: #7ee787;
            }}
        </style>
    </head>
    <body>
        <div class="aura-top"></div>

        <div class="wrapper">
            <div class="topbar">
                <div class="brand">
                    <div class="brand-title">SHIV <span>SYSTEM</span></div>
                </div>

                <div class="top-actions">
                    <span class="status-pill">● AI CORE READY</span>
                    <a class="logout-btn" href="/logout">Logout</a>
                </div>
            </div>

            <div class="ai-stage">
                <div class="ai-orb-wrap">
                    <div class="ai-ring-outer"></div>
                    <div class="ai-ring-inner"></div>
                    <div class="ai-nucleus"></div>
                </div>
                <div class="ai-label">Autonomous Neural Link</div>
                <div class="ai-headline">Awaiting Command for <span>SHIV AI</span></div>
                <div class="wave-bars" aria-hidden="true">
                    <i></i><i></i><i></i><i></i><i></i><i></i><i></i>
                </div>
            </div>

            <div class="panel input-dock">
                <div class="panel-header">
                    <div class="panel-title">Command Prompt</div>
                    <div class="active-cmd-badge">Active: <code>{safe_cmd}</code></div>
                </div>

                <form class="cmd-form" action="/set-command" method="POST">
                    <input id="cmdInput" class="cmd-input" type="text" name="cmd" value="{safe_cmd}" placeholder="Command ya prompt likhein (Jaise: ipconfig, dir, whoami)">
                    <button type="submit" class="btn-send">Transmit</button>
                </form>

                <div class="quick-cmds">
                    <span class="quick-label">Presets:</span>
                    <button type="button" class="chip" onclick="setCmd('dir')">dir</button>
                    <button type="button" class="chip" onclick="setCmd('ipconfig')">ipconfig</button>
                    <button type="button" class="chip" onclick="setCmd('whoami')">whoami</button>
                    <button type="button" class="chip" onclick="setCmd('systeminfo')">systeminfo</button>
                </div>
            </div>

            <div class="panel">
                <div class="panel-header">
                    <div class="panel-title">Neural Telemetry Output</div>
                    <div class="active-cmd-badge">LIVE STREAM</div>
                </div>

                <div class="terminal-box">
                    <pre>{safe_output}</pre>
                </div>
            </div>
        </div>

        <script>
            function setCmd(val) {{
                const input = document.getElementById('cmdInput');
                input.value = val;
                input.focus();
            }}
        </script>
    </body>
    </html>
    """


@app.route('/set-command', methods=['POST'])
@login_required
def set_command():
    global current_command
    current_command = request.form.get('cmd', 'dir')
    return redirect(url_for("index"))


@app.route('/get-command', methods=['GET'])
def get_command():
    return current_command


@app.route('/upload-result', methods=['POST'])
def upload_result():
    global latest_output
    raw_data = request.data.decode('utf-8', errors='ignore')

    if len(raw_data.strip()) > 0:
        latest_output = raw_data
    else:
        latest_output = "Command execute ho gayi (No text output)."

    return "OK"


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=False)
