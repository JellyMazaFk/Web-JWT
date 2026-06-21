from flask import Flask, abort, g, make_response, redirect, render_template, request, url_for, jsonify, session
from functools import wraps
import jwt
import datetime
import hashlib
import base64
import json
import os
from dotenv import load_dotenv
from cryptography.hazmat.primitives import serialization

from api import bp as api_bp
from auth import create_token, decode_token, create_weak_token, WEAK_SECRETS, public_key
from db import close_db, get_db, init_db

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv('SECRET_KEY', 'ladybug_miraculous_secret_key_2026')
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max upload

app.teardown_appcontext(close_db)
app.register_blueprint(api_bp)

@app.before_request
def load_user():
    g.user = None
    token = request.cookies.get("session_token")
    if not token:
        return
    payload = decode_token(token)
    if not payload:
        return
    email = payload.get("sub", "")
    row = get_db().execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
    if row:
        g.user = dict(row)
        g.user['role'] = payload.get('role', g.user['role'])   # берём роль из токена

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not g.user:
            return redirect(url_for('login', next=request.url))
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not g.user:
            return redirect(url_for('login', next=request.url))
        if g.user['role'] != 'admin':
            abort(403)
        return f(*args, **kwargs)
    return decorated_function

@app.route("/")
def index():
    articles = get_db().execute(
        "SELECT * FROM articles ORDER BY id DESC LIMIT 10"
    ).fetchall()
    return render_template("index.html", user=g.user, articles=articles)

@app.route("/feed")
def feed():
    page = request.args.get('page', 1, type=int)
    per_page = 10
    offset = (page - 1) * per_page
    
    articles = get_db().execute(
        "SELECT * FROM articles ORDER BY id DESC LIMIT ? OFFSET ?",
        (per_page, offset)
    ).fetchall()
    
    total = get_db().execute("SELECT COUNT(*) FROM articles").fetchone()[0]
    total_pages = (total + per_page - 1) // per_page
    
    return render_template(
        "feed.html", 
        user=g.user, 
        articles=articles,
        page=page,
        total_pages=total_pages
    )

@app.route("/article/<int:article_id>")
def article(article_id):
    art = get_db().execute("SELECT * FROM articles WHERE id = ?", (article_id,)).fetchone()
    if not art:
        abort(404)
    others = get_db().execute(
        "SELECT * FROM articles WHERE id != ? ORDER BY RANDOM() LIMIT 3", 
        (article_id,)
    ).fetchall()
    return render_template("article.html", user=g.user, article=art, other_articles=others)

@app.route("/create", methods=["GET", "POST"])
@login_required
def create_article():
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        tag = request.form.get("tag", "").strip()
        category = request.form.get("category", "").strip()
        summary = request.form.get("summary", "").strip()
        content = request.form.get("content", "").strip()
        
        if not all([title, tag, category, summary, content]):
            return render_template("create_article.html", 
                user=g.user, error="All fields are required")
        
        db = get_db()
        db.execute("""
            INSERT INTO articles (title, tag, category, author, date, summary, content)
            VALUES (?, ?, ?, ?, date('now'), ?, ?)
        """, (title, tag, category, g.user['name'], summary, content))
        db.commit()
        
        return redirect(url_for('feed'))
    
    return render_template("create_article.html", user=g.user)

@app.route("/login", methods=["GET", "POST"])
def login():
    error = None
    next_url = request.args.get("next", "/")
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        row = get_db().execute(
            "SELECT * FROM users WHERE email = ? AND password = ?", (email, password)
        ).fetchone()
        if row:
            token = create_token(email, row["role"])
            resp = make_response(redirect(next_url))
            resp.set_cookie("session_token", token, httponly=True, samesite="Lax")
            return resp
        error = "Invalid email or password."
    return render_template("login.html", error=error, next=next_url)

@app.route("/logout")
def logout():
    resp = make_response(redirect(url_for("index")))
    resp.delete_cookie("session_token")
    return resp

@app.route("/profile")
@login_required
def profile():
    token = request.cookies.get("session_token", "")
    return render_template("profile.html", user=g.user, token=token)

@app.route("/profile/update", methods=["POST"])
@login_required
def update_profile():
    name = request.form.get("name", "").strip()
    avatar = request.form.get("avatar", "")
    
    if name:
        db = get_db()
        db.execute("UPDATE users SET name = ? WHERE id = ?", (name, g.user['id']))
        db.commit()
        g.user['name'] = name
    
    return redirect(url_for('profile'))

@app.route("/dashboard")
@admin_required
def dashboard():
    users = get_db().execute("SELECT * FROM users ORDER BY id").fetchall()
    articles = get_db().execute("SELECT * FROM articles ORDER BY id DESC").fetchall()
    return render_template("dashboard.html", user=g.user, articles=articles, users=users)

@app.route("/jwt-lab")
@login_required
def jwt_lab():
    token = request.cookies.get("session_token", "")
    return render_template("jwt_lab.html", user=g.user, weak_secrets=WEAK_SECRETS, token=token)

@app.route("/jwt-analyze", methods=["POST"])
@login_required
def jwt_analyze():
    token = request.form.get("token", "")
    if not token:
        return jsonify({"error": "No token provided"}), 400
    
    try:
        parts = token.split('.')
        if len(parts) != 3:
            return jsonify({"error": "Invalid JWT format"}), 400
        
        header = base64.urlsafe_b64decode(parts[0] + '==').decode('utf-8')
        payload = base64.urlsafe_b64decode(parts[1] + '==').decode('utf-8')
        
        header_json = json.loads(header)
        payload_json = json.loads(payload)
        alg = header_json.get('alg', 'unknown')
        
        results = {
            "header": header_json,
            "payload": payload_json,
            "alg": alg,
            "is_weak": False,
            "weak_secret": None,
            "signature_valid": False,
            "analysis": []
        }
        
        if alg == 'HS256':
            for secret in WEAK_SECRETS:
                try:
                    jwt.decode(token, secret, algorithms=['HS256'])
                    results["is_weak"] = True
                    results["weak_secret"] = secret
                    results["analysis"].append({
                        "type": "weak_secret_found",
                        "message": f"⚠️ WEAK SECRET FOUND! The token uses HS256 with secret: '{secret}'",
                        "severity": "critical"
                    })
                    break
                except:
                    continue
            else:
                results["analysis"].append({
                    "type": "info",
                    "message": "The token uses HS256 with a strong secret (not in common weak secrets list)",
                    "severity": "info"
                })
        elif alg == 'RS256':
            try:
                decoded = jwt.decode(token, public_key, algorithms=['RS256'])
                results["signature_valid"] = True
                results["analysis"].append({
                    "type": "rs256_valid",
                    "message": "✅ RS256 token signature is valid",
                    "severity": "success"
                })
            except Exception as e:
                results["analysis"].append({
                    "type": "rs256_invalid",
                    "message": f"❌ RS256 token signature verification failed: {str(e)}",
                    "severity": "error"
                })
        else:
            results["analysis"].append({
                "type": "unsupported_alg",
                "message": f"Algorithm '{alg}' is not supported for analysis",
                "severity": "warning"
            })
        
        if 'exp' in payload_json:
            exp_time = datetime.datetime.fromtimestamp(payload_json['exp'])
            if exp_time < datetime.datetime.now():
                results["analysis"].append({
                    "type": "expired",
                    "message": "⏰ Token has expired",
                    "severity": "warning"
                })
            else:
                time_left = exp_time - datetime.datetime.now()
                results["analysis"].append({
                    "type": "valid_exp",
                    "message": f"⏰ Token valid for {time_left.total_seconds():.0f} more seconds",
                    "severity": "success"
                })
        
        return jsonify(results)
    except Exception as e:
        return jsonify({"error": str(e)}), 400

@app.route("/jwt-forge", methods=["POST"])
@login_required
def jwt_forge():
    token = request.form.get("token", "")
    secret = request.form.get("secret", "")
    new_role = request.form.get("new_role", "admin")
    
    if not token or not secret:
        return jsonify({"error": "Token and secret required"}), 400
    
    try:
        header = jwt.get_unverified_header(token)
        payload = jwt.decode(token, secret, algorithms=['HS256'])
        payload['role'] = new_role
        forged_token = jwt.encode(payload, secret, algorithm='HS256')
        
        return jsonify({
            "success": True,
            "original_token": token,
            "forged_token": forged_token,
            "modified_payload": payload,
            "message": f"Token forged successfully! Role changed to '{new_role}'"
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 400

@app.route("/jwt-generate-weak", methods=["POST"])
@login_required
def jwt_generate_weak():
    secret = request.form.get("secret", "secret")
    role = request.form.get("role", "user")
    email = g.user['email']
    
    token = create_weak_token(email, role, secret)
    return jsonify({
        "token": token,
        "secret": secret,
        "algorithm": "HS256"
    })

@app.errorhandler(403)
def forbidden(e):
    return render_template("403.html", user=g.user), 403

@app.errorhandler(404)
def not_found(e):
    return render_template("404.html", user=g.user), 404

@app.errorhandler(500)
def internal_error(e):
    return render_template("500.html", user=g.user), 500

if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=5000, debug=True)