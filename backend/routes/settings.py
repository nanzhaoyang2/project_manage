"""系统设置：Redmine Cookie 配置（AI 配置已移除）。"""
import json

from flask import Blueprint, request, jsonify, session

from config import REDMINE_CONFIG_FILE
from db import log_op
from .redmine import get_redmine_cookie
from .auth import login_required

bp = Blueprint("settings", __name__)


@bp.route("/api/settings/redmine", methods=["GET"])
@login_required
def get_redmine_settings():
    """读取 Redmine 配置（cookie 脱敏返回）"""
    cookie = get_redmine_cookie()
    masked = ""
    if cookie:
        # 只返回前后各 20 字符，中间用 * 代替
        if len(cookie) > 50:
            masked = cookie[:20] + "..." + "*" * 20 + "..." + cookie[-20:]
        else:
            masked = "*" * len(cookie)
    return jsonify({"configured": bool(cookie), "preview": masked})


@bp.route("/api/settings/redmine", methods=["POST"])
@login_required
def save_redmine_settings():
    """保存 Redmine Cookie 到配置文件"""
    data = request.get_json(silent=True) or {}
    cookie = (data.get("cookie") or "").strip()
    if not cookie:
        return jsonify({"error": "Cookie 不能为空"}), 400
    with open(REDMINE_CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump({"cookie": cookie}, f, ensure_ascii=False)
    log_op("settings", detail="更新 Redmine Cookie 配置", operator=session.get("user", ""))
    return jsonify({"ok": True})
