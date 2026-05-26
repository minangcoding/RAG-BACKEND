from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel

from app.dependencies import get_current_user_profile
from app.supabase_client import supabase_anon


router = APIRouter(
    prefix="/auth",
    tags=["Auth"]
)


class DevLoginRequest(BaseModel):
    email: str
    password: str


@router.post("/dev-login")
def dev_login(payload: DevLoginRequest):
    """
    Endpoint login sementara untuk development.
    Nanti production login tetap dari frontend Supabase Auth.
    """

    try:
        response = supabase_anon.auth.sign_in_with_password({
            "email": payload.email,
            "password": payload.password
        })

        session = response.session
        user = response.user

        if not session:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password"
            )

        return {
            "success": True,
            "message": "Development login successful",
            "data": {
                "user_id": user.id,
                "email": user.email,
                "access_token": session.access_token,
                "refresh_token": session.refresh_token,
                "token_type": "bearer"
            }
        }

    except Exception as error:
        raise HTTPException(
            status_code=401,
            detail=str(error)
        )


@router.get("/me")
def get_me(user_context=Depends(get_current_user_profile)):
    auth_user = user_context["auth_user"]
    profile = user_context["profile"]

    return {
        "success": True,
        "message": "User profile retrieved successfully",
        "data": {
            "id": profile.get("id"),
            "user_id": profile.get("user_id"),
            "email": auth_user.email,
            "full_name": profile.get("full_name"),
            "role": profile.get("role"),
            "avatar_url": profile.get("avatar_url"),
            "status": profile.get("status")
        }
    }