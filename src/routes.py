from flask import Blueprint, redirect, render_template, request, url_for

from .entries import complete_todo, create_entry, list_entries


entries_bp = Blueprint("entries", __name__)


@entries_bp.get("/")
def index():
    return render_template("index.html", entries=list_entries(), error=None)


@entries_bp.post("/entries")
def add_entry():
    kind = request.form.get("kind", "")
    content = request.form.get("content", "")

    try:
        create_entry(kind, content)
    except ValueError as error:
        return (
            render_template(
                "index.html",
                entries=list_entries(),
                error=str(error),
                submitted_kind=kind,
                submitted_content=content,
            ),
            400,
        )

    return redirect(url_for("entries.index"), code=303)


@entries_bp.post("/entries/<int:entry_id>/complete")
def mark_complete(entry_id):
    if not complete_todo(entry_id):
        return "Entry not found.", 404
    return redirect(url_for("entries.index"), code=303)
