from fastapi import APIRouter, Request, Depends, HTTPException, status
from fastapi.responses import RedirectResponse
from typing import Dict
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.oauth import oauth
from app.core.security import create_access_token, set_auth_cookie
from app.services.auth import create_or_update_google_user


router = APIRouter()


@router.get('/google/login')
async def google_login(request: Request) -> RedirectResponse:
    if oauth is None:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Google OAuth not configured"
        )

    redirect_uri = "http://localhost:8001/api/google/callback"
    return await oauth.google.authorize_redirect(request, redirect_uri)  # type: ignore[no-any-return]


@router.get('/google/callback', include_in_schema=False)
async def google_callback(request: Request, db: Session = Depends(get_db)) -> RedirectResponse:
    if oauth is None:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Google OAuth not configured"
        )

    try:
        token = await oauth.google.authorize_access_token(request)
        userinfo_response = await oauth.google.get(
            'https://openidconnect.googleapis.com/v1/userinfo',
            token=token
        )
        user_data = userinfo_response.json()

        google_id = user_data.get("sub")
        name = user_data.get("name")
        email = user_data.get("email")
        picture = user_data.get("picture")

        if not google_id or not email:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Required user information not available"
            )

        if not name:
            name = email.split("@")[0]

        user = create_or_update_google_user(
            google_id,
            name,
            email,
            picture,
            db
        )
        access_token = create_access_token(
            data={"mail": user.email, "user_id": str(user.id)}
        )

        response = RedirectResponse(
            url="http://localhost:8001/api/google/success",
            status_code=302
        )
        set_auth_cookie(response, access_token)
        return response

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Authentication failed: {str(e)}"
        )


@router.get('/google/success', include_in_schema=False)
async def google_success() -> Dict[str, str]:
    return {"message": "Google authentication successful"}
