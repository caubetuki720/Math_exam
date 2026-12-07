
import random
from collections import Counter
from datetime import datetime, timezone

from fastapi import HTTPException

from app.repositories.resource_repository import resource_repository
from app.services.question_service import question_service


class ExamService:

    def __init__(self):
        self.repository = resource_repository

    # =========================================================
    # HELPER METHODS
    # =========================================================

    @staticmethod
    def _get_records(result):
        """Chuẩn hóa dữ liệu trả về từ MindX thành danh sách."""

        if isinstance(result, list):
            return result

        if not isinstance(result, dict):
            return []

        data = result.get("data", result)

        if isinstance(data, list):
            return data

        if isinstance(data, dict):
            for key in ("data", "items", "results"):
                records = data.get(key)

                if isinstance(records, list):
                    return records

        return []

    @staticmethod
    def _id(record):
        if not isinstance(record, dict):
            return None

        return record.get("_id") or record.get("id")

    @staticmethod
    def _normalize_question_type(question):
        raw_type = (
            question.get("type")
            or question.get("question_type")
            or ""
        )

        value = str(raw_type).strip().lower()

        aliases = {
            "multiple_choice": "multiple_choice",
            "multiple-choice": "multiple_choice",
            "trac_nghiem": "multiple_choice",
            "trắc nghiệm": "multiple_choice",

            "true_false": "true_false",
            "true-false": "true_false",
            "dung_sai": "true_false",
            "đúng sai": "true_false",

            "short_answer": "short_answer",
            "short-answer": "short_answer",
            "shortanswer": "short_answer",
            "tra_loi_ngan": "short_answer",
            "trả lời ngắn": "short_answer",
        }

        return aliases.get(value, value)

    async def _all(self, resource):
        """Lấy dữ liệu từ nguồn tương ứng."""

        if resource == "questions":
            return await question_service.get_all_questions()

        result = await self.repository.get_all(resource)

        return self._get_records(result)

    async def _get_by_id(self, resource, record_id):
        records = await self._all(resource)

        for record in records:
            if str(self._id(record)) == str(record_id):
                return record

        return None

    @staticmethod
    def _created_record(result):
        if not isinstance(result, dict):
            return None
        data = result.get("data", result)
        if isinstance(data, dict):
            nested = data.get("data", data)
            if isinstance(nested, dict):
                return nested
        return None

    async def _sync_exam_questions(self, exam_id, question_ids):
        """
        Đồng bộ quan hệ exam_questions với exams.questions.
        Điểm từng câu được chia đều để tổng điểm đề luôn bằng 10.
        """
        ids = [str(item) for item in question_ids]
        if not ids:
            raise HTTPException(
                status_code=400,
                detail="Đề thi phải có ít nhất một câu hỏi!"
            )
        if len(ids) != len(set(ids)):
            raise HTTPException(
                status_code=400,
                detail="Đề thi không được chứa câu hỏi trùng lặp!"
            )

        existing = [
            row for row in await self._all("exam_questions")
            if str(row.get("exam_id")) == str(exam_id)
        ]
        existing_map = {
            str(row.get("question_id")): row for row in existing
        }

        base_score = round(10.0 / len(ids), 6)
        rows_to_write = []
        allocated = 0.0
        for index, question_id in enumerate(ids):
            score = (
                round(10.0 - allocated, 6)
                if index == len(ids) - 1
                else base_score
            )
            allocated = round(allocated + score, 6)
            rows_to_write.append({
                "exam_id": str(exam_id),
                "question_id": question_id,
                "score": score,
                "order_index": index,
            })

        created_ids = []
        try:
            for row_data in rows_to_write:
                old = existing_map.get(row_data["question_id"])
                if old:
                    row_id = self._id(old)
                    if not row_id:
                        raise HTTPException(
                            status_code=500,
                            detail="Quan hệ câu hỏi của đề thi thiếu ID!"
                        )
                    await self.repository.update(
                        "exam_questions", row_id, row_data
                    )
                else:
                    result = await self.repository.create(
                        "exam_questions", row_data
                    )
                    created = self._created_record(result)
                    created_id = self._id(created) if created else ""
                    if not created_id:
                        raise HTTPException(
                            status_code=500,
                            detail="Không thể tạo liên kết câu hỏi cho đề thi!"
                        )
                    created_ids.append(created_id)

            keep_ids = set(ids)
            for row in existing:
                if str(row.get("question_id")) not in keep_ids:
                    row_id = self._id(row)
                    if row_id:
                        await self.repository.delete(
                            "exam_questions", row_id
                        )
        except Exception:
            for created_id in reversed(created_ids):
                try:
                    await self.repository.delete(
                        "exam_questions", created_id
                    )
                except Exception:
                    pass
            raise

        return rows_to_write

    async def get_exam_question_rows(self, exam_id):
        exam = await self.get_exam(exam_id)
        rows = [
            row for row in await self._all("exam_questions")
            if str(row.get("exam_id")) == str(exam_id)
        ]
        if not rows:
            question_ids = exam.get("questions", []) or []
            if question_ids:
                rows = await self._sync_exam_questions(
                    exam_id,
                    question_ids
                )
        rows.sort(key=lambda row: int(row.get("order_index", 0)))
        return rows

    async def _check_exam_permission(
        self,
        exam,
        user_id,
        is_admin=False
    ):
        """Kiểm tra quyền quản lý đề thi."""

        if is_admin:
            return

        creator_id = str(exam.get("created_by", ""))
        
        if creator_id != str(user_id):
            raise HTTPException(
                status_code=403,
                detail="Bạn không có quyền quản lý đề thi này!"
            )

    # =========================================================
    # GET EXAMS
    # =========================================================

    async def get_all_exams(self):
        return await self._all("exams")

    async def get_exams(self, user_id, role):
        exams = await self._all("exams")

        if role == "admin":
            return exams

        if role == "teacher":
            return [
                exam for exam in exams
                if str(exam.get("created_by")) == str(user_id)
            ]

        return [
            exam for exam in exams
            if exam.get("status") == "published"
        ]

    async def get_exam(self, exam_id):
        exam = await self._get_by_id("exams", exam_id)

        if not exam:
            raise HTTPException(
                status_code=404,
                detail="Không tìm thấy đề thi!"
            )

        return exam

    async def get_exam_detail(
        self,
        exam_id,
        user_id,
        role=None,
        is_admin=False
    ):
        exam = await self.get_exam(exam_id)

        if role == "student":
            if exam.get("status") != "published":
                raise HTTPException(
                    status_code=403,
                    detail="Đề thi này chưa được xuất bản!"
                )
        elif role in ("teacher", "admin") or is_admin:
            await self._check_exam_permission(
                exam,
                user_id,
                is_admin=is_admin
            )

        question_ids = exam.get("questions", []) or []
        if question_ids:
            existing_exam_questions = [
                row for row in await self._all("exam_questions")
                if str(row.get("exam_id")) == str(self._id(exam))
            ]
            if not existing_exam_questions:
                await self._sync_exam_questions(
                    self._id(exam),
                    question_ids
                )

        all_questions = await self._all("questions")

        question_map = {
            str(self._id(question)): question
            for question in all_questions
            if isinstance(question, dict)
        }

        relation_rows = [
            row for row in await self._all("exam_questions")
            if str(row.get("exam_id")) == str(self._id(exam))
        ]
        relation_map = {
            str(row.get("question_id")): row
            for row in relation_rows
        }

        exam_questions = []
        for index, question_id in enumerate(question_ids):
            question = question_map.get(str(question_id))
            if not question:
                continue

            relation = relation_map.get(str(question_id), {})
            visible_question = (
                question_service.to_public_question(question)
                if role == "student"
                else question
            )
            exam_questions.append({
                "question_id": str(question_id),
                "order_index": relation.get("order_index", index),
                "score": relation.get(
                    "score",
                    round(10.0 / len(question_ids), 6)
                    if question_ids else 0
                ),
                "question": visible_question,
            })

        result = dict(exam)
        result["questions"] = exam_questions
        result["question_count"] = len(exam_questions)

        return result

    # =========================================================
    # CREATE EXAM
    # =========================================================

    async def create_exam(self, payload, current_user):
        """Tạo đề thi tự động từ ngân hàng câu hỏi."""

        all_questions = await self._all("questions")

        print("\n========== EXAM DEBUG ==========")
        print("Tổng câu hỏi:", len(all_questions))
        print("Payload grade:", payload.grade)

        print(
            "Phân bố type:",
            Counter(
                self._normalize_question_type(question)
                for question in all_questions
                if isinstance(question, dict)
            )
        )

        print("================================\n")

        if not all_questions:
            raise HTTPException(
                status_code=400,
                detail="Ngân hàng câu hỏi hiện chưa có dữ liệu!"
            )

        question_counts = (
            getattr(payload, "question_counts", None) or {}
        )

        if not question_counts:
            question_counts = {
                "multiple_choice": getattr(
                    payload,
                    "multiple_choice_count",
                    0
                ),
                "true_false": getattr(
                    payload,
                    "true_false_count",
                    0
                ),
                "short_answer": getattr(
                    payload,
                    "short_answer_count",
                    0
                ),
            }

        topics = getattr(payload, "topics", None) or []
        difficulties = (
            getattr(payload, "difficulties", None) or []
        )

        selected_questions = []

        for question_type in (
            "multiple_choice",
            "true_false",
            "short_answer"
        ):
            required_count = int(
                question_counts.get(question_type, 0) or 0
            )

            if required_count <= 0:
                continue

            candidates = []

            for question in all_questions:
                if not isinstance(question, dict):
                    continue

                actual_type = self._normalize_question_type(
                    question
                )

                if actual_type != question_type:
                    continue

                try:
                    question_grade = int(
                        question.get("grade", 0)
                    )
                    requested_grade = int(payload.grade)
                except (TypeError, ValueError):
                    continue

                if question_grade != requested_grade:
                    continue

                if topics:
                    question_topic = str(
                        question.get("topic", "")
                    ).strip()

                    normalized_topics = [
                        str(topic).strip()
                        for topic in topics
                    ]

                    if question_topic not in normalized_topics:
                        continue

                if difficulties:
                    question_difficulty = str(
                        question.get("difficulty", "")
                    ).strip().lower()

                    normalized_difficulties = [
                        str(item).strip().lower()
                        for item in difficulties
                    ]

                    if (
                        question_difficulty
                        not in normalized_difficulties
                    ):
                        continue

                candidates.append(question)

            print(
                f"[EXAM DEBUG] {question_type}: "
                f"cần {required_count}, có {len(candidates)}"
            )

            if len(candidates) < required_count:
                raise HTTPException(
                    status_code=400,
                    detail=(
                        f"Không đủ câu hỏi loại {question_type}. "
                        f"Cần {required_count}, "
                        f"hiện có {len(candidates)}."
                    )
                )

            selected_questions.extend(
                random.sample(candidates, required_count)
            )

        if not selected_questions:
            raise HTTPException(
                status_code=400,
                detail="Bạn chưa chọn số lượng câu hỏi cho đề thi!"
            )

        creator_id = (
            current_user
            if isinstance(current_user, str)
            else self._id(current_user)
            or current_user.get("id")
        )

        exam_data = {
            "title": payload.title,
            "description": (
                getattr(payload, "description", "") or ""
            ),
            "grade": int(payload.grade),
            "duration": int(payload.duration),
            "questions": [
                self._id(question)
                for question in selected_questions
            ],
            "question_count": len(selected_questions),
            "total_score": 10,
            "status": "draft",
            "created_by": creator_id,
            "created_at": datetime.now(
                timezone.utc
            ).isoformat(),
        }

        result = await self.repository.create(
            "exams",
            exam_data
        )
        created_exam = self._created_record(result)
        exam_id = self._id(created_exam) if created_exam else ""

        if not exam_id:
            raise HTTPException(
                status_code=500,
                detail="MindX không trả về ID đề thi hợp lệ!"
            )

        try:
            await self._sync_exam_questions(
                exam_id,
                exam_data["questions"]
            )
        except Exception:
            try:
                await self.repository.delete("exams", exam_id)
            except Exception:
                pass
            raise

        return created_exam

    # =========================================================
    # UPDATE EXAM
    # =========================================================

    async def update_exam(
        self,
        exam_id,
        payload,
        user_id,
        is_admin=False
    ):
        exam = await self.get_exam(exam_id)

        await self._check_exam_permission(
            exam,
            user_id,
            is_admin
        )

        if exam.get("status") == "published":
            raise HTTPException(
                status_code=400,
                detail="Không thể chỉnh sửa đề thi đã xuất bản!"
            )

        update_data = payload.model_dump(exclude_unset=True)

        result = await self.repository.update(
            "exams",
            exam_id,
            update_data
        )

        return result

    # =========================================================
    # ADD QUESTION
    # =========================================================

    async def add_question(
        self,
        exam_id,
        question_id,
        user_id,
        is_admin=False
    ):
        exam = await self.get_exam(exam_id)

        await self._check_exam_permission(
            exam,
            user_id,
            is_admin
        )

        if exam.get("status") == "published":
            raise HTTPException(
                status_code=400,
                detail="Không thể chỉnh sửa đề thi đã xuất bản!"
            )

        question = await self._get_by_id(
            "questions",
            question_id
        )

        if not question:
            raise HTTPException(
                status_code=404,
                detail="Không tìm thấy câu hỏi!"
            )

        if int(question.get("grade", 0)) != int(exam.get("grade", 0)):
            raise HTTPException(
                status_code=400,
                detail="Khối lớp của câu hỏi không khớp với đề thi!"
            )

        questions = [
            str(item)
            for item in (exam.get("questions", []) or [])
        ]

        if str(question_id) in questions:
            raise HTTPException(
                status_code=400,
                detail="Câu hỏi đã có trong đề thi!"
            )

        questions.append(str(question_id))

        await self.repository.update(
            "exams",
            exam_id,
            {
                "questions": questions,
                "question_count": len(questions)
            }
        )
        await self._sync_exam_questions(exam_id, questions)
        return await self.get_exam_detail(
            exam_id, user_id, role="admin" if is_admin else "teacher",
            is_admin=is_admin
        )

    # =========================================================
    # REMOVE QUESTION
    # =========================================================

    async def remove_question(
        self,
        exam_id,
        question_id,
        user_id,
        is_admin=False
    ):
        exam = await self.get_exam(exam_id)

        await self._check_exam_permission(
            exam,
            user_id,
            is_admin
        )

        if exam.get("status") == "published":
            raise HTTPException(
                status_code=400,
                detail="Không thể chỉnh sửa đề thi đã xuất bản!"
            )

        questions = [
            str(item)
            for item in (exam.get("questions", []) or [])
        ]

        questions = [
            item
            for item in questions
            if item != str(question_id)
        ]

        if len(questions) == 0:
            raise HTTPException(
                status_code=400,
                detail="Đề thi phải có ít nhất một câu hỏi!"
            )

        await self.repository.update(
            "exams",
            exam_id,
            {
                "questions": questions,
                "question_count": len(questions)
            }
        )
        await self._sync_exam_questions(exam_id, questions)
        return await self.get_exam_detail(
            exam_id, user_id, role="admin" if is_admin else "teacher",
            is_admin=is_admin
        )

    # =========================================================
    # REORDER QUESTIONS
    # =========================================================

    async def reorder_questions(
        self,
        exam_id,
        question_ids,
        user_id,
        is_admin=False
    ):
        exam = await self.get_exam(exam_id)

        await self._check_exam_permission(
            exam,
            user_id,
            is_admin
        )

        if exam.get("status") == "published":
            raise HTTPException(
                status_code=400,
                detail="Không thể sắp xếp đề thi đã xuất bản!"
            )

        current_questions = [
            str(item)
            for item in (exam.get("questions", []) or [])
        ]

        new_questions = [
            str(item)
            for item in question_ids
        ]

        if len(current_questions) != len(new_questions):
            raise HTTPException(
                status_code=400,
                detail="Danh sách câu hỏi không hợp lệ!"
            )

        if set(current_questions) != set(new_questions):
            raise HTTPException(
                status_code=400,
                detail="Danh sách câu hỏi không khớp với đề thi!"
            )

        await self.repository.update(
            "exams",
            exam_id,
            {
                "questions": new_questions,
                "question_count": len(new_questions)
            }
        )
        await self._sync_exam_questions(exam_id, new_questions)
        return await self.get_exam_detail(
            exam_id, user_id, role="admin" if is_admin else "teacher",
            is_admin=is_admin
        )

    # =========================================================
    # PUBLISH EXAM
    # =========================================================

    async def publish_exam(
        self,
        exam_id,
        user_id,
        is_admin=False
    ):
        exam = await self.get_exam(exam_id)

        await self._check_exam_permission(
            exam,
            user_id,
            is_admin
        )

        if exam.get("status") == "published":
            raise HTTPException(
                status_code=400,
                detail="Đề thi đã được xuất bản trước đó!"
            )

        questions = exam.get("questions", []) or []

        if not questions:
            raise HTTPException(
                status_code=400,
                detail="Không thể xuất bản đề thi chưa có câu hỏi!"
            )

        available = {
            str(self._id(item))
            for item in await self._all("questions")
            if isinstance(item, dict)
        }
        missing = [str(item) for item in questions if str(item) not in available]
        if missing:
            raise HTTPException(
                status_code=400,
                detail="Đề thi có câu hỏi không còn tồn tại. Vui lòng kiểm tra lại!"
            )

        await self._sync_exam_questions(exam_id, questions)

        return await self.repository.update(
            "exams",
            exam_id,
            {
                "status": "published",
                "published_at": datetime.now(
                    timezone.utc
                ).isoformat()
            }
        )

    # =========================================================
    # DELETE EXAM
    # =========================================================

    async def delete_exam(
        self,
        exam_id,
        user_id,
        is_admin=False
    ):
        exam = await self.get_exam(exam_id)

        await self._check_exam_permission(
            exam,
            user_id,
            is_admin
        )

        if exam.get("status") == "published":
            raise HTTPException(
                status_code=400,
                detail="Không thể xóa đề thi đã xuất bản!"
            )

        return await self.repository.delete(
            "exams",
            exam_id
        )


exam_service = ExamService()
