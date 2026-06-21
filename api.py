import base64
from flask import Blueprint, g, jsonify, request
from cryptography.hazmat.primitives import serialization
from auth import public_key, get_public_key_pem, decode_token
from db import get_db
import jwt

bp = Blueprint("api", __name__, url_prefix="/api")

@bp.route("/public-key")
def public_key_endpoint():
    return jsonify({
        "algorithm": "RS256",
        "pem": get_public_key_pem(),
        "der_b64": base64.b64encode(
            public_key.public_bytes(
                encoding=serialization.Encoding.DER,
                format=serialization.PublicFormat.SubjectPublicKeyInfo
            )
        ).decode(),
    })

@bp.route("/me")
def me():
    if not g.user:
        return jsonify({"error": "Unauthorized"}), 401
    return jsonify({
        "id": g.user["id"],
        "email": g.user["email"],
        "name": g.user.get("name"),
        "role": g.user["role"],
        "avatar": g.user.get("avatar", ""),
        "joined": g.user.get("joined")
    })

@bp.route("/admin/users")
def admin_users():
    if not g.user:
        return jsonify({"error": "Unauthorized"}), 401
    if g.user["role"] != "admin":
        return jsonify({"error": "Forbidden"}), 403
    rows = get_db().execute(
        "SELECT id, email, name, role, joined, avatar FROM users"
    ).fetchall()
    return jsonify([dict(r) for r in rows])

@bp.route("/articles")
def articles():
    limit = request.args.get('limit', 10, type=int)
    offset = request.args.get('offset', 0, type=int)
    rows = get_db().execute(
        "SELECT * FROM articles ORDER BY id DESC LIMIT ? OFFSET ?",
        (limit, offset)
    ).fetchall()
    return jsonify([dict(r) for r in rows])

@bp.route("/article/<int:article_id>")
def get_article(article_id):
    row = get_db().execute("SELECT * FROM articles WHERE id = ?", (article_id,)).fetchone()
    if not row:
        return jsonify({"error": "Article not found"}), 404
    return jsonify(dict(row))

@bp.route("/verify-token", methods=["POST"])
def verify_token():
    token = request.json.get("token", "")
    if not token:
        return jsonify({"valid": False, "error": "No token provided"}), 400
    
    payload = decode_token(token)
    if payload:
        return jsonify({"valid": True, "payload": payload})
    return jsonify({"valid": False, "error": "Invalid token"})