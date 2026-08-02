# Workout Tracker API

A Flask REST API for privately tracking workouts. Authentication uses JSON Web Tokens (JWT), passwords are hashed with Flask-Bcrypt, and every workout is owned by exactly one user.

## Installation

```bash
pipenv install --dev
pipenv run flask --app app db upgrade
pipenv run python seed.py
```

For a new database migration after changing models:

```bash
pipenv run flask --app app db migrate -m "Describe the change"
pipenv run flask --app app db upgrade
```

## Run and test

```bash
pipenv run python app.py
pipenv run pytest
```

The API runs at `http://localhost:5555`, matching the JWT client proxy. Configure `DATABASE_URL`, `SECRET_KEY`, and `JWT_SECRET_KEY` in your environment before production use.

## Authentication

Send `Authorization: Bearer <token>` for protected endpoints. `POST /signup` and `POST /login` return a token and user object. The supplied JWT client uses `/signup`; `/register` is also available as an equivalent assignment-friendly alias.

## Endpoints

| Method | Endpoint | Description |
| --- | --- | --- |
| GET | `/` | Confirm that the Workout Tracker API is running and list its primary endpoints. |
| POST | `/signup` | Create an account and receive a JWT. Requires `username`, `password`, and `password_confirmation`; `email` is accepted when available, but optional for the supplied client. |
| POST | `/register` | Alias for signup. |
| POST | `/login` | Authenticate with `username` and `password`; returns a JWT. |
| GET | `/me` | Return the authenticated user. |
| GET | `/workouts?page=1&per_page=10` | Return only the current user's paginated workouts. |
| POST | `/workouts` | Create a workout for the current user. Requires `title`, `duration`, and ISO `date`. Optional `notes`. |
| GET | `/workouts/<id>` | Return one of the current user's workouts. |
| PATCH | `/workouts/<id>` | Update one or more fields on the current user's workout. |
| DELETE | `/workouts/<id>` | Delete the current user's workout. |

Unauthorized users receive `401`; attempts to access another user's workout receive `404`, so record ownership is not disclosed.
