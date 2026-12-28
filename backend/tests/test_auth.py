import os
import subprocess
import sys

from conftest import BACKEND


def test_login_returns_a_working_token(client, sign_up):
    sign_up("grace@example.com")
    login = client.post("/auth/login", json={
        "email": "Grace@Example.com", "password": "correct-horse",
    })
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    assert client.get("/auth/me", headers=headers).json()["email"] == "grace@example.com"


def test_wrong_password_is_rejected(client, sign_up):
    sign_up()
    response = client.post("/auth/login", json={
        "email": "ada@example.com", "password": "wrong-password",
    })
    assert response.status_code == 401


def test_forged_token_is_rejected(client, sign_up):
    from jose import jwt

    sign_up()
    forged = jwt.encode({"sub": "1"}, "researchiq-development-secret-key", algorithm="HS256")
    response = client.get("/auth/me", headers={"Authorization": f"Bearer {forged}"})
    assert response.status_code == 401


def test_papers_are_private_to_their_owner(client, paper, sign_up):
    other = sign_up("mallory@example.com")
    assert client.get(f"/papers/{paper['id']}", headers=other).status_code == 404
    assert client.delete(f"/papers/{paper['id']}", headers=other).status_code == 404


def test_app_will_not_start_without_a_signing_key(tmp_path):
    # An empty value also stops load_dotenv from filling it in from a local .env.
    env = {**os.environ, "JWT_SECRET_KEY": "", "PYTHONPATH": str(BACKEND)}
    code = (
        "import sys, types;"
        "sys.modules['chroma_service'] = types.ModuleType('chroma_service');"
        "import main"
    )
    result = subprocess.run(
        [sys.executable, "-c", code], cwd=tmp_path, env=env, capture_output=True, text=True,
    )
    assert result.returncode != 0
    assert "JWT_SECRET_KEY is not set" in result.stderr
