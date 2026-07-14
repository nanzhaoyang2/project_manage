# 周报记录功能 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 在现有任务管理系统中新增周报记录功能，支持 CRUD、从任务导入、以及导出与原 Excel 格式完全一致的 .xlsx 文件。

**Architecture:** Flask 后端新增 weekly_report_items 表和 6 个 API 接口，前端新增独立周报页面，使用 openpyxl 生成精确格式的 Excel 导出。

**Tech Stack:** Python 3, Flask, SQLite, openpyxl, HTML/CSS/JS (单文件 SPA 风格)

## Global Constraints

- 姓名字段默认值「南朝阳」，可修改
- 时间字段无默认值，用户自行填写
- 同一天支持多条记录
- 导出 Excel 格式必须与参考文件完全一致（字体：等线 11号、表头加粗、四边细线边框、指定列宽行高）
- 周选择器显示整周（周一到周日）
- 前端遵循现有代码风格（单 HTML 文件、内联 CSS/JS、无框架）

---

### Task 1: 依赖安装与数据库建表

**Files:**
- Modify: `E:/CODE/yanwen/issue/requirements.txt`
- Modify: `E:/CODE/yanwen/issue/app.py` (init_db 函数，约第 44-78 行)

**Interfaces:**
- Produces: `weekly_report_items` 表，供后续 Task 使用

- [ ] **Step 1: 更新 requirements.txt**

在 `requirements.txt` 中新增 openpyxl 依赖：

```
flask==3.1.1
openpyxl>=3.1.0
```

- [ ] **Step 2: 安装 openpyxl**

Run: `cd E:/CODE/yanwen/issue && pip install openpyxl>=3.1.0`

- [ ] **Step 3: 在 init_db() 中新增建表语句**

在 `app.py` 的 `init_db()` 函数末尾（`conn.execute("CREATE INDEX IF NOT EXISTS idx_tasks_created_at ...")` 之后）新增：

```python
        conn.execute("""
            CREATE TABLE IF NOT EXISTS weekly_report_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL DEFAULT '南朝阳',
                report_date DATE NOT NULL,
                task_content TEXT NOT NULL,
                start_time TEXT DEFAULT '',
                end_time TEXT DEFAULT '',
                collaborator TEXT DEFAULT '',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.execute("CREATE INDEX IF NOT EXISTS idx_wri_report_date ON weekly_report_items(report_date)")
```

- [ ] **Step 4: 验证建表**

Run: `cd E:/CODE/yanwen/issue && python -c "import sqlite3; conn=sqlite3.connect('tasks.db'); print([r[1] for r in conn.execute('PRAGMA table_info(weekly_report_items)').fetchall()])"`

Expected: `['id', 'name', 'report_date', 'task_content', 'start_time', 'end_time', 'collaborator', 'created_at', 'updated_at']`

- [ ] **Step 5: Commit**

```bash
git add requirements.txt app.py
git commit -m "feat(weekly-report): add openpyxl dependency and weekly_report_items table"
```

---

### Task 2: 周报 CRUD API

**Files:**
- Modify: `E:/CODE/yanwen/issue/app.py` (在 `init_db()` 调用之前新增路由)

**Interfaces:**
- Consumes: `weekly_report_items` 表 (Task 1)
- Produces: 4 个 API 端点，供前端 Task 5-7 使用
  - `GET /api/weekly-report/items?week_start=YYYY-MM-DD` → `{"items": [...], "week_start": "...", "week_end": "..."}`
  - `POST /api/weekly-report/items` → 单条记录 JSON
  - `PUT /api/weekly-report/items/<id>` → 单条记录 JSON
  - `DELETE /api/weekly-report/items/<id>` → 204

- [ ] **Step 1: 新增 GET /api/weekly-report/items 接口**

在 `app.py` 中 `# 模块导入时确保表存在` 注释之前新增：

```python
@app.route("/api/weekly-report/items", methods=["GET"])
@login_required
def list_weekly_report_items():
    week_start = request.args.get("week_start", "").strip()
    if not week_start:
        # 默认本周一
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
    items = []
    for r in rows:
        d = dict(r)
        d["created_at"] = to_local(d.get("created_at", ""))
        d["updated_at"] = to_local(d.get("updated_at", ""))
        items.append(d)
    return jsonify({"items": items, "week_start": ws.isoformat(), "week_end": we.isoformat()})
```

- [ ] **Step 2: 新增 POST /api/weekly-report/items 接口**

```python
@app.route("/api/weekly-report/items", methods=["POST"])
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
    d = dict(row)
    d["created_at"] = to_local(d.get("created_at", ""))
    d["updated_at"] = to_local(d.get("updated_at", ""))
    return jsonify(d), 201
```

- [ ] **Step 3: 新增 PUT /api/weekly-report/items/<id> 接口**

```python
@app.route("/api/weekly-report/items/<int:item_id>", methods=["PUT"])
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
    d = dict(row)
    d["created_at"] = to_local(d.get("created_at", ""))
    d["updated_at"] = to_local(d.get("updated_at", ""))
    return jsonify(d)
```

- [ ] **Step 4: 新增 DELETE /api/weekly-report/items/<id> 接口**

```python
@app.route("/api/weekly-report/items/<int:item_id>", methods=["DELETE"])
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
```

- [ ] **Step 5: 手动测试 API**

重启 Flask 应用后测试：

```bash
# 启动应用
cd E:/CODE/yanwen/issue && python app.py &

# 新增记录
curl -X POST http://localhost:5000/api/weekly-report/items \
  -H "Content-Type: application/json" \
  -b "session=<cookie>" \
  -d '{"name":"南朝阳","report_date":"2026-06-22","task_content":"1. 周会\n2. LMS导出功能开发","start_time":"09:30","end_time":"18:30"}'

# 查询本周记录
curl http://localhost:5000/api/weekly-report/items?week_start=2026-06-22 -b "session=<cookie>"
```

- [ ] **Step 6: Commit**

```bash
git add app.py
git commit -m "feat(weekly-report): add CRUD API endpoints"
```

---

### Task 3: Excel 导出 API

**Files:**
- Modify: `E:/CODE/yanwen/issue/app.py` (新增导出路由和 openpyxl 导入)

**Interfaces:**
- Consumes: `GET /api/weekly-report/items` 的数据结构 (Task 2)
- Produces: `GET /api/weekly-report/export?week_start=YYYY-MM-DD` → .xlsx 文件下载

- [ ] **Step 1: 在 app.py 顶部新增 openpyxl 导入**

在 `app.py` 文件顶部的 import 区域新增：

```python
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, Border, Side
```

- [ ] **Step 2: 新增导出接口**

在 Task 2 的路由之后新增：

```python
WEEKDAY_NAMES = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]

@app.route("/api/weekly-report/export", methods=["GET"])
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
        # 解析日期用于显示
        try:
            dt = datetime.strptime(report_date, "%Y-%m-%d")
            date_display = dt.strftime("%Y/%m/%d")
            weekday = WEEKDAY_NAMES[dt.weekday()]
        except ValueError:
            date_display = report_date
            weekday = ""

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

    fname = f"日常任务周报-{items[0]['name'] if items else '南朝阳'}-{ws.strftime('%m%d')}.xlsx"
    return Response(
        output.getvalue(),
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename*=UTF-8''{fname}"}
    )
```

- [ ] **Step 3: 手动测试导出**

先通过 Task 2 的 API 创建几条测试数据，然后访问：

```
http://localhost:5000/api/weekly-report/export?week_start=2026-06-22
```

下载的 Excel 文件应与参考文件格式一致。

- [ ] **Step 4: Commit**

```bash
git add app.py
git commit -m "feat(weekly-report): add Excel export with exact formatting"
```

---

### Task 4: 从任务列表导入 API

**Files:**
- Modify: `E:/CODE/yanwen/issue/app.py` (新增导入路由)

**Interfaces:**
- Consumes: `tasks` 表（现有）、`weekly_report_items` 表 (Task 1)
- Produces: `POST /api/weekly-report/import-tasks` → `{"imported": N}`

- [ ] **Step 1: 新增导入接口**

在 Task 3 的路由之后新增：

```python
@app.route("/api/weekly-report/import-tasks", methods=["POST"])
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
            # 构造任务内容：任务号 + 标题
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
```

- [ ] **Step 2: 手动测试导入**

```bash
curl -X POST http://localhost:5000/api/weekly-report/import-tasks \
  -H "Content-Type: application/json" \
  -b "session=<cookie>" \
  -d '{"report_date":"2026-06-23","task_ids":[1,2,3]}'
```

Expected: `{"imported": 3}` (假设 id 1,2,3 存在)

- [ ] **Step 3: Commit**

```bash
git add app.py
git commit -m "feat(weekly-report): add import from tasks API"
```

---

### Task 5: 周报页面 — 路由、导航与页面骨架

**Files:**
- Modify: `E:/CODE/yanwen/issue/app.py` (新增页面路由)
- Create: `E:/CODE/yanwen/issue/templates/weekly_report.html`
- Modify: `E:/CODE/yanwen/issue/templates/index.html` (导航栏新增周报按钮)

**Interfaces:**
- Consumes: Task 1-4 的所有 API
- Produces: 周报管理页面 `/weekly-report`

- [ ] **Step 1: 在 app.py 新增页面路由**

在 `index()` 路由之后新增：

```python
@app.route("/weekly-report")
def weekly_report():
    if not session.get("user"):
        return redirect(url_for("login"))
    return render_template("weekly_report.html", username=session.get("user"))
```

- [ ] **Step 2: 在 index.html 导航栏新增周报按钮**

在 `index.html` 的 header-right 区域（`<button class="btn btn-primary" onclick="openAdd()">` 之前）新增：

```html
    <a href="/weekly-report" class="btn btn-ghost btn-sm" title="周报管理">
      <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="4" width="18" height="18" rx="2" ry="2"/><line x1="16" y1="2" x2="16" y2="6"/><line x1="8" y1="2" x2="8" y2="6"/><line x1="3" y1="10" x2="21" y2="10"/></svg>
      周报
    </a>
```

- [ ] **Step 3: 创建 weekly_report.html 页面骨架**

创建 `templates/weekly_report.html`，包含完整的 HTML 结构、CSS 样式（复用 index.html 的设计语言）和页面骨架：

```html
<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='7' fill='%236366f1'/%3E%3Ctext x='16' y='22' font-family='Arial,sans-serif' font-size='18' font-weight='bold' fill='white' text-anchor='middle'%3EW%3C/text%3E%3C/svg%3E">
<title>周报管理</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
<style>
:root {
  --primary: #6366f1;
  --primary-hover: #4f46e5;
  --primary-light: #eef2ff;
  --primary-ultra-light: #f5f3ff;
  --danger: #ef4444;
  --danger-light: #fef2f2;
  --success: #10b981;
  --warning: #f59e0b;
  --gray-50: #f8fafc;
  --gray-100: #f1f5f9;
  --gray-200: #e2e8f0;
  --gray-300: #cbd5e1;
  --gray-400: #94a3b8;
  --gray-500: #64748b;
  --gray-600: #475569;
  --gray-700: #334155;
  --gray-800: #1e293b;
  --gray-900: #0f172a;
  --radius: 10px;
  --radius-lg: 14px;
  --shadow-sm: 0 1px 2px rgba(0,0,0,.04);
  --shadow: 0 1px 3px rgba(0,0,0,.06), 0 1px 2px rgba(0,0,0,.04);
  --shadow-md: 0 4px 6px -1px rgba(0,0,0,.06), 0 2px 4px -2px rgba(0,0,0,.04);
  --shadow-lg: 0 20px 40px -8px rgba(0,0,0,.12), 0 8px 16px -4px rgba(0,0,0,.06);
  --shadow-xl: 0 25px 50px -12px rgba(0,0,0,.18);
}
* { margin: 0; padding: 0; box-sizing: border-box; }
body { font-family: 'Inter', -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", "Microsoft YaHei", sans-serif; background: #f6f7fb; color: var(--gray-800); line-height: 1.6; -webkit-font-smoothing: antialiased; min-height: 100vh; }

/* Header */
.header { background: #fff; border-bottom: 1px solid var(--gray-200); padding: 0 32px; height: 60px; display: flex; justify-content: space-between; align-items: center; position: sticky; top: 0; z-index: 50; box-shadow: 0 1px 0 rgba(0,0,0,.02); }
.header-left { display: flex; align-items: center; gap: 14px; }
.logo { width: 36px; height: 36px; background: linear-gradient(135deg, #6366f1 0%, #8b5cf6 100%); border-radius: 10px; display: flex; align-items: center; justify-content: center; color: #fff; font-weight: 700; font-size: 16px; box-shadow: 0 2px 8px rgba(99,102,241,.3); }
.header h1 { font-size: 19px; font-weight: 700; color: var(--gray-900); letter-spacing: -0.4px; }

/* Buttons */
.btn { padding: 9px 18px; border: 1px solid transparent; border-radius: var(--radius); cursor: pointer; font-size: 13.5px; font-weight: 600; transition: all .2s cubic-bezier(.4,0,.2,1); display: inline-flex; align-items: center; gap: 7px; font-family: inherit; letter-spacing: -0.1px; text-decoration: none; }
.btn:active { transform: scale(.96); }
.btn-primary { background: linear-gradient(135deg, #6366f1 0%, #7c3aed 100%); color: #fff; box-shadow: 0 2px 8px rgba(99,102,241,.25); }
.btn-primary:hover { box-shadow: 0 4px 16px rgba(99,102,241,.35); transform: translateY(-1px); }
.btn-ghost { background: rgba(255,255,255,.7); color: var(--gray-600); border-color: var(--gray-200); }
.btn-ghost:hover { background: #fff; border-color: var(--gray-300); box-shadow: var(--shadow-sm); }
.btn-danger-ghost { background: transparent; color: var(--danger); border-color: transparent; padding: 6px 10px; }
.btn-danger-ghost:hover { background: var(--danger-light); }
.btn-icon { width: 34px; height: 34px; padding: 0; display: inline-flex; align-items: center; justify-content: center; border-radius: 8px; flex-shrink: 0; }
.btn-sm { padding: 6px 14px; font-size: 13px; }

/* Week selector */
.week-selector { padding: 20px 32px; display: flex; align-items: center; gap: 16px; }
.week-nav { display: flex; align-items: center; gap: 8px; }
.week-nav button { width: 36px; height: 36px; display: flex; align-items: center; justify-content: center; border: 1px solid var(--gray-200); border-radius: var(--radius); background: #fff; cursor: pointer; font-size: 16px; color: var(--gray-600); transition: all .15s; }
.week-nav button:hover { background: var(--gray-50); border-color: var(--gray-300); }
.week-label { font-size: 16px; font-weight: 600; color: var(--gray-800); min-width: 220px; text-align: center; }
.week-today-btn { font-size: 13px; color: var(--primary); cursor: pointer; font-weight: 500; }
.week-today-btn:hover { text-decoration: underline; }

/* Action bar */
.action-bar { padding: 0 32px 16px; display: flex; gap: 10px; }

/* Day group */
.day-group { margin: 0 32px 16px; background: #fff; border-radius: var(--radius-lg); border: 1px solid var(--gray-200); box-shadow: var(--shadow); overflow: hidden; }
.day-header { padding: 14px 20px; background: linear-gradient(180deg, var(--gray-50) 0%, #f8fafc 100%); border-bottom: 1px solid var(--gray-200); display: flex; justify-content: space-between; align-items: center; }
.day-date { font-size: 15px; font-weight: 600; color: var(--gray-800); }
.day-weekday { font-size: 13px; color: var(--gray-500); margin-left: 8px; }
.day-items { padding: 0; }
.day-item { padding: 14px 20px; border-bottom: 1px solid rgba(226,232,240,.5); display: flex; align-items: flex-start; gap: 16px; transition: background .15s; }
.day-item:last-child { border-bottom: none; }
.day-item:hover { background: rgba(99,102,241,.02); }
.item-content { flex: 1; min-width: 0; }
.item-task { font-size: 14px; color: var(--gray-800); white-space: pre-wrap; line-height: 1.6; }
.item-meta { display: flex; gap: 16px; margin-top: 6px; font-size: 12px; color: var(--gray-400); }
.item-meta span { display: flex; align-items: center; gap: 4px; }
.item-actions { display: flex; gap: 4px; flex-shrink: 0; }

/* Empty state */
.empty { text-align: center; padding: 60px 20px; }
.empty-icon { font-size: 48px; margin-bottom: 12px; opacity: .5; }
.empty-title { font-size: 16px; color: var(--gray-600); margin-bottom: 4px; font-weight: 600; }
.empty-desc { font-size: 14px; color: var(--gray-400); }

/* Modal */
.modal-mask { position: fixed; inset: 0; background: rgba(15,23,42,.45); backdrop-filter: blur(8px); display: flex; align-items: center; justify-content: center; z-index: 100; animation: fadeIn .2s ease; }
@keyframes fadeIn { from { opacity: 0; } to { opacity: 1; } }
@keyframes slideUp { from { opacity: 0; transform: translateY(20px) scale(.97); } to { opacity: 1; transform: translateY(0) scale(1); } }
.modal { background: #fff; border-radius: 18px; width: 560px; max-width: 92vw; box-shadow: var(--shadow-xl); animation: slideUp .25s cubic-bezier(.4,0,.2,1); overflow: hidden; border: 1px solid rgba(226,232,240,.5); }
.modal-header { padding: 24px 28px 0; display: flex; justify-content: space-between; align-items: center; }
.modal-header h2 { font-size: 18px; font-weight: 700; color: var(--gray-900); letter-spacing: -0.3px; }
.modal-close { width: 34px; height: 34px; display: flex; align-items: center; justify-content: center; border: none; background: transparent; border-radius: 8px; cursor: pointer; color: var(--gray-400); font-size: 20px; transition: all .15s; }
.modal-close:hover { background: var(--gray-100); color: var(--gray-600); }
.modal-body { padding: 24px 28px; }
.form-group { margin-bottom: 20px; }
.form-group label { display: block; margin-bottom: 7px; font-size: 13px; font-weight: 600; color: var(--gray-700); letter-spacing: -0.1px; }
.form-group input, .form-group textarea { width: 100%; padding: 10px 14px; border: 1px solid var(--gray-200); border-radius: var(--radius); font-size: 14px; font-family: inherit; transition: all .2s; background: var(--gray-50); }
.form-group input:focus, .form-group textarea:focus { outline: none; border-color: var(--primary); box-shadow: 0 0 0 3px rgba(99,102,241,.1); background: #fff; }
.form-group textarea { resize: vertical; min-height: 88px; }
.form-row { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
.modal-footer { padding: 18px 28px; background: var(--gray-50); border-top: 1px solid var(--gray-200); display: flex; justify-content: flex-end; gap: 10px; }
.hidden { display: none !important; }

/* Toast */
.toast-container { position: fixed; top: 20px; right: 20px; z-index: 1000; display: flex; flex-direction: column; gap: 10px; pointer-events: none; }
.toast { padding: 14px 20px; border-radius: var(--radius); background: #fff; box-shadow: var(--shadow-lg); display: flex; align-items: center; gap: 10px; font-size: 14px; font-weight: 500; transform: translateX(120%); opacity: 0; transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1); pointer-events: auto; max-width: 360px; border-left: 4px solid transparent; }
.toast.show { transform: translateX(0); opacity: 1; }
.toast.success { border-left-color: var(--success); color: #065f46; }
.toast.error { border-left-color: var(--danger); color: #991b1b; }
.toast.info { border-left-color: var(--primary); color: #3730a3; }
.toast-icon { flex-shrink: 0; width: 20px; height: 20px; }
.toast-message { flex: 1; }

/* Tag */
.tag { display: inline-flex; align-items: center; gap: 4px; padding: 3px 11px; border-radius: 6px; font-size: 12px; font-weight: 600; letter-spacing: -0.1px; }
.tag-crm { background: #fef3c7; color: #92400e; }
.tag-lms { background: #dbeafe; color: #1e40af; }

/* Checkbox */
.checkbox-list { max-height: 300px; overflow-y: auto; }
.checkbox-item { display: flex; align-items: center; gap: 10px; padding: 10px 12px; border-radius: 8px; cursor: pointer; transition: background .12s; }
.checkbox-item:hover { background: var(--gray-50); }
.checkbox-item input[type="checkbox"] { width: 16px; height: 16px; accent-color: var(--primary); }
.checkbox-item .task-info { flex: 1; min-width: 0; }
.checkbox-item .task-title { font-size: 14px; color: var(--gray-800); }
.checkbox-item .task-meta { font-size: 12px; color: var(--gray-400); }

/* Button loading */
.btn.loading { position: relative; pointer-events: none; opacity: 0.7; }
.btn.loading::after { content: ''; position: absolute; width: 16px; height: 16px; top: 50%; left: 50%; margin: -8px 0 0 -8px; border: 2px solid rgba(255,255,255,0.3); border-top-color: #fff; border-radius: 50%; animation: spin 0.6s linear infinite; }
.btn-ghost.loading::after { border-color: rgba(0,0,0,0.1); border-top-color: var(--primary); }
@keyframes spin { to { transform: rotate(360deg); } }
</style>
</head>
<body>

<div class="toast-container" id="toastContainer"></div>

<div class="header">
  <div class="header-left">
    <div class="logo">W</div>
    <h1>周报管理</h1>
  </div>
  <div style="display:flex;align-items:center;gap:10px">
    <a href="/" class="btn btn-ghost btn-sm">
      <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 9l9-7 9 7v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/><polyline points="9 22 9 12 15 12 15 22"/></svg>
      任务管理
    </a>
    <span style="font-size:13px;color:var(--gray-500);margin-left:6px">{{ username }}</span>
    <a href="/logout" style="font-size:13px;color:var(--gray-500);text-decoration:none" title="退出登录">退出</a>
  </div>
</div>

<div class="week-selector">
  <div class="week-nav">
    <button onclick="changeWeek(-1)" title="上一周">&lsaquo;</button>
    <span class="week-label" id="weekLabel"></span>
    <button onclick="changeWeek(1)" title="下一周">&rsaquo;</button>
  </div>
  <span class="week-today-btn" onclick="goToday()">回到本周</span>
</div>

<div class="action-bar">
  <button class="btn btn-primary" onclick="openAdd()">
    <svg width="14" height="14" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round"><line x1="7" y1="1" x2="7" y2="13"/><line x1="1" y1="7" x2="13" y2="7"/></svg>
    新增记录
  </button>
  <button class="btn btn-ghost" onclick="openImportTasks()">
    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></svg>
    从任务导入
  </button>
  <button class="btn btn-ghost" onclick="exportExcel()">
    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></svg>
    导出 Excel
  </button>
</div>

<div id="weekContent"></div>

<!-- Add/Edit Modal -->
<div id="itemModal" class="modal-mask hidden" onclick="if(event.target===this)closeItemModal()">
  <div class="modal">
    <div class="modal-header">
      <h2 id="itemModalTitle">新增记录</h2>
      <button class="modal-close" onclick="closeItemModal()">&times;</button>
    </div>
    <div class="modal-body">
      <input type="hidden" id="editItemId">
      <div class="form-row">
        <div class="form-group">
          <label>姓名</label>
          <input type="text" id="fName" value="南朝阳">
        </div>
        <div class="form-group">
          <label>日期 *</label>
          <input type="date" id="fDate">
        </div>
      </div>
      <div class="form-group">
        <label>任务内容 *</label>
        <textarea id="fTaskContent" placeholder="请输入任务内容，如：&#10;1. 周会&#10;2. LMS导出功能开发"></textarea>
      </div>
      <div class="form-row">
        <div class="form-group">
          <label>起始时间</label>
          <input type="time" id="fStartTime">
        </div>
        <div class="form-group">
          <label>截至时间</label>
          <input type="time" id="fEndTime">
        </div>
      </div>
      <div class="form-group">
        <label>协同人</label>
        <input type="text" id="fCollaborator" placeholder="可选">
      </div>
    </div>
    <div class="modal-footer">
      <button class="btn btn-ghost" onclick="closeItemModal()">取消</button>
      <button class="btn btn-primary" onclick="saveItem()">保存</button>
    </div>
  </div>
</div>

<!-- Import Tasks Modal -->
<div id="importModal" class="modal-mask hidden" onclick="if(event.target===this)closeImportModal()">
  <div class="modal" style="width:640px">
    <div class="modal-header">
      <h2>从任务列表导入</h2>
      <button class="modal-close" onclick="closeImportModal()">&times;</button>
    </div>
    <div class="modal-body">
      <div class="form-group">
        <label>导入到日期 *</label>
        <input type="date" id="importDate">
      </div>
      <div class="form-group">
        <label>选择任务</label>
        <div class="checkbox-list" id="taskChecklist">
          <div class="empty" style="padding:20px">
            <div class="empty-title">加载中...</div>
          </div>
        </div>
      </div>
    </div>
    <div class="modal-footer">
      <button class="btn btn-ghost" onclick="closeImportModal()">取消</button>
      <button class="btn btn-primary" onclick="importSelectedTasks()">导入选中任务</button>
    </div>
  </div>
</div>

<script>
const WEEKDAY_NAMES = ["周一","周二","周三","周四","周五","周六","周日"];
let currentWeekStart = null;

// Toast
function showToast(message, type = 'info') {
  const container = document.getElementById('toastContainer');
  const toast = document.createElement('div');
  toast.className = `toast ${type}`;
  const icons = {
    success: '<svg class="toast-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><polyline points="22 4 12 14.01 9 11.01"/></svg>',
    error: '<svg class="toast-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="12" cy="12" r="10"/><line x1="15" y1="9" x2="9" y2="15"/><line x1="9" y1="9" x2="15" y2="15"/></svg>',
    info: '<svg class="toast-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="12" cy="12" r="10"/><line x1="12" y1="16" x2="12" y2="12"/><line x1="12" y1="8" x2="12.01" y2="8"/></svg>'
  };
  toast.innerHTML = `${icons[type]||icons.info}<span class="toast-message">${message}</span>`;
  container.appendChild(toast);
  requestAnimationFrame(() => toast.classList.add('show'));
  setTimeout(() => { toast.classList.remove('show'); setTimeout(() => toast.remove(), 300); }, 3000);
}

// Fetch wrapper
const _fetch = window.fetch;
window.fetch = function(...args) {
  return _fetch.apply(this, args).then(res => {
    if (res.status === 401) { window.location.href = "/login"; throw new Error("unauthorized"); }
    return res;
  });
};

// Week navigation
function getMonday(d) {
  d = new Date(d);
  const day = d.getDay();
  const diff = d.getDate() - day + (day === 0 ? -6 : 1);
  d.setDate(diff);
  return d;
}

function formatDate(d) {
  return d.getFullYear() + '-' + String(d.getMonth()+1).padStart(2,'0') + '-' + String(d.getDate()).padStart(2,'0');
}

function formatDisplayDate(d) {
  return d.getFullYear() + '/' + String(d.getMonth()+1).padStart(2,'0') + '/' + String(d.getDate()).padStart(2,'0');
}

function updateWeekLabel() {
  const end = new Date(currentWeekStart);
  end.setDate(end.getDate() + 6);
  document.getElementById('weekLabel').textContent =
    formatDisplayDate(currentWeekStart) + ' — ' + formatDisplayDate(end);
}

function changeWeek(delta) {
  currentWeekStart.setDate(currentWeekStart.getDate() + delta * 7);
  updateWeekLabel();
  loadWeekItems();
}

function goToday() {
  currentWeekStart = getMonday(new Date());
  updateWeekLabel();
  loadWeekItems();
}

// Load items
async function loadWeekItems() {
  const weekStart = formatDate(currentWeekStart);
  try {
    const res = await fetch('/api/weekly-report/items?week_start=' + weekStart);
    const data = await res.json();
    renderWeek(data.items, currentWeekStart);
  } catch(e) {
    showToast('加载失败', 'error');
  }
}

function renderWeek(items, weekStart) {
  const container = document.getElementById('weekContent');
  // Group by date
  const groups = {};
  for (let i = 0; i < 7; i++) {
    const d = new Date(weekStart);
    d.setDate(d.getDate() + i);
    groups[formatDate(d)] = [];
  }
  items.forEach(item => {
    if (groups[item.report_date]) groups[item.report_date].push(item);
  });

  let html = '';
  let hasAny = false;
  for (let i = 0; i < 7; i++) {
    const d = new Date(weekStart);
    d.setDate(d.getDate() + i);
    const dateStr = formatDate(d);
    const dayItems = groups[dateStr] || [];
    const weekday = WEEKDAY_NAMES[i];

    html += '<div class="day-group">';
    html += '<div class="day-header">';
    html += '<div><span class="day-date">' + formatDisplayDate(d) + '</span><span class="day-weekday">' + weekday + '</span></div>';
    html += '<button class="btn btn-ghost btn-sm" onclick="openAddForDate(\'' + dateStr + '\')">+ 添加</button>';
    html += '</div>';

    if (dayItems.length === 0) {
      html += '<div style="padding:20px;text-align:center;color:var(--gray-400);font-size:13px">暂无记录</div>';
    } else {
      hasAny = true;
      html += '<div class="day-items">';
      dayItems.forEach(item => {
        html += '<div class="day-item">';
        html += '<div class="item-content">';
        html += '<div class="item-task">' + esc(item.task_content) + '</div>';
        html += '<div class="item-meta">';
        if (item.start_time || item.end_time) {
          html += '<span>' + esc(item.start_time || '--:--') + ' - ' + esc(item.end_time || '--:--') + '</span>';
        }
        if (item.collaborator) {
          html += '<span>协同: ' + esc(item.collaborator) + '</span>';
        }
        html += '</div></div>';
        html += '<div class="item-actions">';
        html += '<button class="btn btn-ghost btn-icon" title="编辑" onclick="openEdit(' + item.id + ')"><svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M17 3a2.85 2.83 0 1 1 4 4L7.5 20.5 2 22l1.5-5.5Z"/><path d="m15 5 4 4"/></svg></button>';
        html += '<button class="btn btn-danger-ghost btn-icon" title="删除" onclick="delItem(' + item.id + ')"><svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="3,6 5,6 21,6"/><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/><line x1="10" y1="11" x2="10" y2="17"/><line x1="14" y1="11" x2="14" y2="17"/></svg></button>';
        html += '</div></div>';
      });
      html += '</div>';
    }
    html += '</div>';
  }
  container.innerHTML = html;
}

// Add/Edit modal
function openAdd() {
  document.getElementById('itemModalTitle').textContent = '新增记录';
  document.getElementById('editItemId').value = '';
  document.getElementById('fName').value = '南朝阳';
  document.getElementById('fDate').value = formatDate(new Date());
  document.getElementById('fTaskContent').value = '';
  document.getElementById('fStartTime').value = '';
  document.getElementById('fEndTime').value = '';
  document.getElementById('fCollaborator').value = '';
  document.getElementById('itemModal').classList.remove('hidden');
}

function openAddForDate(dateStr) {
  openAdd();
  document.getElementById('fDate').value = dateStr;
}

async function openEdit(id) {
  try {
    const res = await fetch('/api/weekly-report/items?week_start=' + formatDate(currentWeekStart));
    const data = await res.json();
    const item = data.items.find(i => i.id === id);
    if (!item) { showToast('记录未找到', 'error'); return; }
    document.getElementById('itemModalTitle').textContent = '编辑记录';
    document.getElementById('editItemId').value = item.id;
    document.getElementById('fName').value = item.name;
    document.getElementById('fDate').value = item.report_date;
    document.getElementById('fTaskContent').value = item.task_content;
    document.getElementById('fStartTime').value = item.start_time;
    document.getElementById('fEndTime').value = item.end_time;
    document.getElementById('fCollaborator').value = item.collaborator;
    document.getElementById('itemModal').classList.remove('hidden');
  } catch(e) {
    showToast('加载失败', 'error');
  }
}

function closeItemModal() {
  document.getElementById('itemModal').classList.add('hidden');
}

async function saveItem() {
  const id = document.getElementById('editItemId').value;
  const data = {
    name: document.getElementById('fName').value.trim() || '南朝阳',
    report_date: document.getElementById('fDate').value,
    task_content: document.getElementById('fTaskContent').value.trim(),
    start_time: document.getElementById('fStartTime').value,
    end_time: document.getElementById('fEndTime').value,
    collaborator: document.getElementById('fCollaborator').value.trim()
  };
  if (!data.report_date) { showToast('请选择日期', 'error'); return; }
  if (!data.task_content) { showToast('请输入任务内容', 'error'); return; }

  const btn = document.querySelector('#itemModal .modal-footer .btn-primary');
  btn.classList.add('loading');

  try {
    const url = id ? '/api/weekly-report/items/' + id : '/api/weekly-report/items';
    const method = id ? 'PUT' : 'POST';
    const res = await fetch(url, { method, headers: {'Content-Type':'application/json'}, body: JSON.stringify(data) });
    const result = await res.json();
    if (result.error) { showToast(result.error, 'error'); return; }
    showToast(id ? '记录已更新' : '记录已添加', 'success');
    closeItemModal();
    loadWeekItems();
  } catch(e) {
    showToast('保存失败', 'error');
  } finally {
    btn.classList.remove('loading');
  }
}

async function delItem(id) {
  if (!confirm('确定删除此条记录？')) return;
  try {
    await fetch('/api/weekly-report/items/' + id, { method: 'DELETE' });
    showToast('记录已删除', 'success');
    loadWeekItems();
  } catch(e) {
    showToast('删除失败', 'error');
  }
}

// Import tasks
async function openImportTasks() {
  document.getElementById('importDate').value = formatDate(new Date());
  document.getElementById('importModal').classList.remove('hidden');
  await loadTasksForImport();
}

function closeImportModal() {
  document.getElementById('importModal').classList.add('hidden');
}

async function loadTasksForImport() {
  try {
    const res = await fetch('/api/tasks?per_page=200');
    const data = await res.json();
    const list = document.getElementById('taskChecklist');
    if (!data.tasks.length) {
      list.innerHTML = '<div class="empty" style="padding:20px"><div class="empty-title">暂无任务</div></div>';
      return;
    }
    list.innerHTML = data.tasks.map(t =>
      '<label class="checkbox-item"><input type="checkbox" value="' + t.id + '">' +
      '<div class="task-info"><div class="task-title">' + esc(t.title) + '</div>' +
      '<div class="task-meta">' + esc(t.task_no || '-') + ' | ' + esc(t.project || '-') + '</div></div></label>'
    ).join('');
  } catch(e) {
    showToast('加载任务失败', 'error');
  }
}

async function importSelectedTasks() {
  const date = document.getElementById('importDate').value;
  if (!date) { showToast('请选择日期', 'error'); return; }
  const checkboxes = document.querySelectorAll('#taskChecklist input[type=checkbox]:checked');
  const taskIds = Array.from(checkboxes).map(cb => parseInt(cb.value));
  if (!taskIds.length) { showToast('请至少选择一个任务', 'error'); return; }

  try {
    const res = await fetch('/api/weekly-report/import-tasks', {
      method: 'POST',
      headers: {'Content-Type':'application/json'},
      body: JSON.stringify({ report_date: date, task_ids: taskIds })
    });
    const data = await res.json();
    if (data.error) { showToast(data.error, 'error'); return; }
    showToast('成功导入 ' + data.imported + ' 条记录', 'success');
    closeImportModal();
    loadWeekItems();
  } catch(e) {
    showToast('导入失败', 'error');
  }
}

// Export
function exportExcel() {
  const weekStart = formatDate(currentWeekStart);
  const a = document.createElement('a');
  a.href = '/api/weekly-report/export?week_start=' + weekStart;
  a.download = '';
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  showToast('正在导出 Excel...', 'info');
}

function esc(s) {
  if (!s) return '';
  return s.replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;").replace(/'/g,"&#39;").replace(/\n/g,'<br>');
}

// Init
currentWeekStart = getMonday(new Date());
updateWeekLabel();
loadWeekItems();
</script>
</body>
</html>
```

- [ ] **Step 4: 验证页面访问**

启动 Flask 应用，浏览器访问 `http://localhost:5000/weekly-report`，确认：
- 页面正常加载
- 导航栏显示「任务管理」和「周报管理」
- 周选择器显示当前周
- 点击左右箭头可切换周

- [ ] **Step 5: Commit**

```bash
git add app.py templates/weekly_report.html templates/index.html
git commit -m "feat(weekly-report): add weekly report page with navigation"
```

---

### Task 6: 端到端验证

**Files:** 无新增文件，验证所有功能

- [ ] **Step 1: 创建测试数据**

通过页面「新增记录」按钮创建 3-5 条不同日期的周报记录。

- [ ] **Step 2: 测试编辑和删除**

编辑一条记录的 task_content，确认更新成功。删除一条记录，确认删除成功。

- [ ] **Step 3: 测试从任务导入**

点击「从任务导入」，选择日期和任务，确认导入成功。检查列表中出现导入的记录。

- [ ] **Step 4: 测试导出 Excel**

点击「导出 Excel」，下载文件后用 Excel 打开，确认：
- 列头：姓名、日期、任务、起始时间、截至时间、协同人
- 字体：等线 11号，表头加粗
- 边框：四边细线
- 列宽与参考文件一致
- 任务列左对齐+自动换行
- 其他列居中对齐
- 日期格式：YYYY/MM/DD

- [ ] **Step 5: 与参考文件对比**

将导出的 Excel 与 `E:\1燕文物流\周报\日常任务周报-南朝阳-0626.xlsx` 放在一起对比，确认格式一致。

- [ ] **Step 6: 最终 Commit**

```bash
git add -A
git commit -m "feat(weekly-report): complete weekly report feature with Excel export"
```
