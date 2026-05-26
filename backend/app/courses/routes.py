from fastapi import APIRouter, Depends, HTTPException, status

from app.supabase_client import supabase_admin
from app.dependencies import get_current_user_profile, require_roles
from app.courses.schemas import (
    CourseCreate,
    CourseUpdate,
    CourseModuleCreate,
    CourseModuleUpdate,
    CourseLessonCreate,
    CourseLessonUpdate,
)


router = APIRouter(
    prefix="/courses",
    tags=["Courses"]
)


MANAGER_ROLES = ["super_admin", "admin", "knowledge_manager"]


@router.get("")
def get_courses(user_context=Depends(get_current_user_profile)):
    """
    Ambil list course.
    Learner hanya melihat course published.
    Manager bisa melihat semua course.
    """

    try:
        profile = user_context["profile"]
        role = profile.get("role")

        query = (
            supabase_admin
            .table("courses")
            .select("*")
            .order("created_at", desc=True)
        )

        if role == "learner":
            query = query.eq("status", "published")

        response = query.execute()

        return {
            "success": True,
            "message": "Courses retrieved successfully",
            "data": response.data
        }

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )


@router.post("")
def create_course(
    payload: CourseCreate,
    user_context=Depends(require_roles(MANAGER_ROLES))
):
    """
    Buat course baru.
    Hanya manager roles.
    """

    try:
        auth_user = user_context["auth_user"]

        insert_payload = {
            "title": payload.title,
            "description": payload.description,
            "status": payload.status,
            "created_by": auth_user.id
        }

        response = (
            supabase_admin
            .table("courses")
            .insert(insert_payload)
            .execute()
        )

        course = response.data[0] if response.data else None

        return {
            "success": True,
            "message": "Course created successfully",
            "data": course
        }

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )


@router.get("/{course_id}")
def get_course_detail(
    course_id: str,
    user_context=Depends(get_current_user_profile)
):
    """
    Ambil detail course beserta modules dan lessons.
    """

    try:
        profile = user_context["profile"]
        role = profile.get("role")

        response = (
            supabase_admin
            .table("courses")
            .select(
                """
                *,
                course_modules (
                    *,
                    course_lessons (*)
                )
                """
            )
            .eq("id", course_id)
            .single()
            .execute()
        )

        course = response.data

        if not course:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Course not found"
            )

        if role == "learner" and course.get("status") != "published":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to view this course"
            )

        modules = course.get("course_modules") or []
        modules = sorted(modules, key=lambda item: item.get("sort_order") or 0)

        for module in modules:
            lessons = module.get("course_lessons") or []
            module["course_lessons"] = sorted(
                lessons,
                key=lambda item: item.get("sort_order") or 0
            )

        course["course_modules"] = modules

        return {
            "success": True,
            "message": "Course retrieved successfully",
            "data": course
        }

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )


@router.patch("/{course_id}")
def update_course(
    course_id: str,
    payload: CourseUpdate,
    user_context=Depends(require_roles(MANAGER_ROLES))
):
    """
    Update course.
    Hanya manager roles.
    """

    try:
        update_payload = payload.model_dump(exclude_unset=True)

        if not update_payload:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No fields to update"
            )

        response = (
            supabase_admin
            .table("courses")
            .update(update_payload)
            .eq("id", course_id)
            .execute()
        )

        return {
            "success": True,
            "message": "Course updated successfully",
            "data": response.data[0] if response.data else None
        }

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )


@router.delete("/{course_id}")
def delete_course(
    course_id: str,
    user_context=Depends(require_roles(MANAGER_ROLES))
):
    """
    Delete course.
    Karena modules dan lessons on delete cascade,
    semua child data ikut terhapus.
    """

    try:
        response = (
            supabase_admin
            .table("courses")
            .delete()
            .eq("id", course_id)
            .execute()
        )

        return {
            "success": True,
            "message": "Course deleted successfully",
            "data": response.data
        }

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )


@router.get("/{course_id}/modules")
def get_course_modules(
    course_id: str,
    user_context=Depends(get_current_user_profile)
):
    """
    Ambil modules dari course.
    """

    try:
        response = (
            supabase_admin
            .table("course_modules")
            .select("*")
            .eq("course_id", course_id)
            .order("sort_order", desc=False)
            .execute()
        )

        return {
            "success": True,
            "message": "Course modules retrieved successfully",
            "data": response.data
        }

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )


@router.post("/{course_id}/modules")
def create_course_module(
    course_id: str,
    payload: CourseModuleCreate,
    user_context=Depends(require_roles(MANAGER_ROLES))
):
    """
    Buat module baru dalam course.
    """

    try:
        insert_payload = {
            "course_id": course_id,
            "title": payload.title,
            "description": payload.description,
            "sort_order": payload.sort_order
        }

        response = (
            supabase_admin
            .table("course_modules")
            .insert(insert_payload)
            .execute()
        )

        return {
            "success": True,
            "message": "Course module created successfully",
            "data": response.data[0] if response.data else None
        }

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )


@router.patch("/modules/{module_id}")
def update_course_module(
    module_id: str,
    payload: CourseModuleUpdate,
    user_context=Depends(require_roles(MANAGER_ROLES))
):
    """
    Update module.
    """

    try:
        update_payload = payload.model_dump(exclude_unset=True)

        if not update_payload:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No fields to update"
            )

        response = (
            supabase_admin
            .table("course_modules")
            .update(update_payload)
            .eq("id", module_id)
            .execute()
        )

        return {
            "success": True,
            "message": "Course module updated successfully",
            "data": response.data[0] if response.data else None
        }

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )


@router.delete("/modules/{module_id}")
def delete_course_module(
    module_id: str,
    user_context=Depends(require_roles(MANAGER_ROLES))
):
    """
    Delete module.
    Lessons di dalamnya ikut terhapus karena cascade.
    """

    try:
        response = (
            supabase_admin
            .table("course_modules")
            .delete()
            .eq("id", module_id)
            .execute()
        )

        return {
            "success": True,
            "message": "Course module deleted successfully",
            "data": response.data
        }

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )


@router.get("/modules/{module_id}/lessons")
def get_course_lessons(
    module_id: str,
    user_context=Depends(get_current_user_profile)
):
    """
    Ambil lessons dari module.
    """

    try:
        response = (
            supabase_admin
            .table("course_lessons")
            .select("*")
            .eq("module_id", module_id)
            .order("sort_order", desc=False)
            .execute()
        )

        return {
            "success": True,
            "message": "Course lessons retrieved successfully",
            "data": response.data
        }

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )


@router.post("/modules/{module_id}/lessons")
def create_course_lesson(
    module_id: str,
    payload: CourseLessonCreate,
    user_context=Depends(require_roles(MANAGER_ROLES))
):
    """
    Buat lesson baru dalam module.
    Lesson bisa attach document_id dari table documents.
    """

    try:
        insert_payload = {
            "module_id": module_id,
            "title": payload.title,
            "content": payload.content,
            "document_id": payload.document_id,
            "sort_order": payload.sort_order
        }

        response = (
            supabase_admin
            .table("course_lessons")
            .insert(insert_payload)
            .execute()
        )

        return {
            "success": True,
            "message": "Course lesson created successfully",
            "data": response.data[0] if response.data else None
        }

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )


@router.patch("/lessons/{lesson_id}")
def update_course_lesson(
    lesson_id: str,
    payload: CourseLessonUpdate,
    user_context=Depends(require_roles(MANAGER_ROLES))
):
    """
    Update lesson.
    """

    try:
        update_payload = payload.model_dump(exclude_unset=True)

        if not update_payload:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No fields to update"
            )

        response = (
            supabase_admin
            .table("course_lessons")
            .update(update_payload)
            .eq("id", lesson_id)
            .execute()
        )

        return {
            "success": True,
            "message": "Course lesson updated successfully",
            "data": response.data[0] if response.data else None
        }

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )


@router.delete("/lessons/{lesson_id}")
def delete_course_lesson(
    lesson_id: str,
    user_context=Depends(require_roles(MANAGER_ROLES))
):
    """
    Delete lesson.
    """

    try:
        response = (
            supabase_admin
            .table("course_lessons")
            .delete()
            .eq("id", lesson_id)
            .execute()
        )

        return {
            "success": True,
            "message": "Course lesson deleted successfully",
            "data": response.data
        }

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )