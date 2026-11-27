import pytest
from app import app


@pytest.fixture
def client():
    app.config["TESTING"] = True

    with app.test_client() as client:
        yield client


def test_home_page(client):
    response = client.get("/")
    assert response.status_code == 200


def test_dashboard_requires_admin_login(client):
    response = client.get("/dashboard")
    assert response.status_code in [302, 401, 403]


def test_products_requires_admin_login(client):
    response = client.get("/products")
    assert response.status_code in [302, 401, 403]


def test_reports_requires_admin_login(client):
    response = client.get("/reports")
    assert response.status_code in [302, 401, 403]


def test_unknown_page(client):
    response = client.get("/this-page-does-not-exist")
    assert response.status_code == 404