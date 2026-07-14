"""任务 CRUD、统计、导出、开放查询。"""
import io
from datetime import datetime

from flask import Blueprint, request, jsonify, Response, session

from config import STATUS_MAP, PROJECTS, PER_PAGE_MAX, LOCAL_TZ
from db import get_db, log_op, row_to_dict
from .auth import login_required

bp = Blueprint("tasks", __name__)


@bp.route("/api/tasks", methods=["GET"])
@login_required
def list_tasks():
    task_no = request.args.get("task_no", "").strip()
    keyword = request.args.get("q", "").strip()
    status = request.args.get("status", "").strip()
    project = request.args.get("project", "").strip()
    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("per_page", 10, type=int)

    # 输入校验
    if page < 1:
        page = 1
    if per_page < 1:
        per_page = 10
    if per_page > PER_PAGE_MAX:
        per_page = PER_PAGE_MAX
    if status and not status.isdigit():
        return jsonify({"error": "invalid status"}), 400
    if project and project not in PROJECTS:
        return jsonify({"error": "invalid project"}), 400

    conditions = []
    params = []
    if task_no:
        conditions.append("task_no = ?")
        params.append(task_no)
    if keyword:
        conditions.append("title LIKE ?")
        params.append(f"%{keyword}%")
    if status:
        conditions.append("status = ?")
        params.append(int(status))
    if project:
        conditions.append("project = ?")
        params.append(project)

    where = " AND ".join(conditions) if conditions else "1=1"
    with get_db() as conn:
        total = conn.execute(
            f"SELECT COUNT(*) as cnt FROM tasks WHERE {where}", params
        ).fetchone()["cnt"]
        offset = (page - 1) * per_page
        rows = conn.execute(
            f"SELECT * FROM tasks WHERE {where} ORDER BY id DESC LIMIT ? OFFSET ?",
            params + [per_page, offset],
        ).fetchall()

    return jsonify({
        "tasks": [row_to_dict(r) for r in rows],
        "total": total,
        "page": page,
        "per_page": per_page
    })


@bp.route("/api/tasks/stats")
@login_required
def task_stats():
    with get_db() as conn:
        rows = conn.execute(
            "SELECT status, COUNT(*) as cnt FROM tasks GROUP BY status"
        ).fetchall()
        total = conn.execute("SELECT COUNT(*) as cnt FROM tasks").fetchone()["cnt"]
    stats = {1: 0, 2: 0, 3: 0, 4: 0}
    for r in rows:
        stats[r["status"]] = r["cnt"]
    return jsonify({
        "total": total,
        "developing": stats[1],
        "testing": stats[2],
        "releasing": stats[3],
        "released": stats[4]
    })


@bp.route("/api/tasks/export")
@login_required
def export_tasks():
    """导出当前筛选条件下的全部任务为 Markdown，按项目分组"""
    task_no = request.args.get("task_no", "").strip()
    keyword = request.args.get("q", "").strip()
    status = request.args.get("status", "").strip()
    project = request.args.get("project", "").strip()

    conditions = []
    params = []
    if task_no:
        conditions.append("task_no = ?")
        params.append(task_no)
    if keyword:
        conditions.append("title LIKE ?")
        params.append(f"%{keyword}%")
    if status and status.isdigit():
        conditions.append("status = ?")
        params.append(int(status))
    if project and project in PROJECTS:
        conditions.append("project = ?")
        params.append(project)

    where = " AND ".join(conditions) if conditions else "1=1"
    with get_db() as conn:
        rows = conn.execute(
            f"SELECT * FROM tasks WHERE {where} ORDER BY project ASC, id DESC", params
        ).fetchall()

    # 按项目分组
    grouped = {}
    for r in rows:
        d = row_to_dict(r)
        grouped.setdefault(d["project"] or "未分类", []).append(d)

    def md_cell(s):
        """转义 Markdown 表格单元格内的特殊字符：换行转 <br>，竖线转义"""
        if not s:
            return "-"
        return str(s).replace("|", "\\|").replace("\n", "<br>").replace("\r", "")

    out = io.StringIO()
    out.write("# 开发任务导出\n\n")
    out.write(f"> 导出时间: {datetime.now(LOCAL_TZ).strftime('%Y-%m-%d %H:%M:%S')}  \n")
    out.write(f"> 任务总数: {len(rows)}  \n")
    out.write(f"> 筛选条件: 任务号={task_no or '-'}，标题={keyword or '-'}，项目={project or '全部'}，状态={STATUS_MAP.get(int(status), '全部') if status else '全部'}\n\n")
    out.write("---\n\n")

    if not grouped:
        out.write("无符合条件的任务。\n")
    else:
        first = True
        for proj, items in grouped.items():
            if not first:
                out.write("\n---\n\n")
            first = False
            out.write(f"## 项目: {proj}（{len(items)} 条）\n\n")
            out.write("| 任务号 | 标题 | 状态 | 描述 | 备注 | 更新时间 |\n")
            out.write("| :---: | :--- | :---: | :--- | :--- | :---: |\n")
            for t in items:
                out.write("| " + md_cell(t["task_no"]) + " | "
                          + md_cell(t["title"]) + " | "
                          + md_cell(STATUS_MAP.get(t["status"], "")) + " | "
                          + md_cell(t["description"]) + " | "
                          + md_cell(t["remark"]) + " | "
                          + md_cell(t["updated_at"]) + " |\n")

    md_bytes = out.getvalue().encode("utf-8")
    fname = f"tasks_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md"
    return Response(
        md_bytes,
        mimetype="text/markdown; charset=utf-8",
        headers={"Content-Disposition": f"attachment; filename={fname}"}
    )


@bp.route("/api/tasks", methods=["POST"])
@login_required
def create_task():
    data = request.get_json(silent=True) or {}
    title = (data.get("title") or "").strip()
    if not title:
        return jsonify({"error": "title is required"}), 400
    task_no = (data.get("task_no") or "").strip()
    # 校验编号唯一性
    if task_no:
        with get_db() as conn:
            existing = conn.execute("SELECT id FROM tasks WHERE task_no = ?", (task_no,)).fetchone()
            if existing:
                return jsonify({"error": "任务编号已存在"}), 400
    project = (data.get("project") or "").strip()
    if project and project not in PROJECTS:
        return jsonify({"error": "invalid project"}), 400
    status = data.get("status", 1)
    try:
        status = int(status)
        if status not in STATUS_MAP:
            raise ValueError
    except (TypeError, ValueError):
        return jsonify({"error": "invalid status"}), 400

    desc = data.get("description", "") or ""
    remark = data.get("remark", "") or ""

    with get_db() as conn:
        cur = conn.execute(
            "INSERT INTO tasks (task_no, project, title, description, remark, status) VALUES (?, ?, ?, ?, ?, ?)",
            (task_no, project, title, desc, remark, status),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM tasks WHERE id = ?", (cur.lastrowid,)).fetchone()

    log_op("create", row["id"], target_no=task_no,
           detail=f"创建任务: {title}",
           operator=session.get("user", ""),
           changes=[
               {"field": "task_no", "new": task_no},
               {"field": "project", "new": project},
               {"field": "title", "new": title},
               {"field": "status", "new": STATUS_MAP.get(status, "")},
           ])
    return jsonify(row_to_dict(row)), 201


@bp.route("/api/tasks/<int:task_id>", methods=["GET"])
@login_required
def get_task(task_id):
    with get_db() as conn:
        row = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
    if not row:
        return jsonify({"error": "not found"}), 404
    return jsonify(row_to_dict(row))


@bp.route("/api/open/task/<task_no>", methods=["GET"])
def get_task_by_no_open(task_no):
    """开放接口：根据任务编号查询任务详情，无需登录"""
    with get_db() as conn:
        row = conn.execute("SELECT * FROM tasks WHERE task_no = ?", (task_no,)).fetchone()
    if not row:
        return jsonify({"error": "not found"}), 404
    d = row_to_dict(row)
    # 返回精简字段
    return jsonify({
        "task_no": d["task_no"],
        "project": d["project"],
        "title": d["title"],
        "description": d["description"],
        "remark": d["remark"],
        "status": d["status"],
        "status_name": STATUS_MAP.get(d["status"], ""),
        "created_at": d["created_at"],
        "updated_at": d["updated_at"],
        "url": f"/api/open/task/{task_no}",
    })


@bp.route("/api/tasks/<int:task_id>", methods=["PUT"])
@login_required
def update_task(task_id):
    data = request.get_json(silent=True) or {}
    title = (data.get("title") or "").strip()
    if not title:
        return jsonify({"error": "title is required"}), 400
    project = (data.get("project") or "").strip()
    if project and project not in PROJECTS:
        return jsonify({"error": "invalid project"}), 400
    status = data.get("status", 1)
    try:
        status = int(status)
        if status not in STATUS_MAP:
            raise ValueError
    except (TypeError, ValueError):
        return jsonify({"error": "invalid status"}), 400

    task_no = (data.get("task_no") or "").strip()
    # 校验编号唯一性（排除当前任务）
    if task_no:
        with get_db() as conn:
            existing = conn.execute("SELECT id FROM tasks WHERE task_no = ? AND id != ?", (task_no, task_id)).fetchone()
            if existing:
                return jsonify({"error": "任务编号已存在"}), 400
    desc = data.get("description", "") or ""
    remark = data.get("remark", "") or ""

    with get_db() as conn:
        old = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
        if not old:
            return jsonify({"error": "not found"}), 404
        conn.execute(
            "UPDATE tasks SET task_no=?, project=?, title=?, description=?, remark=?, status=?, updated_at=CURRENT_TIMESTAMP WHERE id=?",
            (task_no, project, title, desc, remark, status, task_id),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()

    # 对比变更
    changes = []
    field_map = {"task_no": task_no, "project": project, "title": title,
                 "description": desc, "remark": remark, "status": STATUS_MAP.get(status, "")}
    old_map = {"task_no": old["task_no"], "project": old["project"], "title": old["title"],
               "description": old["description"], "remark": old["remark"],
               "status": STATUS_MAP.get(old["status"], "")}
    for f, new_val in field_map.items():
        old_val = old_map[f]
        if str(old_val) != str(new_val):
            changes.append({"field": f, "old": old_val, "new": new_val})
    log_op("update", task_id, target_no=task_no, detail=f"更新任务: {title}",
           operator=session.get("user", ""),
           changes=changes if changes else None)
    return jsonify(row_to_dict(row))


@bp.route("/api/tasks/<int:task_id>", methods=["PATCH"])
@login_required
def patch_task(task_id):
    """真正的 PATCH：只更新传入字段"""
    data = request.get_json(silent=True) or {}
    if not data:
        return jsonify({"error": "empty body"}), 400

    allowed = {"task_no", "project", "title", "description", "remark", "status"}
    updates = {k: v for k, v in data.items() if k in allowed}
    if not updates:
        return jsonify({"error": "no valid fields"}), 400

    if "project" in updates and updates["project"] and updates["project"] not in PROJECTS:
        return jsonify({"error": "invalid project"}), 400
    if "status" in updates:
        try:
            updates["status"] = int(updates["status"])
            if updates["status"] not in STATUS_MAP:
                raise ValueError
        except (TypeError, ValueError):
            return jsonify({"error": "invalid status"}), 400
    if "title" in updates:
        updates["title"] = (updates["title"] or "").strip()
        if not updates["title"]:
            return jsonify({"error": "title cannot be empty"}), 400
    # 校验编号唯一性（排除当前任务）
    if "task_no" in updates and updates["task_no"]:
        with get_db() as conn:
            existing = conn.execute("SELECT id FROM tasks WHERE task_no = ? AND id != ?", (updates["task_no"], task_id)).fetchone()
            if existing:
                return jsonify({"error": "任务编号已存在"}), 400
    for k in ("task_no", "description", "remark"):
        if k in updates:
            updates[k] = updates[k] or ""

    set_clause = ", ".join(f"{k}=?" for k in updates)
    params = list(updates.values()) + [task_id]

    with get_db() as conn:
        old = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
        if not old:
            return jsonify({"error": "not found"}), 404
        conn.execute(
            f"UPDATE tasks SET {set_clause}, updated_at=CURRENT_TIMESTAMP WHERE id=?",
            params,
        )
        conn.commit()
        row = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()

    # 对比变更
    changes = []
    for f, new_val in updates.items():
        old_val = old[f]
        if f == "status":
            old_val = STATUS_MAP.get(old_val, old_val)
            new_val = STATUS_MAP.get(new_val, new_val)
        if str(old_val) != str(new_val):
            changes.append({"field": f, "old": old_val, "new": new_val})
    log_op("patch", task_id, target_no=old["task_no"], detail=f"修改任务: {old['title']}",
           operator=session.get("user", ""),
           changes=changes if changes else None)
    return jsonify(row_to_dict(row))


@bp.route("/api/tasks/<int:task_id>", methods=["DELETE"])
@login_required
def delete_task(task_id):
    with get_db() as conn:
        row = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
        conn.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
        conn.commit()
    if row:
        detail = f"删除任务: [{row['task_no'] or '-'}] {row['title']} (项目:{row['project']}, 状态:{STATUS_MAP.get(row['status'], '')})"
    else:
        detail = f"删除任务: #{task_id}"
    log_op("delete", task_id, target_no=row["task_no"] if row else "", detail=detail,
           operator=session.get("user", ""))
    return "", 204
