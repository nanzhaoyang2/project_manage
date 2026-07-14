"""数据库访问、初始化与公共工具。"""
import sqlite3
from datetime import datetime, timezone

from config import DB, LOCAL_TZ, FIELD_LABELS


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

    注意：日志写入失败绝不影响主业务（不对外抛异常），且必须显式 commit，
    否则 with 块退出 close() 会回滚未提交事务，导致操作日志丢失。
    """
    try:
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
            conn.commit()
    except Exception as e:
        # 日志写入失败不应影响主业务（如已提交的数据操作）
        import sys
        print(f"[log_op ERROR] action={action} target_id={target_id}: {e}", file=sys.stderr)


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
