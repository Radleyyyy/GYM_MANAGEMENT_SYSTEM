from flask import Blueprint, render_template
from models import dashboard_model

main_bp = Blueprint("main", __name__)

@main_bp.route("/")
def dashboard():
    return render_template("dashboard.html", d=dashboard_model.dashboard_data())
