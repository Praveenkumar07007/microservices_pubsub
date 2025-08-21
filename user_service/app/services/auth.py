from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from app.models.user import User
from app.schemas.user import UserCreate
from app.core.security import hash_password, verify_password
from app.services.kafka_producer import user_event_producer
from app.core.types import get_column_value
from typing import Optional, cast


def create_user(user_data: UserCreate, db: Session) -> User:
    existing_user = db.query(User).filter(
        User.email == user_data.email
    ).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )

    existing_username = db.query(User).filter(
        User.username == user_data.username
    ).first()
    if existing_username:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username already taken"
        )

    hashed_pwd = hash_password(user_data.password)
    user = User(
        username=user_data.username,
        email=user_data.email,
        password=hashed_pwd,
        auth_provider="local"
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    user_dict = {
        'user_id': str(user.id),
        'name': user.username,
        'email': user.email,
        'google_id': user.google_id,
        'picture': user.profile_picture,
        'created_at': user.created_at
    }
    user_event_producer.publish_user_created_event(user_dict)

    return user


def authenticate_user(db: Session, email: str, password: str) -> User:
    user = db.query(User).filter(User.email == email).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email"
        )
    if not verify_password(password, str(user.password)):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid password"
        )
    return user  


def get_user_by_email(email: str, db: Session) -> Optional[User]:
    return db.query(User).filter(User.email == email).first()


def create_or_update_google_user(
    google_id: str,
    name: str,
    email: str,
    picture: Optional[str],
    db: Session
) -> User:
    user = db.query(User).filter(User.google_id == google_id).first()
    if user:
        user.username = name  # type: ignore
        user.profile_picture = picture  # type: ignore
        db.commit()
        db.refresh(user)
        return user

    user = db.query(User).filter(User.email == email).first()
    if user:
        # For SQLAlchemy, direct assignment is allowed regardless of type
        # The type checker doesn't understand this SQLAlchemy behavior
        user.google_id = google_id  # type: ignore
        user.profile_picture = picture  # type: ignore
        user.auth_provider = "google"  # type: ignore
        db.commit()
        db.refresh(user)
        return user

    user = User(
        username=name,
        email=email,
        google_id=google_id,
        profile_picture=picture,
        auth_provider="google",
        password=None
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    user_dict = {
        'user_id': str(user.id),
        'name': user.username,
        'email': user.email,
        'google_id': user.google_id,
        'picture': user.profile_picture,
        'created_at': user.created_at
    }
    user_event_producer.publish_user_created_event(user_dict)

    return user
