"""蓝图注册入口。"""
from .auth import bp as auth_bp
from .tasks import bp as tasks_bp
from .logs import bp as logs_bp
from .weekly import bp as weekly_bp
from .settings import bp as settings_bp
from .redmine import bp as redmine_bp
from .dashboard import bp as dashboard_bp


def register_routes(app):
    app.register_blueprint(auth_bp)
    app.register_blueprint(tasks_bp)
    app.register_blueprint(logs_bp)
    app.register_blueprint(weekly_bp)
    app.register_blueprint(settings_bp)
    app.register_blueprint(redmine_bp)
    app.register_blueprint(dashboard_bp)
