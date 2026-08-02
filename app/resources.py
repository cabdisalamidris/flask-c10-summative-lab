"""JWT authentication and authorization-protected workout routes."""

from http import HTTPStatus

from flask import Blueprint, jsonify, request
from flask_jwt_extended import create_access_token, get_jwt_identity, jwt_required
from marshmallow import ValidationError

from .extensions import db
from .models import User, Workout
from .schemas import LoginSchema, RegistrationSchema, UserSchema, WorkoutSchema, WorkoutUpdateSchema

api_bp = Blueprint("api", __name__)
user_schema = UserSchema()
workout_schema = WorkoutSchema()
workouts_schema = WorkoutSchema(many=True)


def error_response(messages, status=HTTPStatus.BAD_REQUEST):
    """Return client-friendly validation errors as a list."""
    if isinstance(messages, dict):
        messages = [message for values in messages.values() for message in values]
    return jsonify({"errors": messages}), status


def request_json():
    return request.get_json(silent=True) or {}


def current_user_id():
    """Return the integer JWT subject, or ``None`` for an unusable token."""
    try:
        user_id = int(get_jwt_identity())
    except (TypeError, ValueError):
        return None
    return user_id if user_id > 0 else None


def invalid_token_identity_response():
    """Keep malformed-but-signed JWT subjects from becoming server errors."""
    return error_response(["Invalid token identity."], HTTPStatus.UNAUTHORIZED)


@api_bp.post("/signup")
def signup():
    try:
        data = RegistrationSchema().load(request_json())
    except ValidationError as error:
        return error_response(error.messages)

    if User.query.filter_by(username=data["username"]).first():
        return error_response(["Username is already in use."])
    email = data.get("email") or f"{data['username']}@workout-tracker.local"
    if User.query.filter_by(email=email).first():
        return error_response(["Email is already in use."])

    user = User(username=data["username"], email=email)
    user.password = data["password"]
    db.session.add(user)
    db.session.commit()
    return jsonify({"token": create_access_token(identity=str(user.id)), "user": user_schema.dump(user)}), 201


@api_bp.post("/register")
def register_alias():
    """Alias retained for clients following the assignment's generic route name."""
    return signup()


@api_bp.post("/login")
def login():
    try:
        data = LoginSchema().load(request_json())
    except ValidationError as error:
        return error_response(error.messages)

    user = User.query.filter_by(username=data["username"]).first()
    if not user or not user.authenticate(data["password"]):
        return error_response(["Invalid username or password."], HTTPStatus.UNAUTHORIZED)
    return jsonify({"token": create_access_token(identity=str(user.id)), "user": user_schema.dump(user)})


@api_bp.get("/me")
@jwt_required()
def me():
    user_id = current_user_id()
    if user_id is None:
        return invalid_token_identity_response()

    user = db.session.get(User, user_id)
    if not user:
        return error_response(["User not found."], HTTPStatus.UNAUTHORIZED)
    return jsonify(user_schema.dump(user))


@api_bp.get("/workouts")
@jwt_required()
def workouts_index():
    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("per_page", 10, type=int)
    if page < 1 or per_page < 1 or per_page > 100:
        return error_response(["page must be positive and per_page must be between 1 and 100."])

    user_id = current_user_id()
    if user_id is None:
        return invalid_token_identity_response()

    pagination = Workout.query.filter_by(user_id=user_id).order_by(Workout.date.desc(), Workout.id.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    return jsonify(
        {
            "workouts": workouts_schema.dump(pagination.items),
            "page": pagination.page,
            "per_page": pagination.per_page,
            "total": pagination.total,
            "pages": pagination.pages,
        }
    )


@api_bp.post("/workouts")
@jwt_required()
def workouts_create():
    try:
        data = workout_schema.load(request_json())
    except ValidationError as error:
        return error_response(error.messages)

    user_id = current_user_id()
    if user_id is None:
        return invalid_token_identity_response()

    workout = Workout(user_id=user_id, **data)
    db.session.add(workout)
    db.session.commit()
    return jsonify(workout_schema.dump(workout)), 201


def owned_workout_or_404(workout_id, user_id):
    """Fetch only a workout belonging to the authenticated user."""
    return Workout.query.filter_by(id=workout_id, user_id=user_id).first()


@api_bp.route("/workouts/<int:workout_id>", methods=["GET", "PATCH", "DELETE"])
@jwt_required()
def workout_detail(workout_id):
    user_id = current_user_id()
    if user_id is None:
        return invalid_token_identity_response()

    workout = owned_workout_or_404(workout_id, user_id)
    if not workout:
        # Conceal the existence of another user's record.
        return error_response(["Workout not found."], HTTPStatus.NOT_FOUND)

    if request.method == "GET":
        return jsonify(workout_schema.dump(workout))

    if request.method == "PATCH":
        try:
            data = WorkoutUpdateSchema().load(request_json())
        except ValidationError as error:
            return error_response(error.messages)
        if not data:
            return error_response(["Provide at least one editable field."])
        for field, value in data.items():
            setattr(workout, field, value)
        db.session.commit()
        return jsonify(workout_schema.dump(workout))

    db.session.delete(workout)
    db.session.commit()
    return "", HTTPStatus.NO_CONTENT
