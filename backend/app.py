"""应用入口：创建 Flask 实例、注册蓝图、初始化数据库、托管前端。"""
import os

from flask import Flask, send_from_directory
from flask_cors import CORS

from config import APP_SECRET, CORS_ORIGINS, DIST_DIR, PORT
from db import init_db
from routes import register_routes


def create_app():
    app = Flask(__name__)
    app.secret_key = APP_SECRET
    # 前后端分离：允许前端开发服务器携带凭证跨域调用 API（开发经 Vite 代理同源时无需，生产兜底）
    CORS(app, supports_credentials=True, origins=CORS_ORIGINS)

    register_routes(app)

    # 可选：构建后的前端静态文件（frontend/dist），生产模式下由本服务托管
    @app.route("/login")
    def login_page():
        # 兼容旧书签/直链：未登录跳转到前端登录页（SPA 路由 /login）
        return _serve_spa() or ("", 401)

    if os.path.isdir(DIST_DIR):
        @app.route("/", defaults={"path": ""})
        @app.route("/<path:path>")
        def serve_spa(path):
            # API 由上方具体路由处理，这里只兜底前端路由
            full = os.path.join(DIST_DIR, path)
            if path and os.path.isfile(full):
                return send_from_directory(DIST_DIR, path)
            return send_from_directory(DIST_DIR, "index.html")

    return app


def _serve_spa():
    if not os.path.isdir(DIST_DIR):
        return None
    return send_from_directory(DIST_DIR, "index.html")


app = create_app()

# 模块导入时确保表存在（WSGI 部署兼容）
with app.app_context():
    init_db()


if __name__ == "__main__":
    debug = os.environ.get("FLASK_DEBUG", "0") == "1"
    # 使用非常用端口，避免与常见项目（8081/6678/8080/5000/5173 等）冲突
    app.run(debug=debug, host="0.0.0.0", port=PORT)
