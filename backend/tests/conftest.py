import os
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

import pytest

BACKEND = Path(__file__).resolve().parents[1]
WORKDIR = tempfile.mkdtemp(prefix="researchiq_tests_")

# main.py creates its tables and upload folder on import, so point it at a
# scratch directory first.
os.environ["JWT_SECRET_KEY"] = "test-secret"
os.environ["DATABASE_URL"] = f"sqlite:///{Path(WORKDIR).as_posix()}/test.db"
os.chdir(WORKDIR)
sys.path.insert(0, str(BACKEND))


class FakeChroma(SimpleNamespace):
    """Stands in for chroma_service so tests need neither ChromaDB nor the model."""

    def __init__(self):
        super().__init__(indexed={}, passages=[], fail_with=None)

    def store_pdf(self, pdf_path, paper_id):
        if self.fail_with:
            raise self.fail_with
        self.indexed[paper_id] = Path(pdf_path).read_bytes()
        return {"chunks": 1}

    def semantic_search(self, query, paper_id=None, limit=5):
        return self.passages[:limit]

    def delete_paper_embeddings(self, paper_id):
        self.indexed.pop(paper_id, None)

    def paper_is_indexed(self, paper_id):
        return paper_id in self.indexed


sys.modules["chroma_service"] = FakeChroma()

from fastapi.testclient import TestClient  # noqa: E402

import main  # noqa: E402
import models  # noqa: E402
from database import engine  # noqa: E402


@pytest.fixture
def chroma(monkeypatch):
    fake = FakeChroma()
    monkeypatch.setattr(main, "chroma_service", fake)
    return fake


@pytest.fixture
def client(chroma):
    models.Base.metadata.drop_all(engine)
    models.Base.metadata.create_all(engine)
    return TestClient(main.app)


@pytest.fixture
def sign_up(client):
    def _sign_up(email="ada@example.com"):
        response = client.post("/auth/register", json={
            "name": "Ada", "email": email, "password": "correct-horse",
        })
        assert response.status_code == 200, response.text
        return {"Authorization": f"Bearer {response.json()['access_token']}"}
    return _sign_up


@pytest.fixture
def auth(sign_up):
    return sign_up()


@pytest.fixture
def paper(client, auth):
    response = client.post("/papers", headers=auth, json={
        "title": "Attention Is All You Need",
        "url": "https://arxiv.org/abs/1706.03762",
    })
    return response.json()
