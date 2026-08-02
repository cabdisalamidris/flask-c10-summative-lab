"""Core authentication, pagination, and ownership tests."""

import pytest
from flask_jwt_extended import create_access_token

from app import create_app
from app.extensions import db


@pytest.fixture()
def app(tmp_path):
    app = create_app(
        {
            "TESTING": True,
            "SQLALCHEMY_DATABASE_URI": f"sqlite:///{tmp_path / 'test.db'}",
            "JWT_SECRET_KEY": "test-secret-key-with-more-than-thirty-two-characters",
        }
    )
    with app.app_context():
        db.create_all()
    yield app
    with app.app_context():
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


def signup(client, username, email):
    response = client.post(
        "/signup",
        json={
            "username": username,
            "email": email,
            "password": "password123",
            "password_confirmation": "password123",
        },
    )
    assert response.status_code == 201
    return response.get_json()["token"]


def auth_headers(token):
    return {"Authorization": f"Bearer {token}"}


def test_index_reports_available_endpoints(client):
    response = client.get("/")
    assert response.status_code == 200
    assert response.get_json()["message"] == "Workout Tracker API is running"
    assert "/workouts" in response.get_json()["available_endpoints"]


def test_signup_and_me(client):
    token = signup(client, "alex", "alex@example.com")
    response = client.get("/me", headers=auth_headers(token))
    assert response.status_code == 200
    assert response.get_json()["username"] == "alex"
    assert "password_hash" not in response.get_json()


def test_me_returns_401_json_for_missing_or_invalid_tokens(client):
    missing = client.get("/me")
    invalid = client.get("/me", headers=auth_headers("not-a-valid-jwt"))

    assert missing.status_code == 401
    assert invalid.status_code == 401
    assert "errors" in missing.get_json()
    assert "errors" in invalid.get_json()


def test_me_returns_401_for_a_signed_token_with_an_invalid_subject(client):
    """A bad subject must be treated as unauthorized rather than causing a 500."""
    with client.application.app_context():
        token = create_access_token(identity="not-an-integer")

    response = client.get("/me", headers=auth_headers(token))

    assert response.status_code == 401
    assert response.get_json() == {"errors": ["Invalid token identity."]}


def test_signup_supports_the_supplied_client_without_an_email(client):
    response = client.post(
        "/signup",
        json={"username": "clientuser", "password": "password123", "password_confirmation": "password123"},
    )
    assert response.status_code == 201
    assert response.get_json()["user"]["email"] == "clientuser@workout-tracker.local"


def test_workouts_are_paginated_and_private(client):
    alex_token = signup(client, "alex", "alex@example.com")
    sam_token = signup(client, "sam", "sam@example.com")
    create = client.post(
        "/workouts",
        headers=auth_headers(alex_token),
        json={"title": "Run", "duration": 30, "date": "2026-08-02"},
    )
    workout_id = create.get_json()["id"]

    index = client.get("/workouts?page=1&per_page=1", headers=auth_headers(alex_token))
    assert index.status_code == 200
    assert index.get_json()["total"] == 1

    forbidden = client.patch(
        f"/workouts/{workout_id}", headers=auth_headers(sam_token), json={"duration": 1}
    )
    assert forbidden.status_code == 404


def test_login_and_workout_crud(client):
    signup(client, "alex", "alex@example.com")
    login = client.post("/login", json={"username": "alex", "password": "password123"})
    assert login.status_code == 200
    token = login.get_json()["token"]

    unauthorized = client.get("/workouts")
    assert unauthorized.status_code == 401

    created = client.post(
        "/workouts",
        headers=auth_headers(token),
        json={"title": "Run", "duration": 30, "date": "2026-08-02", "notes": "Easy pace"},
    )
    assert created.status_code == 201
    workout_id = created.get_json()["id"]

    index = client.get("/workouts?page=1&per_page=5", headers=auth_headers(token))
    assert index.status_code == 200
    assert index.get_json()["workouts"][0]["id"] == workout_id
    assert index.get_json()["page"] == 1
    assert index.get_json()["per_page"] == 5
    assert index.get_json()["total"] == 1
    assert index.get_json()["pages"] == 1

    updated = client.patch(
        f"/workouts/{workout_id}", headers=auth_headers(token), json={"duration": 45}
    )
    assert updated.status_code == 200
    assert updated.get_json()["duration"] == 45

    deleted = client.delete(f"/workouts/{workout_id}", headers=auth_headers(token))
    assert deleted.status_code == 204
    assert client.get(f"/workouts/{workout_id}", headers=auth_headers(token)).status_code == 404
