
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.core.security import create_access_token


protected_endpoints = [
    "/auth/me",
    "/customers/",
    "/products/",
    "/orders/",
]


@pytest.mark.parametrize("endpoint", protected_endpoints)
def test_protected_endpoint_rejects_missing_token(endpoint):
    with TestClient(app) as client:
        response = client.get(endpoint)

    assert response.status_code == 401


@pytest.mark.parametrize("endpoint", protected_endpoints)
def test_protected_endpoint_rejects_invalid_token(endpoint):
    with TestClient(app) as client:
        response = client.get(
            endpoint,
            headers={"Authorization": "Bearer invalid-token"}
        )

    assert response.status_code == 401


def test_auth_me_accepts_valid_token():
    token = create_access_token(subject="1")

    with TestClient(app) as client:
        response = client.get(
            "/auth/me",
            headers={"Authorization": f"Bearer {token}"}
        )

    assert response.status_code == 200
    assert response.json()["id"] == 1
    assert response.json()["email"] == "admin@bizops.com"
