"""Lab 44: backup and recovery pages (Administrator only)."""
from flask import Blueprint, render_template, request, redirect, url_for, flash, send_file
from models import backup_model
from models.backup_model import BackupError

backup_bp = Blueprint("backup", __name__, url_prefix="/backup")

CONFIRM_WORD = "RESTORE"


@backup_bp.route("/")
def index():
    return render_template("backup.html", backups=backup_model.list_backups(),
                           current=backup_model.current_counts(), drill=None)


@backup_bp.route("/create", methods=["POST"])
def create():
    try:
        name = backup_model.create_backup()
        flash(f"Backup saved: {name}", "success")
    except BackupError as e:
        flash(str(e), "error")
    return redirect(url_for("backup.index"))


@backup_bp.route("/drill", methods=["POST"])
def drill():
    result = backup_model.run_drill()
    return render_template("backup.html", backups=backup_model.list_backups(),
                           current=backup_model.current_counts(), drill=result)


@backup_bp.route("/<name>/download")
def download(name):
    try:
        path = backup_model.resolve(name)
    except BackupError as e:
        flash(str(e), "error")
        return redirect(url_for("backup.index"))
    return send_file(path, as_attachment=True, download_name=name)


@backup_bp.route("/<name>/restore", methods=["GET", "POST"])
def restore(name):
    try:
        path = backup_model.resolve(name)
    except BackupError as e:
        flash(str(e), "error")
        return redirect(url_for("backup.index"))
    check = backup_model.check_database(path)
    if request.method == "POST":
        if request.form.get("confirm", "").strip() != CONFIRM_WORD:
            flash(f"Type {CONFIRM_WORD} in capital letters to confirm.", "error")
        else:
            try:
                result = backup_model.restore_backup(name)
                flash(f"Database restored from {name}. The data it replaced was saved as {result['safety']}.", "success")
                return redirect(url_for("backup.index"))
            except BackupError as e:
                flash(str(e), "error")
    return render_template("backup_restore.html", name=name, check=check,
                           current=backup_model.current_counts(), word=CONFIRM_WORD)
