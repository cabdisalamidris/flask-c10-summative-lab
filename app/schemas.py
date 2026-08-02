"""Marshmallow schemas used to validate and serialize API data."""

from marshmallow import EXCLUDE, Schema, ValidationError, fields, validate, validates_schema


class UserSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    id = fields.Int(dump_only=True)
    username = fields.Str(required=True, validate=validate.Length(min=3, max=80))
    email = fields.Email(required=True, validate=validate.Length(max=255))
    created_at = fields.DateTime(dump_only=True)


class RegistrationSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    username = fields.Str(required=True, validate=validate.Length(min=3, max=80))
    # Optional because the supplied JWT client collects username and password only.
    email = fields.Email(required=False, validate=validate.Length(max=255))
    password = fields.Str(required=True, load_only=True, validate=validate.Length(min=8, max=128))
    password_confirmation = fields.Str(required=True, load_only=True)

    @validates_schema
    def passwords_match(self, data, **_kwargs):
        if data["password"] != data["password_confirmation"]:
            raise ValidationError({"password_confirmation": ["Passwords must match."]})


class LoginSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    username = fields.Str(required=True)
    password = fields.Str(required=True, load_only=True)


class WorkoutSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    id = fields.Int(dump_only=True)
    title = fields.Str(required=True, validate=validate.Length(min=1, max=120))
    duration = fields.Int(required=True, validate=validate.Range(min=1, max=1440))
    date = fields.Date(required=True)
    notes = fields.Str(allow_none=True, validate=validate.Length(max=2000))
    user_id = fields.Int(dump_only=True)
    created_at = fields.DateTime(dump_only=True)


class WorkoutUpdateSchema(WorkoutSchema):
    title = fields.Str(validate=validate.Length(min=1, max=120))
    duration = fields.Int(validate=validate.Range(min=1, max=1440))
    date = fields.Date()
