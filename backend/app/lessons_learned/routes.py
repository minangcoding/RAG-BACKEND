from fastapi import APIRouter, Depends, HTTPException, status
from typing import Optional

from app.supabase_client import supabase_admin
from app.dependencies import get_current_user_profile, require_roles
from app.lessons_learned.schemas import LessonLearnedCreate, LessonLearnedUpdate


router = APIRouter(
    prefix="/lessons-learned",
    tags=["Lessons Learned"]
)


MANAGER_ROLES = ["super_admin", "admin", "knowledge_manager"]
ALL_ROLES = ["super_admin", "admin", "knowledge_manager", "learner"]


@router.get("")
def get_lessons_learned(
    status_filter: Optional[str] = None,
    user_context=Depends(get_current_user_profile)
):
    """
    Ambil list lessons learned.
    Learner hanya melihat approved.
    Admin/manager bisa melihat semua atau filter by status.
    """

    try:
        profile = user_context["profile"]
        role = profile.get("role")

        query = (
            supabase_admin
            .table("lessons_learned")
            .select("*")
            .order("created_at", desc=True)
        )

        if role == "learner":
            query = query.eq("status", "approved")
        elif status_filter:
            query = query.eq("status", status_filter)

        response = query.execute()

        return {
            "success": True,
            "message": "Lessons learned retrieved successfully",
            "data": response.data
        }

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )


@router.post("")
def create_lesson_learned(
    payload: LessonLearnedCreate,
    user_context=Depends(get_current_user_profile)
):
    """
    Buat lesson learned baru.
    Semua user aktif boleh membuat lesson.
    Default status = draft.
    """

    try:
        auth_user = user_context["auth_user"]

        insert_payload = {
            "title": payload.title,
            "event_name": payload.event_name,
            "problem": payload.problem,
            "what_worked": payload.what_worked,
            "what_failed": payload.what_failed,
            "root_cause": payload.root_cause,
            "recommendation": payload.recommendation,
            "tags": payload.tags or [],
            "status": "draft",
            "created_by": auth_user.id
        }

        response = (
            supabase_admin
            .table("lessons_learned")
            .insert(insert_payload)
            .execute()
        )

        lesson = response.data[0] if response.data else None

        return {
            "success": True,
            "message": "Lesson learned created successfully",
            "data": lesson
        }

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )


@router.get("/{lesson_id}")
def get_lesson_learned_detail(
    lesson_id: str,
    user_context=Depends(get_current_user_profile)
):
    """
    Ambil detail lesson learned.
    Learner hanya boleh lihat yang approved atau miliknya sendiri.
    """

    try:
        auth_user = user_context["auth_user"]
        profile = user_context["profile"]
        role = profile.get("role")

        response = (
            supabase_admin
            .table("lessons_learned")
            .select("*")
            .eq("id", lesson_id)
            .single()
            .execute()
        )

        lesson = response.data

        if not lesson:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Lesson learned not found"
            )

        if role == "learner":
            is_owner = lesson.get("created_by") == auth_user.id
            is_approved = lesson.get("status") == "approved"

            if not is_owner and not is_approved:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="You do not have permission to view this lesson"
                )

        return {
            "success": True,
            "message": "Lesson learned retrieved successfully",
            "data": lesson
        }

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )


@router.patch("/{lesson_id}")
def update_lesson_learned(
    lesson_id: str,
    payload: LessonLearnedUpdate,
    user_context=Depends(get_current_user_profile)
):
    """
    Edit lesson learned.
    Admin/manager bisa edit semua.
    Learner hanya bisa edit lesson miliknya yang masih draft/rejected.
    """

    try:
        auth_user = user_context["auth_user"]
        profile = user_context["profile"]
        role = profile.get("role")

        lesson_response = (
            supabase_admin
            .table("lessons_learned")
            .select("*")
            .eq("id", lesson_id)
            .single()
            .execute()
        )

        lesson = lesson_response.data

        if not lesson:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Lesson learned not found"
            )

        if role not in MANAGER_ROLES:
            is_owner = lesson.get("created_by") == auth_user.id
            editable_status = lesson.get("status") in ["draft", "rejected"]

            if not is_owner or not editable_status:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="You do not have permission to edit this lesson"
                )

        update_payload = payload.model_dump(exclude_unset=True)

        if not update_payload:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No fields to update"
            )

        response = (
            supabase_admin
            .table("lessons_learned")
            .update(update_payload)
            .eq("id", lesson_id)
            .execute()
        )

        updated_lesson = response.data[0] if response.data else None

        return {
            "success": True,
            "message": "Lesson learned updated successfully",
            "data": updated_lesson
        }

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )


@router.delete("/{lesson_id}")
def delete_lesson_learned(
    lesson_id: str,
    user_context=Depends(require_roles(MANAGER_ROLES))
):
    """
    Delete lesson learned.
    Hanya manager roles.
    """

    try:
        response = (
            supabase_admin
            .table("lessons_learned")
            .delete()
            .eq("id", lesson_id)
            .execute()
        )

        return {
            "success": True,
            "message": "Lesson learned deleted successfully",
            "data": response.data
        }

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )


@router.post("/{lesson_id}/submit")
def submit_lesson_learned(
    lesson_id: str,
    user_context=Depends(get_current_user_profile)
):
    """
    Submit lesson learned untuk direview.
    Owner atau manager bisa submit.
    """

    try:
        auth_user = user_context["auth_user"]
        profile = user_context["profile"]
        role = profile.get("role")

        lesson_response = (
            supabase_admin
            .table("lessons_learned")
            .select("*")
            .eq("id", lesson_id)
            .single()
            .execute()
        )

        lesson = lesson_response.data

        if not lesson:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Lesson learned not found"
            )

        if role not in MANAGER_ROLES and lesson.get("created_by") != auth_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to submit this lesson"
            )

        response = (
            supabase_admin
            .table("lessons_learned")
            .update({"status": "submitted"})
            .eq("id", lesson_id)
            .execute()
        )

        return {
            "success": True,
            "message": "Lesson learned submitted successfully",
            "data": response.data[0] if response.data else None
        }

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )


@router.post("/{lesson_id}/approve")
def approve_lesson_learned(
    lesson_id: str,
    user_context=Depends(require_roles(MANAGER_ROLES))
):
    """
    Approve lesson learned.
    Hanya super_admin/admin/knowledge_manager.
    """

    try:
        auth_user = user_context["auth_user"]

        response = (
            supabase_admin
            .table("lessons_learned")
            .update({
                "status": "approved",
                "reviewed_by": auth_user.id
            })
            .eq("id", lesson_id)
            .execute()
        )

        return {
            "success": True,
            "message": "Lesson learned approved successfully",
            "data": response.data[0] if response.data else None
        }

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )


@router.post("/{lesson_id}/reject")
def reject_lesson_learned(
    lesson_id: str,
    user_context=Depends(require_roles(MANAGER_ROLES))
):
    """
    Reject lesson learned.
    Hanya super_admin/admin/knowledge_manager.
    """

    try:
        auth_user = user_context["auth_user"]

        response = (
            supabase_admin
            .table("lessons_learned")
            .update({
                "status": "rejected",
                "reviewed_by": auth_user.id
            })
            .eq("id", lesson_id)
            .execute()
        )

        return {
            "success": True,
            "message": "Lesson learned rejected successfully",
            "data": response.data[0] if response.data else None
        }

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )