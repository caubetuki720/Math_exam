
from fastapi import (
    APIRouter,
    Depends,
    File,
    HTTPException,
    UploadFile
)

from app.core.permissions import (
    get_current_user,
    teacher_required
)

from app.schemas.question import QuestionUpdate

from app.services.question_service import question_service

from app.services.question_answer_key_service import (
    question_answer_key_service
)


router = APIRouter(
    prefix="/questions",
    tags=["Questions"]
)


# -------------------------
# DANH SÁCH CÂU HỎI
# -------------------------

@router.get("/")
async def list_questions(
    current_user: dict = Depends(get_current_user)
):
    if current_user["role"] in ("admin", "teacher"):
        data = await question_service.get_all_questions()
    else:
        data = await question_service.get_public_questions()

    return {
        "message": "Lấy danh sách câu hỏi thành công!",
        "data": data
    }


# -------------------------
# CHI TIẾT CÂU HỎI
# -------------------------

@router.get("/{question_id}")
async def get_question(
    question_id: str,
    current_user: dict = Depends(get_current_user)
):
    question = await question_service.get_question(question_id)

    if not question:
        raise HTTPException(
            status_code=404,
            detail="Không tìm thấy câu hỏi!"
        )

    if current_user["role"] == "student":
        question = question_service.to_public_question(question)

    return {
        "message": "Lấy câu hỏi thành công!",
        "data": question
    }


# -------------------------
# IMPORT EXCEL
# -------------------------

@router.post("/import-excel")
async def import_questions(
    file: UploadFile = File(...),
    current_user: dict = Depends(teacher_required)
):
    filename = file.filename or ""

    if not filename.lower().endswith(".xlsx"):
        raise HTTPException(
            status_code=400,
            detail="Chỉ chấp nhận file .xlsx!"
        )

    try:
        content = await file.read()

        if not content:
            raise HTTPException(
                status_code=400,
                detail="File Excel đang trống!"
            )

        result = await question_service.import_excel(
            content,
            current_user["id"]
        )

        return {
            "message": "Nhập câu hỏi từ Excel thành công!",
            "data": result
        }

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc)
        )


# -------------------------
# CẬP NHẬT CÂU HỎI
# -------------------------

@router.put("/{question_id}")
async def update_question(
    question_id: str,
    payload: QuestionUpdate,
    current_user: dict = Depends(teacher_required)
):
    data = payload.model_dump(exclude_unset=True)

    if not data:
        raise HTTPException(
            status_code=400,
            detail="Không có dữ liệu cần cập nhật!"
        )

    answer_fields = {
        "correct_answer",
        "answer_a",
        "answer_b",
        "answer_c",
        "answer_d",
        "accepted_answers"
    }

    answer_data = {
        key: data.pop(key)
        for key in list(data)
        if key in answer_fields
    }

    try:
        updated = await question_service.update_question(
            question_id,
            data,
            answer_data=answer_data
        )

        return {
            "message": "Cập nhật câu hỏi thành công!",
            "data": updated
        }

    except ValueError as exc:
        code = (
            404
            if str(exc) == "Không tìm thấy câu hỏi!"
            else 400
        )

        raise HTTPException(
            status_code=code,
            detail=str(exc)
        )


# -------------------------
# XÓA CÂU HỎI
# -------------------------

@router.delete("/{question_id}")
async def delete_question(
    question_id: str,
    current_user: dict = Depends(teacher_required)
):
    try:
        return await question_service.delete_question(question_id)

    except ValueError as exc:
        code = (
            404
            if str(exc) == "Không tìm thấy câu hỏi!"
            else 400
        )
        raise HTTPException(
            status_code=code,
            detail=str(exc)
        )


# -------------------------
# LẤY ĐÁP ÁN CÂU HỎI
# -------------------------

@router.get("/{question_id}/answer-key")
async def get_answer_key(
    question_id: str,
    current_user: dict = Depends(teacher_required)
):
    key = await question_answer_key_service.get_key_by_question(
        question_id
    )

    if not key:
        raise HTTPException(
            status_code=404,
            detail="Không tìm thấy đáp án!"
        )

    return {
        "message": "Lấy đáp án thành công!",
        "data": {
            "id": key.get("_id"),
            **{
                k: v
                for k, v in key.items()
                if k not in {"_id", "question_id"}
            }
        }
    }
