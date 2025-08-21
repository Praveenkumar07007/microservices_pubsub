from authlib.integrations.starlette_client import OAuth
from typing import Optional
from app.config.settings import settings


def create_oauth_client() -> Optional[OAuth]:
    if not settings.GOOGLE_CLIENT_ID or not settings.GOOGLE_CLIENT_SECRET:
        return None

    oauth = OAuth()
    oauth.register(
        name='google',
        client_id=settings.GOOGLE_CLIENT_ID,
        client_secret=settings.GOOGLE_CLIENT_SECRET,
        server_metadata_url=(
            'https://accounts.google.com/.well-known/openid-configuration'
        ),
        client_kwargs={
            'scope': 'openid email profile',
            'response_type': 'code',
            'prompt': 'select_account',
            'access_type': 'offline'
        }
    )
    return oauth


oauth = create_oauth_client()
