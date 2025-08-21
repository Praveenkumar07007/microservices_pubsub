from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.models.user import User
from app.services.kafka_producer import user_event_producer
from app.core.types import get_column_value
from shared_utils.schemas import UserCreate, UserResponse


router = APIRouter()


@router.post(
    "/users", response_model=UserResponse, status_code=status.HTTP_201_CREATED
)
async def create_user(user_data: UserCreate, db: Session = Depends(get_db)) -> UserResponse:
    existing_user = db.query(User).filter(
        User.email == user_data.email
    ).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User with this email already exists"
        )

    try:
        # Check if username already exists
        existing_username = db.query(User).filter(
            User.username == user_data.name
        ).first()

        # Make username unique by adding timestamp if needed
        from datetime import datetime
        username = user_data.name
        if existing_username:
            timestamp = int(datetime.now().timestamp())
            username = f"{user_data.name}_{timestamp}"

        new_user = User()
        new_user.username = username  # type: ignore
        new_user.email = user_data.email  # type: ignore
        new_user.google_id = user_data.google_id  # type: ignore
        new_user.profile_picture = user_data.picture  # type: ignore
        new_user.auth_provider = "google" if user_data.google_id else "local"  # type: ignore

        db.add(new_user)
        db.commit()
        db.refresh(new_user)

        user_dict = {
            'user_id': str(new_user.id),
            'name': new_user.username,
            'email': new_user.email,
            'google_id': new_user.google_id,
            'picture': new_user.profile_picture,
            'created_at': (
                new_user.created_at.isoformat()
                if new_user.created_at
                else None
            )
        }

        try:
            user_event_producer.publish_user_created_event(user_dict)
        except Exception as kafka_error:
            print(
                f"Warning: Failed to publish user creation event to Kafka: "
                f"{kafka_error}"
            )

        return UserResponse(
            id=str(new_user.id),
            name=get_column_value(new_user.username),
            email=get_column_value(new_user.email),
            google_id=get_column_value(new_user.google_id),
            picture=get_column_value(new_user.profile_picture),
            created_at=get_column_value(new_user.created_at),
            updated_at=get_column_value(new_user.created_at)
        )

    except Exception as e:
        db.rollback()
        import traceback
        error_details = traceback.format_exc()
        print(f"ERROR creating user: {str(e)}")
        print(f"Full traceback: {error_details}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create user: {str(e)}"
        )


@router.get("/users/{user_id}", response_model=UserResponse)
async def get_user(user_id: str, db: Session = Depends(get_db)) -> UserResponse:
    user = db.query(User).filter(User.id == int(user_id)).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )

    return UserResponse(
        id=str(user.id),
        name=get_column_value(user.username),
        email=get_column_value(user.email),
        google_id=get_column_value(user.google_id),
        picture=get_column_value(user.profile_picture),
        created_at=get_column_value(user.created_at),
        updated_at=get_column_value(user.updated_at) if hasattr(user, "updated_at") else None
    )
