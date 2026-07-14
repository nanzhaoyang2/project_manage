"""认证：登录 / 登出 / 当前用户，以及 login_required 装饰器。"""
from functools import wraps

from flask import Blueprint, request, jsonify, session

from config import AUTH_USER, AUTH_PASS

bp = Blueprint("auth", __name__)


def login_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        # 前后端分离：未登录一律返回 401，由前端路由拦截跳转登录页
        if not session.get("user"):
            return jsonify({"error": "unauthorized"}), 401
        return f(*args, **kwargs)
    return wrapper


@bp.route("/api/login", methods=["POST"])
def api_login():
    data = request.get_json(silent=True) or {}
    u = (data.get("username") or "").strip()
    p = (data.get("password") or "").strip()
    if u == AUTH_USER and p == AUTH_PASS:
        session["user"] = u
        return jsonify({"ok": True, "user": u})
    return jsonify({"error": "用户名或密码错误"}), 401


@bp.route("/api/logout", methods=["POST"])
def api_logout():
    session.pop("user", None)
    return jsonify({"ok": True})


@bp.route("/api/me")
def api_me():
    if session.get("user"):
        return jsonify({"user": session["user"]})
    return jsonify({"user": None}), 401
