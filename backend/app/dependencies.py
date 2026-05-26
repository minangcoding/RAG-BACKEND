from fastapi import Header, HTTPException, status, Depends
from app.supabase_client import supabase_anon, supabase_admin


def get_bearer_token(authorization: str | None = Header(default=None)):
    if not authorization:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authorization header is missing"
        )

    if not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authorization header format"
        )

    return authorization.replace("Bearer ", "")


def get_current_user(token: str = Depends(get_bearer_token)):
    """
    Validasi access token Supabase.
    """

    try:
        user_response = supabase_anon.auth.get_user(token)
        user = user_response.user

        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired token"
            )

        return user

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Could not validate user token: {str(error)}"
        )


def get_current_user_profile(current_user=Depends(get_current_user)):
    """
    Ambil profile user dari table user_profiles.
    Return dict:
    {
      auth_user,
      profile
    }
    """

    try:
        profile_response = (
            supabase_admin
            .table("user_profiles")
            .select("*")
            .eq("user_id", current_user.id)
            .single()
            .execute()
        )

        profile = profile_response.data

        if not profile:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User profile not found"
            )

        if profile.get("status") != "active":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="User account is not active"
            )

        return {
            "auth_user": current_user,
            "profile": profile
        }

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get user profile: {str(error)}"
        )


def require_roles(allowed_roles: list[str]):
    """
    Dependency untuk membatasi endpoint berdasarkan role.
    Contoh:
    Depends(require_roles(["super_admin", "admin"]))
    """

    def role_checker(user_context=Depends(get_current_user_profile)):
        profile = user_context["profile"]
        role = profile.get("role")

        if role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to access this resource"
            )

        return user_context

    return role_checker