"""全局配置与常量。"""
import os
from datetime import timezone, timedelta

# 目录定位：本文件位于 backend/，项目根为其上一级
BACKEND_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(BACKEND_DIR)
DIST_DIR = os.path.join(PROJECT_ROOT, "frontend", "dist")

# 数据文件（使用绝对路径，避免工作目录变化导致找不到库）
DB = os.path.join(BACKEND_DIR, "tasks.db")
REDMINE_CONFIG_FILE = os.path.join(BACKEND_DIR, "redmine_config.json")

# 单用户极简认证：用户名/密码从环境变量读取，默认 admin/admin
APP_SECRET = os.environ.get("APP_SECRET", "dev-secret-change-me")
AUTH_USER = os.environ.get("APP_USER", "admin")
AUTH_PASS = os.environ.get("APP_PASS", "admin")

# 服务端口（dev-server.js 会注入 PORT=5290）
PORT = int(os.environ.get("PORT", 5290))

# 前后端分离：允许前端开发服务器（Vite，默认 5273）携带凭证跨域调用 API。
# 本地开发通过 Vite 代理访问时同源，不需要 CORS；这里仅为直接调用/构建后同源部署兜底。
CORS_ORIGINS = [
    "http://localhost:5273", "http://127.0.0.1:5273",
    "http://localhost:5290", "http://127.0.0.1:5290",
]

# 任务状态 / 项目 / 字段中文标签
STATUS_MAP = {1: "开发中", 2: "测试中", 3: "发布中", 4: "已发布"}
PROJECTS = ["CRM", "LMS", "PSM"]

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

# Redmine 导入
REDMINE_BASE = "https://redmine.yanwentech.com"
REDMINE_STATUS_MAP = {
    "开发中": 1, "开发": 1,
    "测试中": 2, "测试": 2, "IT产品处理中": 2,
    "发布中": 3, "发布": 3, "已解决": 3,
    "已发布": 4, "已关闭": 4, "关闭": 4, "反馈": 4,
}
