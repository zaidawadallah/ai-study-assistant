"""HTTP routes for the web UI and JSON API."""

from __future__ import annotations

import json
import logging

from flask import (
    Blueprint,
    Response,
    abort,
    current_app,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    url_for,
)
from werkzeug.exceptions import HTTPException, RequestEntityTooLarge

from . import validation
from .service import StudyService
from .storage import StudySetRepository

logger = logging.getLogger(__name__)
bp = Blueprint("main", __name__)


def _repository() -> StudySetRepository:
    return current_app.extensions["repository"]


def _service() -> StudyService:
    return current_app.extensions["study_service"]


# ---------------------------------------------------------------------- pages
@bp.get("/")
def index():
    return render_template(
        "index.html",
        form={},
        errors={},
        engine_name=_service().active_engine_name,
        limits=validation,
        recent=_repository().list_recent(limit=5),
    )


@bp.post("/generate")
def generate():
    form = request.form.to_dict()
    text = form.get("text", "")

    # An uploaded file replaces the text box if one was chosen.
    upload = request.files.get("notes_file")
    if upload and upload.filename:
        try:
            text = validation.read_uploaded_text(upload.filename, upload.read())
        except validation.UploadError as exc:
            return _render_form_with_errors(form, {"notes_file": str(exc)})

    gen_request = validation.validate_generation_input(
        text=text,
        title=form.get("title"),
        num_flashcards=form.get("num_flashcards"),
        num_questions=form.get("num_questions"),
        engine=form.get("engine"),
    )
    if not gen_request.is_valid:
        form["text"] = text
        return _render_form_with_errors(form, gen_request.errors)

    study_set = _service().generate(
        gen_request.text,
        gen_request.title,
        gen_request.num_flashcards,
        gen_request.num_questions,
        prefer=gen_request.engine,
    )
    study_set_id = _repository().save(study_set, gen_request.text)
    if study_set.notice:
        flash(study_set.notice, "warning")
    else:
        flash("Study set created.", "success")
    return redirect(url_for("main.view_set", study_set_id=study_set_id))


def _render_form_with_errors(form: dict, errors: dict):
    return (
        render_template(
            "index.html",
            form=form,
            errors=errors,
            engine_name=_service().active_engine_name,
            limits=validation,
            recent=_repository().list_recent(limit=5),
        ),
        400,
    )


@bp.get("/sets")
def history():
    return render_template("history.html", sets=_repository().list_recent(limit=100))


@bp.get("/sets/<int:study_set_id>")
def view_set(study_set_id: int):
    stored = _repository().get(study_set_id)
    if stored is None:
        abort(404)
    return render_template("study_set.html", stored=stored, study_set=stored.study_set)


@bp.post("/sets/<int:study_set_id>/delete")
def delete_set(study_set_id: int):
    if _repository().delete(study_set_id):
        flash("Study set deleted.", "success")
    else:
        flash("That study set no longer exists.", "warning")
    return redirect(url_for("main.history"))


@bp.get("/sets/<int:study_set_id>/export")
def export_set(study_set_id: int):
    stored = _repository().get(study_set_id)
    if stored is None:
        abort(404)
    data = stored.study_set.to_dict()
    data.update({"id": stored.id, "created_at": stored.created_at})
    filename = f"study-set-{stored.id}.json"
    return Response(
        json.dumps(data, indent=2),
        mimetype="application/json",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


# ------------------------------------------------------------------------ API
@bp.post("/api/generate")
def api_generate():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"error": "Request body must be a JSON object."}), 400

    gen_request = validation.validate_generation_input(
        text=payload.get("text"),
        title=payload.get("title"),
        num_flashcards=payload.get("num_flashcards"),
        num_questions=payload.get("num_questions"),
        engine=payload.get("engine"),
    )
    if not gen_request.is_valid:
        return jsonify({"error": "Validation failed.", "fields": gen_request.errors}), 400

    study_set = _service().generate(
        gen_request.text,
        gen_request.title,
        gen_request.num_flashcards,
        gen_request.num_questions,
        prefer=gen_request.engine,
    )
    study_set_id = _repository().save(study_set, gen_request.text)
    body = study_set.to_dict()
    body["id"] = study_set_id
    return jsonify(body), 201


@bp.get("/health")
def health():
    return jsonify({"status": "ok", "engine": _service().active_engine_name})


# ------------------------------------------------------------- error handlers
def register_error_handlers(app):
    def wants_json() -> bool:
        return request.path.startswith("/api/")

    @app.errorhandler(RequestEntityTooLarge)
    def too_large(_error):
        message = "The upload is too large. The limit is 200 KB."
        if wants_json():
            return jsonify({"error": message}), 413
        return render_template("error.html", code=413, message=message), 413

    @app.errorhandler(HTTPException)
    def http_error(error: HTTPException):
        message = {404: "We couldn't find that page or study set."}.get(error.code, error.description)
        if wants_json():
            return jsonify({"error": message}), error.code
        return render_template("error.html", code=error.code, message=message), error.code

    @app.errorhandler(Exception)
    def unexpected_error(error: Exception):
        logger.exception("Unhandled error: %s", error)
        message = "Something went wrong on our side. Please try again."
        if wants_json():
            return jsonify({"error": message}), 500
        return render_template("error.html", code=500, message=message), 500
