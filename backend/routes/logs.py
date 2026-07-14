"""操作日志查询。"""
from flask import Blueprint, request, jsonify

from config import PER_PAGE_MAX
from db import get_db, row_to_dict
from .auth import login_required

bp = Blueprint("logs", __name__)


@bp.route("/api/logs")
@login_required
def list_logs():
    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("per_page", 50, type=int)
    if page < 1:
        page = 1
    if per_page < 1 or per_page > PER_PAGE_MAX:
        per_page = 50
    offset = (page - 1) * per_page
    with get_db() as conn:
        total = conn.execute("SELECT COUNT(*) as cnt FROM op_logs").fetchone()["cnt"]
        rows = conn.execute(
            "SELECT * FROM op_logs ORDER BY id DESC LIMIT ? OFFSET ?",
            (per_page, offset),
        ).fetchall()
    return jsonify({
        "logs": [row_to_dict(r) for r in rows],
        "total": total,
        "page": page,
        "per_page": per_page,
    })
