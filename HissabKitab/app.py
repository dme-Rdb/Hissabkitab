"""
app.py — Flask application factory for HissabKitab CRM.

Run locally:
    export GCP_PROJECT_ID=your-project
    export GOOGLE_APPLICATION_CREDENTIALS=/path/to/service-account.json
    export SECRET_KEY=$(python -c "import secrets;print(secrets.token_hex(32))")
    flask --app app run --debug

Production:
    gunicorn -w 4 -b 0.0.0.0:8080 "app:create_app()"
"""
from flask import Flask
from flask_login import current_user

from config import Config, NAV_GROUPS
from extensions import login_manager


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    login_manager.init_app(app)

    from blueprints.auth_routes import bp as auth_bp
    from blueprints.dashboard import bp as dashboard_bp
    from blueprints.enquiry import bp as enquiry_bp
    from blueprints.trip import bp as trip_bp
    from blueprints.customer import bp as customer_bp
    from blueprints.vehicle import bp as vehicle_bp
    from blueprints.payment import bp as payment_bp
    from blueprints.hissab import bp as hissab_bp
    from blueprints.imports import bp as imports_bp
    from blueprints.table_api import bp as table_api_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(enquiry_bp)
    app.register_blueprint(trip_bp)
    app.register_blueprint(customer_bp)
    app.register_blueprint(vehicle_bp)
    app.register_blueprint(payment_bp)
    app.register_blueprint(hissab_bp)
    app.register_blueprint(imports_bp)
    app.register_blueprint(table_api_bp)

    @app.context_processor
    def inject_nav():
        is_admin = False
        if current_user.is_authenticated:
            is_admin = getattr(current_user, "is_admin", False) or getattr(current_user, "role", "") == "admin"
        visible_groups = [g for g in NAV_GROUPS if not g.get("admin_only") or is_admin]
        return {"nav_groups": visible_groups}

    @app.errorhandler(403)
    def forbidden(e):
        return "You don't have permission to view this page.", 403

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=True)
