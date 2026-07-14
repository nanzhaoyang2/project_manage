"""周报记录：增删改查、Excel 导出、从任务导入。"""
import io
from datetime import datetime, timedelta
from urllib.parse import quote

from flask import Blueprint, request, jsonify, Response, session
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, Border, Side

from config import LOCAL_TZ
from db import get_db, log_op, row_to_dict
from .auth import login_required

bp = Blueprint("weekly", __name__)


@bp.route("/api/weekly-report/items", methods=["GET"])
@login_required
def list_weekly_report_items():
    week_start = request.args.get("week_start", "").strip()
    if not week_start:
        today = datetime.now(LOCAL_TZ).date()
        week_start = (today - timedelta(days=today.weekday())).isoformat()
    try:
        ws = datetime.strptime(week_start, "%Y-%m-%d").date()
    except ValueError:
        return jsonify({"error": "invalid week_start format, use YYYY-MM-DD"}), 400
    we = ws + timedelta(days=6)
    with get_db() as conn:
        rows = conn.execute(
            "SELECT * FROM weekly_report_items WHERE report_date >= ? AND report_date <= ? ORDER BY report_date ASC, id ASC",
            (ws.isoformat(), we.isoformat()),
        ).fetchall()
    items = [row_to_dict(r) for r in rows]
    return jsonify({"items": items, "week_start": ws.isoformat(), "week_end": we.isoformat()})


@bp.route("/api/weekly-report/items", methods=["POST"])
@login_required
def create_weekly_report_item():
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "南朝阳").strip()
    report_date = (data.get("report_date") or "").strip()
    task_content = (data.get("task_content") or "").strip()
    if not report_date:
        return jsonify({"error": "report_date is required"}), 400
    if not task_content:
        return jsonify({"error": "task_content is required"}), 400
    try:
        datetime.strptime(report_date, "%Y-%m-%d")
    except ValueError:
        return jsonify({"error": "invalid date format, use YYYY-MM-DD"}), 400
    start_time = (data.get("start_time") or "").strip()
    end_time = (data.get("end_time") or "").strip()
    collaborator = (data.get("collaborator") or "").strip()
    with get_db() as conn:
        cur = conn.execute(
            "INSERT INTO weekly_report_items (name, report_date, task_content, start_time, end_time, collaborator) VALUES (?, ?, ?, ?, ?, ?)",
            (name, report_date, task_content, start_time, end_time, collaborator),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM weekly_report_items WHERE id = ?", (cur.lastrowid,)).fetchone()
    log_op("weekly_report_create", row["id"], detail=f"新增周报记录: {report_date}",
           operator=session.get("user", ""))
    return jsonify(row_to_dict(row)), 201


@bp.route("/api/weekly-report/items/<int:item_id>", methods=["PUT"])
@login_required
def update_weekly_report_item(item_id):
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "南朝阳").strip()
    report_date = (data.get("report_date") or "").strip()
    task_content = (data.get("task_content") or "").strip()
    if not report_date:
        return jsonify({"error": "report_date is required"}), 400
    if not task_content:
        return jsonify({"error": "task_content is required"}), 400
    try:
        datetime.strptime(report_date, "%Y-%m-%d")
    except ValueError:
        return jsonify({"error": "invalid date format, use YYYY-MM-DD"}), 400
    start_time = (data.get("start_time") or "").strip()
    end_time = (data.get("end_time") or "").strip()
    collaborator = (data.get("collaborator") or "").strip()
    with get_db() as conn:
        old = conn.execute("SELECT * FROM weekly_report_items WHERE id = ?", (item_id,)).fetchone()
        if not old:
            return jsonify({"error": "not found"}), 404
        conn.execute(
            "UPDATE weekly_report_items SET name=?, report_date=?, task_content=?, start_time=?, end_time=?, collaborator=?, updated_at=CURRENT_TIMESTAMP WHERE id=?",
            (name, report_date, task_content, start_time, end_time, collaborator, item_id),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM weekly_report_items WHERE id = ?", (item_id,)).fetchone()
    log_op("weekly_report_update", item_id, detail=f"更新周报记录: {report_date}",
           operator=session.get("user", ""))
    return jsonify(row_to_dict(row))


@bp.route("/api/weekly-report/items/<int:item_id>", methods=["DELETE"])
@login_required
def delete_weekly_report_item(item_id):
    with get_db() as conn:
        row = conn.execute("SELECT * FROM weekly_report_items WHERE id = ?", (item_id,)).fetchone()
        if not row:
            return jsonify({"error": "not found"}), 404
        conn.execute("DELETE FROM weekly_report_items WHERE id = ?", (item_id,))
        conn.commit()
    log_op("weekly_report_delete", item_id, detail=f"删除周报记录: {row['report_date']}",
           operator=session.get("user", ""))
    return "", 204


@bp.route("/api/weekly-report/export", methods=["GET"])
@login_required
def export_weekly_report():
    week_start = request.args.get("week_start", "").strip()
    if not week_start:
        today = datetime.now(LOCAL_TZ).date()
        week_start = (today - timedelta(days=today.weekday())).isoformat()
    try:
        ws = datetime.strptime(week_start, "%Y-%m-%d").date()
    except ValueError:
        return jsonify({"error": "invalid week_start format"}), 400
    we = ws + timedelta(days=6)

    with get_db() as conn:
        rows = conn.execute(
            "SELECT * FROM weekly_report_items WHERE report_date >= ? AND report_date <= ? ORDER BY report_date ASC, id ASC",
            (ws.isoformat(), we.isoformat()),
        ).fetchall()

    items = [dict(r) for r in rows]

    wb = Workbook()
    wsheet = wb.active
    wsheet.title = "Sheet1"

    # 列宽
    wsheet.column_dimensions['A'].width = 8.18
    wsheet.column_dimensions['B'].width = 8.18
    wsheet.column_dimensions['C'].width = 56.94
    wsheet.column_dimensions['D'].width = 9.17
    wsheet.column_dimensions['E'].width = 11.09
    wsheet.column_dimensions['F'].width = 22.5

    # 通用样式
    thin_border = Border(
        top=Side(style='thin'),
        bottom=Side(style='thin'),
        left=Side(style='thin'),
        right=Side(style='thin'),
    )
    header_font = Font(name='等线', size=11, bold=True)
    data_font = Font(name='等线', size=11)
    center_align = Alignment(horizontal='center', vertical='center')
    left_wrap_align = Alignment(horizontal='left', vertical='center', wrap_text=True)

    # 表头
    headers = ["姓名", "日期", "任务", "起始时间", "截至时间", "协同人"]
    for col_idx, h in enumerate(headers, 1):
        cell = wsheet.cell(row=1, column=col_idx, value=h)
        cell.font = header_font
        cell.alignment = center_align
        cell.border = thin_border
    wsheet.row_dimensions[1].height = 36

    # 数据行
    row_num = 2
    for item in items:
        report_date = item["report_date"]
        try:
            dt = datetime.strptime(report_date, "%Y-%m-%d")
            date_display = dt.strftime("%Y/%m/%d")
        except ValueError:
            date_display = report_date

        wsheet.cell(row=row_num, column=1, value=item["name"]).font = data_font
        wsheet.cell(row=row_num, column=1).alignment = center_align
        wsheet.cell(row=row_num, column=1).border = thin_border

        wsheet.cell(row=row_num, column=2, value=date_display).font = data_font
        wsheet.cell(row=row_num, column=2).alignment = center_align
        wsheet.cell(row=row_num, column=2).border = thin_border

        wsheet.cell(row=row_num, column=3, value=item["task_content"]).font = data_font
        wsheet.cell(row=row_num, column=3).alignment = left_wrap_align
        wsheet.cell(row=row_num, column=3).border = thin_border

        wsheet.cell(row=row_num, column=4, value=item["start_time"]).font = data_font
        wsheet.cell(row=row_num, column=4).alignment = center_align
        wsheet.cell(row=row_num, column=4).border = thin_border

        wsheet.cell(row=row_num, column=5, value=item["end_time"]).font = data_font
        wsheet.cell(row=row_num, column=5).alignment = center_align
        wsheet.cell(row=row_num, column=5).border = thin_border

        wsheet.cell(row=row_num, column=6, value=item["collaborator"]).font = data_font
        wsheet.cell(row=row_num, column=6).alignment = center_align
        wsheet.cell(row=row_num, column=6).border = thin_border

        # 行高：根据任务内容行数计算
        content_lines = item["task_content"].count("\n") + 1
        row_height = max(40, content_lines * 18)
        wsheet.row_dimensions[row_num].height = row_height

        row_num += 1

    # 保存到内存
    output = io.BytesIO()
    wb.save(output)
    output.seek(0)

    if items:
        last_date = items[-1]['report_date'][5:].replace('-', '')
        name = items[0]['name']
    else:
        last_date = ws.strftime('%m%d')
        name = '南朝阳'
    fname = f"日常任务周报-{name}-{last_date}.xlsx"
    fname_encoded = quote(fname)
    return Response(
        output.getvalue(),
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename=weekly_report.xlsx; filename*=UTF-8''{fname_encoded}"}
    )


@bp.route("/api/weekly-report/import-tasks", methods=["POST"])
@login_required
def import_tasks_to_weekly_report():
    data = request.get_json(silent=True) or {}
    report_date = (data.get("report_date") or "").strip()
    task_ids = data.get("task_ids", [])
    if not report_date:
        return jsonify({"error": "report_date is required"}), 400
    try:
        datetime.strptime(report_date, "%Y-%m-%d")
    except ValueError:
        return jsonify({"error": "invalid date format"}), 400
    if not task_ids or not isinstance(task_ids, list):
        return jsonify({"error": "task_ids is required (array)"}), 400

    imported = 0
    with get_db() as conn:
        for tid in task_ids:
            task = conn.execute("SELECT * FROM tasks WHERE id = ?", (int(tid),)).fetchone()
            if not task:
                continue
            content = task["title"]
            if task["task_no"]:
                content = f"[{task['task_no']}] {content}"
            conn.execute(
                "INSERT INTO weekly_report_items (name, report_date, task_content) VALUES (?, ?, ?)",
                ("南朝阳", report_date, content),
            )
            imported += 1
        conn.commit()

    log_op("weekly_report_import", detail=f"从任务列表导入 {imported} 条到 {report_date}",
           operator=session.get("user", ""))
    return jsonify({"imported": imported})
