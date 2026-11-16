"""
Campus Laboratory Equipment Management System - Flask application.

Start the application from the project folder:
    python app/app.py
then open http://127.0.0.1:5000 in a browser.
"""

import os
import sys
from pathlib import Path

from flask import Flask, render_template

# Allow "python app/app.py" to import the sibling modules.
sys.path.insert(0, str(Path(__file__).resolve().parent))

from database import close_db  # noqa: E402
from routes.borrowing import bp as borrowing_bp  # noqa: E402
from routes.dashboard import bp as dashboard_bp  # noqa: E402
from routes.equipment import bp as equipment_bp  # noqa: E402
from routes.laboratories import bp as laboratories_bp  # noqa: E402
from routes.maintenance import bp as maintenance_bp  # noqa: E402
from routes.reports import bp as reports_bp  # noqa: E402
from routes.students import bp as students_bp  # noqa: E402


def create_app() -> Flask:
    app = Flask(__name__)
    app.config["SECRET_KEY"] = os.getenv("FLASK_SECRET_KEY", "dev-only-secret-key")

    for blueprint in (dashboard_bp, students_bp, laboratories_bp, equipment_bp,
                      borrowing_bp, maintenance_bp, reports_bp):
        app.register_blueprint(blueprint)

    app.teardown_appcontext(close_db)

    @app.errorhandler(404)
    def not_found(_error):
        return render_template("error.html", message="Page not found."), 404

    @app.template_filter("datefmt")
    def datefmt(value):
        return value.strftime("%d-%m-%Y") if value else "-"

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
