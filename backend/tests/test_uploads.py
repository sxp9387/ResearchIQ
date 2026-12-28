from pathlib import Path

import pytest

import main

PDF = b"%PDF-1.4\nfirst version"


@pytest.fixture(autouse=True)
def upload_dir(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "UPLOAD_DIR", str(tmp_path))
    return tmp_path


@pytest.fixture
def upload(client, auth, paper):
    def _upload(content=PDF, name="paper.pdf"):
        return client.post(
            "/upload", headers=auth, data={"paper_id": paper["id"]},
            files={"file": (name, content, "application/pdf")},
        )
    return _upload


def test_uploaded_pdf_can_be_read_back(client, auth, paper, upload):
    assert upload().status_code == 200
    assert client.get(f"/papers/{paper['id']}/pdf", headers=auth).content == PDF


def test_file_that_is_not_a_pdf_is_rejected(upload, upload_dir):
    assert upload(b"<html>not a pdf</html>").status_code == 400
    assert list(upload_dir.iterdir()) == []


def test_oversized_pdf_is_rejected(upload, upload_dir, monkeypatch):
    monkeypatch.setattr(main, "MAX_UPLOAD_BYTES", 10)
    assert upload().status_code == 413
    assert list(upload_dir.iterdir()) == []


def test_client_filename_cannot_choose_the_path(upload, upload_dir):
    response = upload(name="..\\..\\evil.pdf")
    assert "evil" not in response.json()["filename"]
    assert Path(response.json()["pdf_path"]).parent == upload_dir


def test_replacing_a_pdf_removes_the_old_file(client, auth, paper, upload, upload_dir):
    upload()
    upload(b"%PDF-1.4\nsecond version")
    assert len(list(upload_dir.iterdir())) == 1
    assert b"second" in client.get(f"/papers/{paper['id']}/pdf", headers=auth).content


def test_failed_replacement_keeps_the_original(client, auth, paper, upload, upload_dir, chroma):
    upload()
    chroma.fail_with = ValueError("No readable text was found in the PDF.")
    assert upload(b"%PDF-1.4\nscanned").status_code == 500
    assert len(list(upload_dir.iterdir())) == 1
    assert client.get(f"/papers/{paper['id']}/pdf", headers=auth).content == PDF


def test_deleting_a_paper_deletes_its_pdf(client, auth, paper, upload, upload_dir, chroma):
    upload()
    assert client.delete(f"/papers/{paper['id']}", headers=auth).status_code == 200
    assert list(upload_dir.iterdir()) == []
    assert chroma.indexed == {}
