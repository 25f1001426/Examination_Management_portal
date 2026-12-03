from flask import Flask, render_template, request
from config import Config
from .extensions import db, migrate, login_manager, csrf


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)
    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    csrf.init_app(app)
    from . import models  
    from .auth_routes.auth.routes import auth_bp
    from .auth_routes.admin.routes import admin_bp
    from .auth_routes.examiner.routes import examiner_bp
    from .auth_routes.student.routes import student_bp
    for bp in (auth_bp, admin_bp, examiner_bp, student_bp):
        app.register_blueprint(bp)

    @app.errorhandler(403)
    def forbidden(e):
        return render_template('errors/403.html'), 403

    @app.errorhandler(404)
    def not_found(e):
        return render_template('errors/404.html'), 404
    
    from .services.exam_status import auto_close_expired
    from flask_login import current_user

    @app.before_request
    def refresh_exam_statuses():
        if request.endpoint and request.endpoint != 'static' and current_user.is_authenticated:
            auto_close_expired()

    return app