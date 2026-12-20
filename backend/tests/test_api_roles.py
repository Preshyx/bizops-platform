
from types import SimpleNamespace

from fastapi.testclient import TestClient

from app.main import app
from app.core.dependencies import get_current_user


def test_staff_cannot_create_products():
    app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(
        id=2,
        role="staff",
        is_active=True
    )

    try:
        with TestClient(app) as client:
            response = client.post("/products/", json={})

        assert response.status_code == 403

    finally:
        app.dependency_overrides.clear()


def test_staff_cannot_delete_customers():
    app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(
        id=2,
        role="staff",
        is_active=True
    )

    try:
        with TestClient(app) as client:
            response = client.delete("/customers/1")

        assert response.status_code == 403

    finally:
        app.dependency_overrides.clear()


def test_staff_can_view_products():
    app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(
        id=2,
        role="staff",
        is_active=True
    )

    try:
        with TestClient(app) as client:
            response = client.get("/products/")

        assert response.status_code == 200

    finally:
        app.dependency_overrides.clear()


def test_admin_passes_product_permission_check():
    app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(
        id=1,
        role="admin",
        is_active=True
    )

    try:
        with TestClient(app) as client:
            response = client.post("/products/", json={})

        # Admin passes the role check, but the empty product
        # payload fails product validation.
        assert response.status_code == 422

    finally:
        app.dependency_overrides.clear()
