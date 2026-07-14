import os
import io
import re
import json
import sqlite3
import urllib.request
from datetime import datetime, timezone, timedelta
from functools import wraps
from flask import Flask, request, jsonify, render_template, session, redirect, url_for, Response
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, Border, Side

app = Flask(__name__)
app.secret_key = os.environ.get("APP_SECRET", "dev-secret-change-me")
DB = "tasks.db"

# 单用户极简认证：用户名/密码从环境变量读取，默认 admin/admin
AUTH_USER = os.environ.get("APP_USER", "admin")
AUTH_PASS = os.environ.get("APP_PASS", "admin")

STATUS_MAP = {1: "开发中", 2: "测试中", 3: "发布中", 4: "已发布"}
PROJECTS = ["CRM", "LMS", "PSM"]

# 字段中文标签，用于操作日志展示
FIELD_LABELS = {
    "task_no": "任务号",
    "project": "项目",
    "title": "标题",
    "description": "描述",
    "remark": "备注",
    "status": "状态",
}

# 北京时区（UTC+8），用于把 SQLite 的 UTC 时间戳转成本地显示
LOCAL_TZ = timezone(timedelta(hours=8))

PER_PAGE_MAX = 200


def get_db():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                task_no TEXT NOT NULL DEFAULT '',
                project TEXT NOT NULL DEFAULT '',
                title TEXT NOT NULL,
                description TEXT DEFAULT '',
                remark TEXT DEFAULT '',
                status INTEGER DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.execute("CREATE INDEX IF NOT EXISTS idx_tasks_task_no ON tasks(task_no)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_tasks_project ON tasks(project)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_tasks_status ON tasks(status)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_tasks_created_at ON tasks(created_at)")
        conn.execute("""
            CREATE TABLE IF NOT EXISTS op_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                action TEXT NOT NULL,
                target_id INTEGER,
                target_no TEXT DEFAULT '',
                detail TEXT DEFAULT '',
                operator TEXT DEFAULT '',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        # 兼容旧表：若 target_no 列不存在则添加
        cols = [r[1] for r in conn.execute("PRAGMA table_info(op_logs)").fetchall()]
        if "target_no" not in cols:
            conn.execute("ALTER TABLE op_logs ADD COLUMN target_no TEXT DEFAULT ''")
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


def log_op(action, target_id=None, target_no="", detail="", operator="", changes=None):
    """
    记录操作日志。
    target_no: 任务编号（task_no），用于展示。
    changes: list[dict] 每项 {field, old, new}，记录字段级变更明细。
    若提供 changes，会序列化进 detail。
    """
    if changes:
        parts = [detail] if detail else []
        for c in changes:
            field = FIELD_LABELS.get(c["field"], c["field"])
            old = c.get("old", "")
            new = c.get("new", "")
            parts.append(f"{field}: 「{old}」→「{new}」")
        detail = " | ".join(parts)
    with get_db() as conn:
        conn.execute(
            "INSERT INTO op_logs (action, target_id, target_no, detail, operator) VALUES (?, ?, ?, ?, ?)",
            (action, target_id, target_no, detail, operator),
        )


def to_local(ts):
    """把 SQLite CURRENT_TIMESTAMP（UTC）转成本地时间字符串"""
    if not ts:
        return ""
    try:
        dt = datetime.strptime(ts, "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc)
        return dt.astimezone(LOCAL_TZ).strftime("%Y-%m-%d %H:%M:%S")
    except Exception:
        return ts


def row_to_dict(r):
    d = dict(r)
    if "created_at" in d:
        d["created_at"] = to_local(d["created_at"])
    if "updated_at" in d:
        d["updated_at"] = to_local(d["updated_at"])
    return d


# --- 认证 ---
def login_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        # HTML 页面放行（前端自行处理登录态），API 需登录
        if not session.get("user"):
            if request.path.startswith("/api/"):
                return jsonify({"error": "unauthorized"}), 401
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return wrapper


# --- Redmine 导入 ---
REDMINE_BASE = "https://redmine.yanwentech.com"
REDMINE_CONFIG_FILE = "redmine_config.json"


def get_redmine_cookie():
    """从配置文件读取 cookie，回退到环境变量"""
    try:
        with open(REDMINE_CONFIG_FILE, "r", encoding="utf-8") as f:
            cfg = json.load(f)
            return cfg.get("cookie", "")
    except (FileNotFoundError, json.JSONDecodeError):
        pass
    return os.environ.get("REDMINE_COOKIE", "")


# --- AI 配置 ---
AI_CONFIG_FILE = "ai_config.json"
DEFAULT_AI_CONFIG = {
    "base_url": "https://freeapi.514179.xyz/v1",
    "api_key": "sk-cfw-v2-JghrYsjjRsj39wMd.4rDyN2IpYDL0RMCeWaP4sNk3413_xHgjXokrqchqchtTxtE4iiRVNDkXoF7-Rs8slYkFj2k2ZA4IZgte3I1_QjGhRA-QMKsZbk91upMKOA2M-GCYmENu6m9mlkxG4oUDNQnhTpiQWKNUDMGV0crBNlY8MwTWMnMPuSz8TOcR_aBW7itmSoFBlDWuGgVaUjark26EUNmPivH7vHJH_DnwOZNvW6_fCgKjrI3x8LSIW6sZu4GdqayO4Eew7IuJxKhwTyOuXJ2HrQ",
    "model": "Glm-5.2"
}


def get_ai_config():
    """读取 AI 配置"""
    try:
        with open(AI_CONFIG_FILE, "r", encoding="utf-8") as f:
            cfg = json.load(f)
            return cfg
    except (FileNotFoundError, json.JSONDecodeError):
        pass
    return DEFAULT_AI_CONFIG

# Redmine 状态 → 本系统状态映射
REDMINE_STATUS_MAP = {
    "开发中": 1, "开发": 1,
    "测试中": 2, "测试": 2, "IT产品处理中": 2,
    "发布中": 3, "发布": 3, "已解决": 3,
    "已发布": 4, "已关闭": 4, "关闭": 4, "反馈": 4,
}


def _strip_tags(html_str):
    """去除 HTML 标签，保留文本和基本格式"""
    # 处理列表项
    text = re.sub(r"<li[^>]*>", "\n- ", html_str, flags=re.I)
    text = re.sub(r"</li>", "", text, flags=re.I)
    # 处理 div 和段落
    text = re.sub(r"<div[^>]*>", "\n", text, flags=re.I)
    text = re.sub(r"</div>", "", text, flags=re.I)
    text = re.sub(r"<p[^>]*>", "\n", text, flags=re.I)
    text = re.sub(r"</p>", "", text, flags=re.I)
    # 处理换行
    text = re.sub(r"<br\s*/?>", "\n", text, flags=re.I)
    # 移除其他标签
    text = re.sub(r"<[^>]+>", "", text)
    # 处理 HTML 实体
    text = re.sub(r"&nbsp;", " ", text)
    text = re.sub(r"&amp;", "&", text)
    text = re.sub(r"&lt;", "<", text)
    text = re.sub(r"&gt;", ">", text)
    text = re.sub(r"&quot;", '"', text)
    text = re.sub(r"&#39;", "'", text)
    # 清理多余空行，保留单个空行
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def format_text(text):
    """基于语义的智能格式化"""
    if not text:
        return text

    text = text.replace("\r\n", "\n").replace("\r", "\n")

    # 语义关键词映射
    SECTION_KEYWORDS = {
        "问题": "问题描述", "bug": "问题描述", "缺陷": "问题描述",
        "原因": "原因分析", "根因": "原因分析",
        "方案": "解决方案", "解决": "解决方案", "修复": "解决方案", "处理": "解决方案",
        "需求": "需求说明", "要求": "需求说明",
        "步骤": "操作步骤", "流程": "操作步骤",
        "注意": "注意事项", "备注": "备注说明", "说明": "详细说明",
        "目标": "项目目标", "背景": "项目背景",
        "功能": "功能描述", "接口": "接口说明", "参数": "参数说明",
        "返回": "返回值", "结果": "返回结果",
    }

    # 顺序词列表
    SEQUENCE_WORDS = ["首先", "然后", "接着", "其次", "再次", "最后", "最终",
                      "第一", "第二", "第三", "第四", "第五",
                      "一是", "二是", "三是", "四是", "五是"]

    # 并列/连接词
    CONNECTIVES = ["并且", "同时", "此外", "另外", "以及", "还有", "并且还"]

    lines = text.split("\n")
    paragraphs = []
    current_para = []

    # 第一步：将文本分成段落
    for line in lines:
        stripped = line.strip()
        if not stripped:
            if current_para:
                paragraphs.append(current_para)
                current_para = []
            continue
        current_para.append(stripped)
    if current_para:
        paragraphs.append(current_para)

    result = []

    for para in paragraphs:
        # 单行段落
        if len(para) == 1:
            line = para[0]

            # 已经是列表格式
            if re.match(r"^[\-\*•]\s", line) or re.match(r"^\d+[\.\、\)]\s", line):
                result.append(line)
                continue

            # 识别章节标题（冒号结尾的短句）
            if (line.endswith("：") or line.endswith(":")) and len(line) < 20:
                result.append(f"\n**{line}**")
                continue

            # 识别关键词开头的行
            for key, label in SECTION_KEYWORDS.items():
                if line.lower().startswith(key) and (line[len(key):len(key)+1] in ["：", ":"]):
                    content = line[len(key)+1:].strip()
                    result.append(f"\n**{label}：**")
                    if content:
                        result.append(content)
                    break
            else:
                # 检查是否包含多个句子（用句号分隔）
                sentences = re.split(r"[。！？!?]", line)
                sentences = [s.strip() for s in sentences if s.strip()]

                if len(sentences) >= 3:
                    # 多个句子，可能是并列内容
                    result.append("")
                    for s in sentences:
                        result.append(f"- {s}")
                else:
                    result.append(line)

        # 多行段落
        else:
            # 检查是否是列表型段落（每行都是独立的要点）
            is_list = all(len(l) < 80 for l in para)

            if is_list and len(para) >= 2:
                # 检查是否有顺序词
                has_sequence = any(any(sw in l for sw in SEQUENCE_WORDS) for l in para)

                if has_sequence:
                    result.append("")
                    for l in para:
                        # 提取顺序词后的内容
                        for sw in SEQUENCE_WORDS:
                            if l.startswith(sw):
                                content = l[len(sw):].lstrip("：:，, ").strip()
                                result.append(f"- **{sw}**：{content}")
                                break
                        else:
                            result.append(f"- {l}")
                else:
                    # 并列列表
                    result.append("")
                    for l in para:
                        # 检查是否包含连接词，需要拆分
                        for conn in CONNECTIVES:
                            if conn in l:
                                parts = l.split(conn)
                                for p in parts:
                                    p = p.strip()
                                    if p:
                                        result.append(f"- {p}")
                                break
                        else:
                            result.append(f"- {l}")
            else:
                # 普通段落，合并成一段
                result.append("")
                result.append(" ".join(para))

    # 后处理
    formatted = "\n".join(result)
    formatted = re.sub(r"\n{3,}", "\n\n", formatted)
    formatted = formatted.strip()

    return formatted


def ai_format_text(text):
    """使用 AI 进行智能格式化"""
    if not text:
        return text

    cfg = get_ai_config()
    base_url = cfg.get("base_url", DEFAULT_AI_CONFIG["base_url"]).rstrip("/")
    api_key = cfg.get("api_key", DEFAULT_AI_CONFIG["api_key"])
    model = cfg.get("model", DEFAULT_AI_CONFIG["model"])

    prompt = """请直接返回格式化后的文本，不要解释，不要给多种方案。

格式化规则：
1. 使用列表格式（- 开头）展示要点
2. 重要标题或分类使用 **加粗**
3. 保留原始信息，不添加、不删减内容
4. 只返回格式化后的最终结果

原文：
{text}""".format(text=text)

    try:
        url = f"{base_url}/chat/completions"
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "application/json",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            "Origin": base_url.rstrip("/"),
            "Referer": base_url.rstrip("/") + "/"
        }
        data = {
            "model": model,
            "messages": [
                {"role": "system", "content": "你是一个专业的文本格式化助手，擅长将杂乱的文本整理成结构清晰、易于阅读的格式。"},
                {"role": "user", "content": prompt}
            ],
            "temperature": 0.3,
            "max_tokens": 4000
        }

        print(f"AI format request: url={url}, model={model}, text_len={len(text)}")
        req = urllib.request.Request(url, headers=headers, data=json.dumps(data).encode("utf-8"))
        req.get_method = lambda: "POST"
        resp = urllib.request.urlopen(req, timeout=600)
        result = json.loads(resp.read().decode("utf-8"))
        print(f"AI format response keys: {result.keys()}")

        if "choices" in result and len(result["choices"]) > 0:
            formatted = result["choices"][0]["message"]["content"].strip()
            # 清理可能的 markdown 代码块标记
            if formatted.startswith("```"):
                formatted = formatted.split("\n", 1)[1] if "\n" in formatted else formatted[3:]
            if formatted.endswith("```"):
                formatted = formatted[:-3]
            formatted = formatted.strip()
            print(f"AI format result length: {len(formatted)}")
            return formatted if formatted else None
        else:
            print(f"AI format: no choices in response: {result}")
            return None
    except Exception as e:
        print(f"AI format error: {type(e).__name__}: {e}")
        return None


@app.route("/api/import/redmine")
@login_required
def import_redmine():
    """从 Redmine 链接抓取任务信息，返回结构化数据供前端填充表单"""
    url = request.args.get("url", "").strip()
    if not url:
        return jsonify({"error": "请提供链接"}), 400

    # 支持 issue 编号或完整 URL
    m = re.search(r"issues/(\d+)", url)
    if m:
        issue_id = m.group(1)
        url = f"{REDMINE_BASE}/issues/{issue_id}"
    elif url.isdigit():
        issue_id = url
        url = f"{REDMINE_BASE}/issues/{issue_id}"
    else:
        return jsonify({"error": "无法识别的链接，请提供 Redmine issue 链接"}), 400

    redmine_cookie = get_redmine_cookie()
    if not redmine_cookie:
        return jsonify({"error": "未配置 Redmine Cookie，请到「设置」里填写"}), 200

    try:
        req = urllib.request.Request(url)
        req.add_header("Cookie", redmine_cookie)
        req.add_header("User-Agent", "Mozilla/5.0")
        resp = urllib.request.urlopen(req, timeout=15)
        html = resp.read().decode("utf-8", errors="replace")
    except Exception as e:
        return jsonify({"error": f"抓取失败: {e}"}), 200

    # 检查是否被重定向到 Redmine 登录页
    if "登录" in html and "password" in html.lower():
        return jsonify({"error": "Cookie 已失效，请到「设置」更新 Redmine Cookie"}), 200

    result = {"issue_id": issue_id, "source_url": url}

    # 提取标题：<h2>需求 #4238</h2> 后面跟 <h3>任务标题</h3>
    m_h2 = re.search(r"<h2[^>]*>(.*?)</h2>", html, re.S)
    if m_h2:
        h2_text = _strip_tags(m_h2.group(1))
        result["tracker"] = h2_text.split("#")[0].strip() if "#" in h2_text else ""
    # 标题从 <title> 标签提取更可靠：需求 #4238: 标题内容 - Yanwen Project - Redmine
    m_title = re.search(r"<title>(.*?)</title>", html, re.S)
    if m_title:
        title_full = _strip_tags(m_title.group(1))
        # 格式：tracker #id: subject - Yanwen Project - Redmine
        if ":" in title_full:
            result["title"] = title_full.split(":", 1)[1].split(" - ")[0].strip()
        else:
            result["title"] = title_full

    # 提取状态
    m_status = re.search(
        r'<div class="status attribute">.*?<div class="value">(.*?)</div>',
        html, re.S
    )
    if m_status:
        status_text = _strip_tags(m_status.group(1))
        result["redmine_status"] = status_text
        result["status"] = REDMINE_STATUS_MAP.get(status_text, 1)

    # 提取描述
    m_desc = re.search(
        r'<div id="issue_description_wiki"[^>]*>(.*?)</div>',
        html, re.S
    )
    if m_desc:
        result["description"] = _strip_tags(m_desc.group(1))

    # 提取指派给（可选）
    m_assignee = re.search(
        r'<div class="assigned-to attribute">.*?<div class="value">(.*?)</div>',
        html, re.S
    )
    if m_assignee:
        result["assignee"] = _strip_tags(m_assignee.group(1))

    return jsonify(result)


@app.route("/api/settings/redmine", methods=["GET"])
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


@app.route("/api/settings/redmine", methods=["POST"])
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


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        u = request.form.get("username", "")
        p = request.form.get("password", "")
        if u == AUTH_USER and p == AUTH_PASS:
            session["user"] = u
            return redirect("/")
        return render_template("login.html", error="用户名或密码错误"), 401
    return render_template("login.html", error=None)


@app.route("/logout")
def logout():
    session.pop("user", None)
    return redirect(url_for("login"))


@app.route("/")
def index():
    if not session.get("user"):
        return redirect(url_for("login"))
    return render_template("index.html", username=session.get("user"))


@app.route("/weekly-report")
def weekly_report():
    if not session.get("user"):
        return redirect(url_for("login"))
    return render_template("weekly_report.html", username=session.get("user"))


@app.route("/api/tasks", methods=["GET"])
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


@app.route("/api/tasks/stats")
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


@app.route("/api/tasks/export")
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


@app.route("/api/tasks", methods=["POST"])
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


@app.route("/api/tasks/<int:task_id>", methods=["GET"])
@login_required
def get_task(task_id):
    with get_db() as conn:
        row = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
    if not row:
        return jsonify({"error": "not found"}), 404
    return jsonify(row_to_dict(row))


@app.route("/api/open/task/<task_no>", methods=["GET"])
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


@app.route("/api/tasks/<int:task_id>", methods=["PUT"])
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


@app.route("/api/tasks/<int:task_id>", methods=["PATCH"])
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


@app.route("/api/tasks/<int:task_id>", methods=["DELETE"])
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


@app.route("/api/logs")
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


@app.route("/api/tasks/<int:task_id>/format", methods=["POST"])
@login_required
def format_task(task_id):
    """智能格式化任务的描述和备注"""
    with get_db() as conn:
        row = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
        if not row:
            return jsonify({"error": "not found"}), 404

        new_desc = format_text(row["description"] or "")
        new_remark = format_text(row["remark"] or "")

        conn.execute(
            "UPDATE tasks SET description=?, remark=?, updated_at=CURRENT_TIMESTAMP WHERE id=?",
            (new_desc, new_remark, task_id),
        )
        conn.commit()
        updated = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()

    log_op("format", task_id, target_no=row["task_no"],
           detail=f"格式化任务: {row['title']}",
           operator=session.get("user", ""))
    return jsonify(row_to_dict(updated))


@app.route("/api/format-text", methods=["POST"])
@login_required
def format_text_preview():
    """预览格式化效果（不保存）"""
    data = request.get_json(silent=True) or {}
    text = data.get("text", "")
    return jsonify({"formatted": format_text(text)})


@app.route("/api/tasks/<int:task_id>/ai-format", methods=["POST"])
@login_required
def ai_format_task(task_id):
    """使用 AI 格式化任务"""
    with get_db() as conn:
        row = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
        if not row:
            return jsonify({"error": "not found"}), 404

        desc = row["description"] or ""
        remark = row["remark"] or ""

        # 如果两个字段都为空，直接返回
        if not desc and not remark:
            return jsonify({"error": "描述和备注都为空，无需格式化"}), 400

        new_desc = ai_format_text(desc) if desc else desc
        new_remark = ai_format_text(remark) if remark else remark

        # 调试日志
        print(f"AI format - task {task_id}:")
        print(f"  desc changed: {new_desc != desc} (old_len={len(desc)}, new_len={len(new_desc) if new_desc else 0})")
        print(f"  remark changed: {new_remark != remark} (old_len={len(remark)}, new_len={len(new_remark) if new_remark else 0})")

        # 检查是否至少有一个字段格式化成功
        if new_desc is None and new_remark is None:
            return jsonify({"error": "AI 格式化失败，请检查 AI 配置和网络连接"}), 500

        # 如果某个字段格式化失败，保留原文本
        if new_desc is None:
            new_desc = desc
        if new_remark is None:
            new_remark = remark

        # 检查是否有实际变化
        if new_desc == desc and new_remark == remark:
            return jsonify({"error": "AI 格式化后内容无变化"}), 400

        conn.execute(
            "UPDATE tasks SET description=?, remark=?, updated_at=CURRENT_TIMESTAMP WHERE id=?",
            (new_desc, new_remark, task_id),
        )
        conn.commit()
        updated = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()

    log_op("ai_format", task_id, target_no=row["task_no"],
           detail=f"AI格式化任务: {row['title']}",
           operator=session.get("user", ""))
    return jsonify(row_to_dict(updated))


@app.route("/api/ai-format-text", methods=["POST"])
@login_required
def ai_format_text_preview():
    """AI 预览格式化效果"""
    data = request.get_json(silent=True) or {}
    text = data.get("text", "")
    formatted = ai_format_text(text)
    if formatted:
        return jsonify({"formatted": formatted})
    return jsonify({"error": "AI 格式化失败"}), 500


@app.route("/api/settings/ai", methods=["GET"])
@login_required
def get_ai_settings():
    """读取 AI 配置"""
    cfg = get_ai_config()
    return jsonify({
        "configured": bool(cfg.get("api_key")),
        "base_url": cfg.get("base_url", ""),
        "model": cfg.get("model", ""),
        "api_key_preview": cfg.get("api_key", "")[:20] + "..." if cfg.get("api_key") else ""
    })


@app.route("/api/settings/ai", methods=["POST"])
@login_required
def save_ai_settings():
    """保存 AI 配置"""
    data = request.get_json(silent=True) or {}
    cfg = {
        "base_url": (data.get("base_url") or DEFAULT_AI_CONFIG["base_url"]).strip(),
        "api_key": (data.get("api_key") or "").strip(),
        "model": (data.get("model") or DEFAULT_AI_CONFIG["model"]).strip()
    }
    if not cfg["api_key"]:
        return jsonify({"error": "API Key 不能为空"}), 400
    with open(AI_CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False)
    log_op("settings", detail="更新 AI 配置", operator=session.get("user", ""))
    return jsonify({"ok": True})


@app.route("/api/settings/ai/test", methods=["POST"])
@login_required
def test_ai_connection():
    """测试 AI 连接"""
    cfg = get_ai_config()
    base_url = cfg.get("base_url", "").rstrip("/")
    api_key = cfg.get("api_key", "")
    model = cfg.get("model", "")

    if not api_key:
        return jsonify({"error": "请先配置 API Key"}), 400

    try:
        url = f"{base_url}/chat/completions"
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "application/json",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            "Origin": base_url,
            "Referer": base_url + "/"
        }
        data = {
            "model": model,
            "messages": [
                {"role": "user", "content": "请回复'连接成功'四个字"}
            ],
            "max_tokens": 20
        }

        req = urllib.request.Request(url, headers=headers, data=json.dumps(data).encode("utf-8"))
        req.get_method = lambda: "POST"
        resp = urllib.request.urlopen(req, timeout=15)
        result = json.loads(resp.read().decode("utf-8"))

        if "choices" in result and len(result["choices"]) > 0:
            reply = result["choices"][0]["message"]["content"].strip()
            return jsonify({"ok": True, "reply": reply, "model": model})
        else:
            return jsonify({"error": "API 返回格式异常", "detail": str(result)[:200]}), 500

    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")[:300]
        return jsonify({"error": f"HTTP {e.code}: {e.reason}", "detail": body}), 500
    except Exception as e:
        return jsonify({"error": f"连接失败: {type(e).__name__}: {str(e)}"}), 500


# --- 周报记录 API ---
WEEKDAY_NAMES = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]


@app.route("/api/weekly-report/items", methods=["GET"])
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
    items = []
    for r in rows:
        d = dict(r)
        d["created_at"] = to_local(d.get("created_at", ""))
        d["updated_at"] = to_local(d.get("updated_at", ""))
        items.append(d)
    return jsonify({"items": items, "week_start": ws.isoformat(), "week_end": we.isoformat()})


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
    from urllib.parse import quote
    fname_encoded = quote(fname)
    return Response(
        output.getvalue(),
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename=weekly_report.xlsx; filename*=UTF-8''{fname_encoded}"}
    )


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


# 模块导入时确保表存在（WSGI 部署兼容）
with app.app_context():
    init_db()


if __name__ == "__main__":
    debug = os.environ.get("FLASK_DEBUG", "0") == "1"
    app.run(debug=debug, port=5000)
