import jwt
from fastapi import APIRouter, Depends, HTTPException, status
from jwt import PyJWKClient
from jwt.exceptions import InvalidTokenError, PyJWKClientConnectionError, PyJWKClientError
from pydantic import EmailStr, TypeAdapter, ValidationError
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models import User
from app.dependencies import get_current_user
from app.schemas import (
    GoogleCredentialRequest,
    LoginRequest,
    TokenResponse,
    UserCreate,
    UserResponse,
)
from app.security import create_access_token, hash_password, verify_password

router = APIRouter(prefix="/api/auth", tags=["authentication"])
google_jwks_client = PyJWKClient(
    "https://www.googleapis.com/oauth2/v3/certs",
    timeout=5,
)


@router.get("/google/config")
def get_google_sign_in_config():
    return {"client_id": settings.google_client_id}


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
)
def register_user(
    user_data: UserCreate,
    db: Session = Depends(get_db),
):
    email = str(user_data.email).lower()

    existing_user = db.scalar(select(User).where(User.email == email))

    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    new_user = User(
        full_name=user_data.full_name.strip(),
        email=email,
        hashed_password=hash_password(user_data.password),
    )

    db.add(new_user)

    try:
        db.commit()
    except IntegrityError:
        # Also handles two registrations for the same email arriving together.
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    db.refresh(new_user)
    return new_user


@router.post("/login", response_model=TokenResponse)
def login_user(
    credentials: LoginRequest,
    db: Session = Depends(get_db),
):
    email = str(credentials.email).lower()

    user = db.scalar(select(User).where(User.email == email))

    if (
        user is None
        or user.hashed_password is None
        or not verify_password(credentials.password, user.hashed_password)
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password.",
        )

    token = create_access_token(user.id)

    return {
        "access_token": token,
        "token_type": "bearer",
    }


@router.post("/google", response_model=TokenResponse)
def google_sign_in(
    credentials: GoogleCredentialRequest,
    db: Session = Depends(get_db),
):
    if not settings.google_client_id:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Google sign-in is not configured.",
        )

    try:
        signing_key = google_jwks_client.get_signing_key_from_jwt(
            credentials.credential,
        ).key
        claims = jwt.decode(
            credentials.credential,
            signing_key,
            algorithms=["RS256"],
            audience=settings.google_client_id,
            issuer=["accounts.google.com", "https://accounts.google.com"],
            options={
                "require": [
                    "exp",
                    "iat",
                    "iss",
                    "aud",
                    "sub",
                    "email",
                    "email_verified",
                ],
            },
        )
    except PyJWKClientConnectionError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Google sign-in is temporarily unavailable.",
        ) from exc
    except (InvalidTokenError, PyJWKClientError) as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid Google credential.",
        ) from exc

    if claims.get("email_verified") is not True:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Google must verify your email address.",
        )

    try:
        email = str(TypeAdapter(EmailStr).validate_python(claims.get("email"))).lower()
    except ValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Google did not provide a valid email address.",
        ) from exc

    google_sub_id = claims.get("sub")
    if not isinstance(google_sub_id, str) or not google_sub_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Google did not provide a valid account identifier.",
        )

    user = db.scalar(
        select(User).where(User.google_sub_id == google_sub_id),
    )
    if user is None:
        user = db.scalar(select(User).where(User.email == email))
        if user is not None and user.google_sub_id is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="This email is already linked to a different Google account.",
            )

        if user is None:
            name = claims.get("name")
            if not isinstance(name, str) or not name.strip():
                name = email.split("@", 1)[0]

            user = User(
                full_name=name.strip()[:80],
                email=email,
                hashed_password=None,
                google_sub_id=google_sub_id,
                is_verified=True,
            )
            db.add(user)
        else:
            user.google_sub_id = google_sub_id
            user.is_verified = True

        try:
            db.commit()
        except IntegrityError as exc:
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Could not link this Google account. Please try again.",
            ) from exc

    return {
        "access_token": create_access_token(user.id),
        "token_type": "bearer",
    }


@router.get("/me", response_model=UserResponse)
def get_my_account(
    current_user: User = Depends(get_current_user),
):
    return current_user
