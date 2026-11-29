import io
import json


def test_home_page(client):
    response = client.get("/")
    assert response.status_code == 200
    assert b"Turn your notes into a study session" in response.data
    assert b"Offline engine" in response.data


def test_generate_creates_set_and_redirects(client, sample_notes):
    response = client.post("/generate", data={"text": sample_notes, "title": "Transport"})
    assert response.status_code == 302
    page = client.get(response.headers["Location"])
    assert page.status_code == 200
    assert b"Transport" in page.data
    assert b"What is TCP?" in page.data


def test_generate_validation_errors_rerender_form(client):
    response = client.post("/generate", data={"text": "short", "num_flashcards": "99"})
    assert response.status_code == 400
    assert b"at least 50 characters" in response.data
    assert b"between 3 and 20" in response.data
    assert b"short" in response.data  # user's text is kept


def test_generate_from_upload(client, sample_notes):
    data = {"notes_file": (io.BytesIO(sample_notes.encode()), "notes.txt"), "text": ""}
    response = client.post("/generate", data=data, content_type="multipart/form-data")
    assert response.status_code == 302


def test_upload_rejects_wrong_type(client):
    data = {"notes_file": (io.BytesIO(b"%PDF"), "notes.pdf")}
    response = client.post("/generate", data=data, content_type="multipart/form-data")
    assert response.status_code == 400
    assert b"Only .txt and .md" in response.data


def test_user_text_is_escaped(client, sample_notes):
    response = client.post("/generate", data={"text": sample_notes, "title": "<script>alert(1)</script>"})
    page = client.get(response.headers["Location"])
    assert b"<script>alert(1)</script>" not in page.data
    assert b"&lt;script&gt;" in page.data


def test_history_export_and_delete(client, sample_notes):
    location = client.post("/generate", data={"text": sample_notes, "title": "Keep"}).headers["Location"]
    set_id = location.rstrip("/").split("/")[-1]

    assert b"Keep" in client.get("/sets").data

    export = client.get(f"/sets/{set_id}/export")
    assert export.status_code == 200
    assert "attachment" in export.headers["Content-Disposition"]
    assert json.loads(export.data)["title"] == "Keep"

    assert client.post(f"/sets/{set_id}/delete").status_code == 302
    assert client.get(f"/sets/{set_id}").status_code == 404


def test_missing_set_is_friendly_404(client):
    response = client.get("/sets/12345")
    assert response.status_code == 404
    assert b"find that page or study set" in response.data  # apostrophe is HTML-escaped


def test_api_generate(client, sample_notes):
    response = client.post("/api/generate", json={"text": sample_notes, "num_questions": 3})
    assert response.status_code == 201
    body = response.get_json()
    assert body["engine"] == "local"
    assert body["id"] >= 1
    assert len(body["quiz"]) <= 3


def test_api_validation_error(client):
    response = client.post("/api/generate", json={"text": "tiny"})
    assert response.status_code == 400
    assert "text" in response.get_json()["fields"]


def test_api_requires_json_object(client):
    assert client.post("/api/generate", data="not json", content_type="application/json").status_code == 400
    assert client.post("/api/generate", json=[1, 2]).status_code == 400


def test_api_404_is_json(client):
    response = client.get("/api/unknown")
    assert response.status_code == 404
    assert response.is_json


def test_health(client):
    assert client.get("/health").get_json() == {"status": "ok", "engine": "local"}
