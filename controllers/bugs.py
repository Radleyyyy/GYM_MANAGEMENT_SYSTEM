"""Lab 43: bug tracking pages (Administrator and Gym Manager only)."""
from flask import Blueprint, render_template, request, redirect, url_for, flash, g
from models import bug_model

bugs_bp = Blueprint("bugs", __name__, url_prefix="/bugs")


def read_form():
    return {k: request.form.get(k, "").strip() for k in bug_model.FIELDS}


def _page(form, editing, bug=None):
    return render_template("bug_form.html", form=form, editing=editing, bug=bug,
                           modules=bug_model.MODULES, severities=bug_model.SEVERITIES,
                           statuses=bug_model.STATUSES, retests=bug_model.RETESTS)


@bugs_bp.route("/")
def list_bugs():
    q = request.args.get("q", "").strip()
    status = request.args.get("status", "")
    severity = request.args.get("severity", "")
    module = request.args.get("module", "")
    if status not in bug_model.STATUSES:
        status = ""
    if severity not in bug_model.SEVERITIES:
        severity = ""
    if module not in bug_model.MODULES:
        module = ""
    return render_template("bug_list.html", bugs=bug_model.list_bugs(q, status, severity, module),
                           counts=bug_model.counts(), q=q, status=status, severity=severity, module=module,
                           modules=bug_model.MODULES, severities=bug_model.SEVERITIES,
                           statuses=bug_model.STATUSES)


@bugs_bp.route("/new", methods=["GET", "POST"])
def new():
    form = {k: "" for k in bug_model.FIELDS}
    form.update(severity="Medium", status="Open", retest="Not retested")
    if request.method == "POST":
        form = read_form()
        errors = bug_model.validate(form)
        if errors:
            for e in errors:
                flash(e, "error")
        else:
            _, code = bug_model.create_bug(form, g.user["full_name"])
            flash(f"Bug {code} recorded.", "success")
            return redirect(url_for("bugs.list_bugs"))
    return _page(form, editing=False)


@bugs_bp.route("/<int:bug_id>/edit", methods=["GET", "POST"])
def edit(bug_id):
    bug = bug_model.get_bug(bug_id)
    if bug is None:
        flash("Bug not found.", "error")
        return redirect(url_for("bugs.list_bugs"))
    if request.method == "POST":
        form = read_form()
        errors = bug_model.validate(form)
        if errors:
            for e in errors:
                flash(e, "error")
        else:
            bug_model.update_bug(bug_id, form)
            flash(f"Bug {bug['bug_code']} updated.", "success")
            return redirect(url_for("bugs.list_bugs"))
    else:
        form = {k: (bug[k] or "") for k in bug_model.FIELDS}
    return _page(form, editing=True, bug=bug)
