"""Seed the local database with two users and private workout records."""

from datetime import date, timedelta

from faker import Faker

from app import create_app
from app.extensions import db
from app.models import User, Workout

app = create_app()
fake = Faker()


def create_user(username, email, password):
    user = User(username=username, email=email)
    user.password = password
    db.session.add(user)
    return user


with app.app_context():
    db.drop_all()
    db.create_all()

    alex = create_user("alex", "alex@example.com", "password123")
    sam = create_user("sam", "sam@example.com", "password123")
    db.session.flush()

    for owner in (alex, sam):
        for offset in range(3):
            db.session.add(
                Workout(
                    title=fake.random_element(["Morning run", "Strength training", "Yoga flow"]),
                    duration=fake.random_int(min=20, max=75),
                    date=date.today() - timedelta(days=offset),
                    notes=fake.sentence(),
                    user_id=owner.id,
                )
            )
    db.session.commit()
    print("Database seeded.")
