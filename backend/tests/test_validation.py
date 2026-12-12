"""
Server-side input validation and privacy-safe 422 sanitization tests (Task Su-03).
"""

from fastapi.testclient import TestClient


def test_intake_rejects_whitespace_title_and_blank_ingredients(client: TestClient):
    secret_title = "SECRET_UNPUBLISHED_FORMULA_XYZ"
    resp_blank_title = client.post(
        "/api/v1/classify",
        json={"formulation_title": "    ", "ingredients": ["Herb A"]},
    )
    assert resp_blank_title.status_code == 422
    assert "input" not in str(resp_blank_title.json())

    resp_blank_ing = client.post(
        "/api/v1/referral/export",
        json={"formulation_title": secret_title, "ingredients": ["   "]},
    )
    assert resp_blank_ing.status_code == 422
    body_str = str(resp_blank_ing.json())
    assert secret_title not in body_str


def test_intake_rejects_invalid_intended_use(client: TestClient):
    resp = client.post(
        "/api/v1/classify",
        json={
            "formulation_title": "Synthetic Sample",
            "ingredients": ["Herb A"],
            "intended_use": "invalid_route_override",
        },
    )
    assert resp.status_code == 422


def test_intake_rejects_oversized_ingredients_list(client: TestClient):
    resp = client.post(
        "/api/v1/classify",
        json={
            "formulation_title": "Synthetic Multi-Ingredient List",
            "ingredients": [f"Herb-{i}" for i in range(51)],
        },
    )
    assert resp.status_code == 422


def test_answer_rejects_whitespace_only_query(client: TestClient):
    resp = client.post(
        "/api/v1/answer",
        json={"query": "      ", "jurisdiction": "India", "language": "en"},
    )
    assert resp.status_code == 422


def test_auth_login_422_never_echoes_submitted_password(client: TestClient):
    secret_pw = "MyTopSecretStaffPass!42"
    resp = client.post(
        "/api/v1/auth/login",
        json={"username": "ab", "password": secret_pw},  # username too short -> 422
    )
    assert resp.status_code == 422
    assert secret_pw not in resp.text
