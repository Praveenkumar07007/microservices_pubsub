from typing import List, Dict, Any, cast

from fastapi import APIRouter, Depends, HTTPException, status, Response
from sqlalchemy.orm import Session
from app.core.types import get_column_value

from app.models.user import User
from app.schemas.blog import BlogCreate, BlogResponse
from app.schemas.user import (
    UserCreate,
    UserResponse,
    LoginRequest,
    TokenResponse,
    ProfileResponse
)
from app.core.security import (
    hash_password,
    verify_password,
    create_access_token,
    get_current_user,
    set_auth_cookie,
    clear_auth_cookie
)
from app.core.database import get_db
from app.services.kafka_producer import user_event_producer
from app.services.blog import create_blog, get_all_blogs
from app.tasks.celery_app import send_email_task


router = APIRouter()


def create_user(user_data: UserCreate, db: Session) -> User:
    """Create a new user."""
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

    # Publish user created event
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
    """Authenticate a user by email and password."""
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


@router.post("/register", response_model=UserResponse)
def register_user(user: UserCreate, db: Session = Depends(get_db)) -> UserResponse:
    """Register a new user."""
    return create_user(user, db)


@router.post("/login", response_model=TokenResponse)
def login(
    request: LoginRequest,
    response: Response,
    db: Session = Depends(get_db)
) -> TokenResponse:
    """Login user and set authentication cookie."""
    user = authenticate_user(db, request.email, request.password)
    access_token = create_access_token(
        data={"mail": user.email, "user_id": str(user.id)}
    )

    # Set cookie for browser-based access
    set_auth_cookie(response, access_token)

    return TokenResponse(access_token=access_token, token_type="bearer")


@router.post("/logout")
def logout(response: Response) -> Dict[str, str]:
    """Clear authentication cookie and logout user."""
    clear_auth_cookie(response)
    return {"message": "Successfully logged out"}


@router.get("/profile", response_model=ProfileResponse)
def read_profile(
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> ProfileResponse:
    """Get the current user's profile."""
    user = db.query(User).filter(User.email == current_user["email"]).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )

    return ProfileResponse(
        message="Profile fetched successfully",
        email=get_column_value(user.email),
        username=get_column_value(user.username),
        auth_provider=get_column_value(user.auth_provider),
        profile_picture=get_column_value(user.profile_picture)
    )


@router.post("/posts", response_model=BlogResponse)
def create_blog_post(
    post: BlogCreate,
    db: Session = Depends(get_db),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> BlogResponse:
    """Create a new blog post."""
    new_post = create_blog(post, db)
    send_email_task.delay(
        new_post.title,
        new_post.description,
        current_user["email"]
    )
    return new_post


@router.get("/posts", response_model=List[BlogResponse])
def get_posts(db: Session = Depends(get_db)) -> List[BlogResponse]:
    """Get all blog posts."""
    blogs = get_all_blogs(db)
    return cast(List[BlogResponse], blogs)
