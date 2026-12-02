"""Lab 45: user management (Administrator only)."""
from flask import Blueprint, render_template, request, redirect, url_for, flash, g
from models import user_model

users_bp = Blueprint("users", __name__, url_prefix="/users")


def _form(*names):
    return {n: request.form.get(n, "").strip() if n not in ("password", "confirm") else request.form.get(n, "") for n in names}


@users_bp.route("/")
def list_users():
    return render_template("user_list.html", users=user_model.list_users())


@users_bp.route("/new", methods=["GET", "POST"])
def new():
    form = {"username": "", "full_name": "", "role": "Receptionist", "password": "", "confirm": ""}
    if request.method == "POST":
        form = _form("username", "full_name", "role", "password", "confirm")
        user_id, error = user_model.create_user(form)
        if error:
            flash(error, "error")
        else:
            flash(f"User {form['username']} created.", "success")
            return redirect(url_for("users.list_users"))
        form["password"] = form["confirm"] = ""
    return render_template("user_form.html", form=form, roles=user_model.ROLES, editing=False, user=None)


@users_bp.route("/<int:user_id>/edit", methods=["GET", "POST"])
def edit(user_id):
    user = user_model.get_user(user_id)
    if user is None:
        flash("User not found.", "error")
        return redirect(url_for("users.list_users"))
    if request.method == "POST":
        form = _form("full_name", "role", "status")
        error = user_model.update_user(user_id, form["full_name"], form["role"], form["status"], g.user["user_id"])
        if error:
            flash(error, "error")
        else:
            flash(f"User {user['username']} updated.", "success")
            return redirect(url_for("users.list_users"))
    else:
        form = {"full_name": user["full_name"], "role": user["role"], "status": user["status"]}
    return render_template("user_form.html", form=form, roles=user_model.ROLES, editing=True, user=user)


@users_bp.route("/<int:user_id>/password", methods=["GET", "POST"])
def reset_password(user_id):
    user = user_model.get_user(user_id)
    if user is None:
        flash("User not found.", "error")
        return redirect(url_for("users.list_users"))
    if request.method == "POST":
        error = user_model.set_password(user_id, request.form.get("password", ""), request.form.get("confirm", ""))
        if error:
            flash(error, "error")
        else:
            flash(f"Password of {user['username']} changed.", "success")
            return redirect(url_for("users.list_users"))
    return render_template("user_password.html", user=user, own=False)
