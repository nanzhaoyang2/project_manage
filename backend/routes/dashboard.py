"""仪表盘聚合统计接口。

一次性返回首页看板所需的全部数据，避免前端多次请求：
- kpi：任务总量、各状态数量、本周新增 / 本周完成
- status_distribution：状态分布（用于环形图）
- project_distribution：各项目任务数及状态明细（用于条形图）
- trend：近 8 周「新增 vs 完成」趋势（用于折线/面积图）
- redmine：Redmine 配置状态
- recent：最近操作动态
"""
from datetime import datetime, timedelta
import json
import os

from flask import Blueprint, jsonify
from config import STATUS_MAP, PROJECTS, LOCAL_TZ, REDMINE_BASE, REDMINE_CONFIG_FILE
from db import get_db, row_to_dict
from .auth import login_required

bp = Blueprint("dashboard", __name__)

STATUS_COLORS = {1: "#6366f1", 2: "#06b6d4", 3: "#f59e0b", 4: "#94a3b8"}
PROJECT_COLORS = {"CRM": "#f59e0b", "LMS": "#3b82f6", "PSM": "#10b981"}


def _week_start(d):
    """返回 d 所在周的周一。"""
    return d - timedelta(days=d.weekday())


@bp.route("/api/dashboard/stats")
@login_required
def dashboard_stats():
    now = datetime.now(LOCAL_TZ)
    ws = _week_start(now.date())
    ws_iso = ws.isoformat()
    we_iso = (ws + timedelta(days=7)).isoformat()

    with get_db() as conn:
        total = conn.execute("SELECT COUNT(*) cnt FROM tasks").fetchone()["cnt"]
        status_rows = conn.execute(
            "SELECT status, COUNT(*) cnt FROM tasks GROUP BY status"
        ).fetchall()
        week_added = conn.execute(
            "SELECT COUNT(*) cnt FROM tasks WHERE created_at >= ?", (ws_iso,)
        ).fetchone()["cnt"]
        week_completed = conn.execute(
            "SELECT COUNT(*) cnt FROM tasks WHERE status=4 AND updated_at >= ?", (ws_iso,)
        ).fetchone()["cnt"]
        proj_rows = conn.execute(
            "SELECT project, status, COUNT(*) cnt FROM tasks GROUP BY project, status"
        ).fetchall()
        # 趋势：最近 8 周（含本周）
        trend = []
        for i in range(7, -1, -1):
            w = ws - timedelta(days=7 * i)
            w0 = w.isoformat()
            w1 = (w + timedelta(days=7)).isoformat()
            added = conn.execute(
                "SELECT COUNT(*) cnt FROM tasks WHERE created_at >= ? AND created_at < ?",
                (w0, w1),
            ).fetchone()["cnt"]
            completed = conn.execute(
                "SELECT COUNT(*) cnt FROM tasks WHERE status=4 AND updated_at >= ? AND updated_at < ?",
                (w0, w1),
            ).fetchone()["cnt"]
            trend.append({
                "week": f"{w.month}/{w.day}",
                "added": added,
                "completed": completed,
            })
        recent_rows = conn.execute(
            "SELECT * FROM op_logs ORDER BY id DESC LIMIT 8"
        ).fetchall()
        # 本周具体任务列表（用于首页「本周新增 / 本周完成」展示）
        week_added_list = [
            row_to_dict(r) for r in conn.execute(
                "SELECT * FROM tasks WHERE created_at >= ? ORDER BY created_at DESC LIMIT 15",
                (ws_iso,),
            ).fetchall()
        ]
        week_completed_list = [
            row_to_dict(r) for r in conn.execute(
                "SELECT * FROM tasks WHERE status=4 AND updated_at >= ? ORDER BY updated_at DESC LIMIT 15",
                (ws_iso,),
            ).fetchall()
        ]

    status_counts = {r["status"]: r["cnt"] for r in status_rows}
    status_distribution = [
        {
            "status": s,
            "name": STATUS_MAP[s],
            "count": status_counts.get(s, 0),
            "color": STATUS_COLORS[s],
        }
        for s in sorted(STATUS_MAP)
    ]

    proj_map = {p: {1: 0, 2: 0, 3: 0, 4: 0, "total": 0} for p in PROJECTS}
    for r in proj_rows:
        p = r["project"]
        if p in proj_map:
            proj_map[p][r["status"]] = r["cnt"]
            proj_map[p]["total"] += r["cnt"]
    project_distribution = [
        {
            "project": p,
            "count": proj_map[p]["total"],
            "by_status": {k: proj_map[p][k] for k in (1, 2, 3, 4)},
            "color": PROJECT_COLORS.get(p, "#94a3b8"),
        }
        for p in PROJECTS
    ]

    # Redmine 配置状态（仅判断是否已配置 cookie，不泄露内容）
    redmine = {"configured": False, "has_cookie": False, "base": REDMINE_BASE}
    try:
        if os.path.exists(REDMINE_CONFIG_FILE):
            with open(REDMINE_CONFIG_FILE, "r", encoding="utf-8") as f:
                cfg = json.load(f)
            redmine["configured"] = True
            redmine["has_cookie"] = bool(cfg.get("cookie"))
    except Exception:
        pass

    recent = []
    for r in recent_rows:
        d = row_to_dict(r)
        recent.append({
            "action": d["action"],
            "detail": d["detail"],
            "operator": d["operator"],
            "created_at": d["created_at"],
        })

    return jsonify({
        "kpi": {
            "total": total,
            "developing": status_counts.get(1, 0),
            "testing": status_counts.get(2, 0),
            "releasing": status_counts.get(3, 0),
            "released": status_counts.get(4, 0),
            "week_added": week_added,
            "week_completed": week_completed,
        },
        "status_distribution": status_distribution,
        "project_distribution": project_distribution,
        "trend": trend,
        "redmine": redmine,
        "recent": recent,
        "week_added_tasks": week_added_list,
        "week_completed_tasks": week_completed_list,
    })
