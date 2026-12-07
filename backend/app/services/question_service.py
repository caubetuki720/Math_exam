
from io import BytesIO

from openpyxl import load_workbook

from app.repositories.resource_repository import resource_repository
from app.services.question_answer_key_service import question_answer_key_service


MAX_SCORES = {
    "multiple_choice": 0.25,
    "true_false": 1.0,
    "short_answer": 0.5,
}

COMMON_FIELDS = (
    "content",
    "grade",
    "topic",
    "type",
    "difficulty",
)

TF_SCORE = {
    0: 0.0,
    1: 0.1,
    2: 0.25,
    3: 0.5,
    4: 1.0,
}


class QuestionService:

    def __init__(self):
        self.repository = resource_repository

    @staticmethod
    def _unwrap(result):
        """
        Chuẩn hóa danh sách câu hỏi từ MindX.
        Hỗ trợ:
        - [...]
        - {"data": [...]}
        - {"data": {"data": [...]}}
        - {"data": {"items": [...]}}
        - {"items": [...]}
        - {"results": [...]}
        """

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
    def _extract_record(result):
        current = result
        for _ in range(4):
            if not isinstance(current, dict):
                return None
            if current.get("_id") or current.get("id"):
                return current
            nested = current.get("data")
            if not isinstance(nested, dict):
                return None
            current = nested
        return None

    @staticmethod
    def _parse_boolean(value, field_name):
        """
        Chuyển đổi giá trị Excel thành Boolean.
        Chấp nhận: true, True, TRUE, false, False, FALSE.
        """

        if isinstance(value, bool):
            return value

        if isinstance(value, str):
            normalized = value.strip().lower()

            if normalized == "true":
                return True

            if normalized == "false":
                return False

        raise ValueError(
            f"{field_name} phải là TRUE hoặc FALSE!"
        )

    async def get_all_questions(self):
        result = await self.repository.get_all("questions")
        rows = self._unwrap(result)

        questions = []

        for item in rows:
            if not isinstance(item, dict):
                continue

            question = dict(item)

            question_id = (
                question.get("_id")
                or question.get("id")
            )

            question.pop("_id", None)

            if question_id:
                question["id"] = str(question_id)

            questions.append(question)

        return questions

    async def get_question(self, question_id: str):
        return next(
            (
                q
                for q in await self.get_all_questions()
                if str(q.get("id")) == str(question_id)
            ),
            None
        )

    @staticmethod
    def to_public_question(question: dict):
        private_fields = {
            "created_by",
            "correct_answer",
            "accepted_answers",
            "answer_a",
            "answer_b",
            "answer_c",
            "answer_d",
            "explanation",
        }

        return {
            key: value
            for key, value in question.items()
            if key not in private_fields
        }

    async def get_public_questions(self):
        return [
            self.to_public_question(question)
            for question in await self.get_all_questions()
        ]

    async def _check_question_editable(self, question_id: str):
        exams_result = await self.repository.get_all("exams")
        exams = self._unwrap(exams_result)
        for exam in exams:
            question_ids = [str(item) for item in (exam.get("questions") or [])]
            if str(question_id) in question_ids and exam.get("status") == "published":
                raise ValueError(
                    "Không thể sửa hoặc xóa câu hỏi đã thuộc đề thi xuất bản!"
                )

        attempts = self._unwrap(
            await self.repository.get_all("attempts")
        )
        if attempts:
            exam_ids = {
                str(exam.get("_id") or exam.get("id"))
                for exam in exams
                if str(question_id) in [str(item) for item in (exam.get("questions") or [])]
            }
            if any(str(item.get("exam_id")) in exam_ids for item in attempts):
                raise ValueError(
                    "Không thể sửa hoặc xóa câu hỏi đã có lượt làm bài!"
                )

    async def update_question(
        self,
        question_id: str,
        data: dict,
        answer_data: dict | None = None
    ):
        await self._check_question_editable(question_id)
        old = await self.get_question(question_id)

        if not old:
            raise ValueError("Không tìm thấy câu hỏi!")

        merged = {
            key: value
            for key, value in old.items()
            if key != "id"
        }

        merged.update(data)

        self._validate_question(
            merged,
            validate_key=False
        )

        normalized_key = None
        existing_key = None
        answer_data = answer_data or {}

        if answer_data:
            existing_key = (
                await question_answer_key_service.get_key_by_question(
                    question_id
                )
            )

            normalized_key = {
                key: value
                for key, value in (existing_key or {}).items()
                if key not in {"_id", "question_id"}
            }

            normalized_key.update(answer_data)

            question_type = merged["type"]

            if question_type == "multiple_choice":
                answer = str(
                    normalized_key.get("correct_answer") or ""
                ).strip().upper()

                if answer not in {"A", "B", "C", "D"}:
                    raise ValueError(
                        "correct_answer phải là A, B, C hoặc D!"
                    )

                normalized_key = {
                    "correct_answer": answer
                }

            elif question_type == "true_false":
                for suffix in "abcd":
                    field = f"answer_{suffix}"

                    if (
                        field not in normalized_key
                        or not isinstance(normalized_key[field], bool)
                    ):
                        raise ValueError(
                            f"{field} phải là TRUE hoặc FALSE!"
                        )

                normalized_key = {
                    f"answer_{suffix}": normalized_key[
                        f"answer_{suffix}"
                    ]
                    for suffix in "abcd"
                }

            else:
                accepted = normalized_key.get("accepted_answers")

                if isinstance(accepted, str):
                    accepted = [
                        item.strip()
                        for item in accepted.split(";")
                        if item.strip()
                    ]

                if not isinstance(accepted, list) or not accepted:
                    raise ValueError(
                        "accepted_answers không được để trống!"
                    )

                normalized_key = {
                    "accepted_answers": accepted
                }

        if normalized_key is not None:
            if existing_key and existing_key.get("_id"):
                await question_answer_key_service.update_key(
                    existing_key["_id"],
                    normalized_key
                )
            else:
                await question_answer_key_service.create_key({
                    "question_id": question_id,
                    **normalized_key,
                    "explanation": None,
                })

        await self.repository.update(
            "questions",
            question_id,
            merged
        )

        return {
            "id": question_id,
            **merged
        }

    async def delete_question(self, question_id: str):
        await self._check_question_editable(question_id)
        old = await self.get_question(question_id)

        if not old:
            raise ValueError("Không tìm thấy câu hỏi!")

        key = await question_answer_key_service.get_key_by_question(
            question_id
        )

        if key and key.get("_id"):
            await question_answer_key_service.delete_key(
                key["_id"]
            )

        await self.repository.delete(
            "questions",
            question_id
        )

        return {
            "id": question_id,
            "message": "Xóa câu hỏi thành công!"
        }

    @staticmethod
    def _cell(row, name):
        return row.get(name)

    @classmethod
    def _validate_question(cls, q: dict, validate_key=True):

        for field in COMMON_FIELDS:
            if (
                q.get(field) is None
                or str(q[field]).strip() == ""
            ):
                raise ValueError(
                    f"Thiếu trường bắt buộc: {field}"
                )

        try:
            grade = int(q["grade"])
        except (TypeError, ValueError):
            raise ValueError(
                "grade phải là số nguyên từ 1 đến 12!"
            )

        if not 1 <= grade <= 12:
            raise ValueError(
                "grade phải nằm trong khoảng 1 đến 12!"
            )

        q["type"] = str(q["type"]).strip().lower()

        if q["type"] not in MAX_SCORES:
            raise ValueError("type không hợp lệ!")

        q["difficulty"] = str(
            q["difficulty"]
        ).strip().lower()

        if q["difficulty"] not in {
            "easy",
            "medium",
            "hard"
        }:
            raise ValueError(
                "difficulty phải là easy, medium hoặc hard!"
            )

        q["grade"] = grade
        q["content"] = str(q["content"]).strip()
        q["topic"] = str(q["topic"]).strip()

        q["max_score"] = MAX_SCORES[q["type"]]

        question_type = q["type"]

        if question_type == "multiple_choice":

            for field in (
                "option_a",
                "option_b",
                "option_c",
                "option_d"
            ):
                if not str(q.get(field) or "").strip():
                    raise ValueError(
                        f"Thiếu trường bắt buộc: {field}"
                    )

            if validate_key:
                correct_answer = str(
                    q.get("correct_answer") or ""
                ).strip().upper()

                if correct_answer not in {
                    "A",
                    "B",
                    "C",
                    "D"
                }:
                    raise ValueError(
                        "correct_answer phải là A, B, C hoặc D!"
                    )

                q["correct_answer"] = correct_answer

        elif question_type == "true_false":

            for suffix in "abcd":

                statement_field = f"statement_{suffix}"
                answer_field = f"answer_{suffix}"

                if not str(
                    q.get(statement_field) or ""
                ).strip():
                    raise ValueError(
                        f"Thiếu {statement_field}!"
                    )

                if validate_key:
                    q[answer_field] = cls._parse_boolean(
                        q.get(answer_field),
                        answer_field
                    )

        else:

            if validate_key and not q.get("accepted_answers"):
                raise ValueError(
                    "accepted_answers không được để trống!"
                )

        return q

    @staticmethod
    def _answer_key(q):

        question_type = q["type"]

        if question_type == "multiple_choice":
            return {
                "correct_answer": str(
                    q["correct_answer"]
                ).strip().upper()
            }

        if question_type == "true_false":
            return {
                f"answer_{suffix}": q[f"answer_{suffix}"]
                for suffix in "abcd"
            }

        answers = q["accepted_answers"]

        if isinstance(answers, str):
            answers = [
                item.strip()
                for item in answers.split(";")
                if item.strip()
            ]

        return {
            "accepted_answers": answers
        }

    async def import_excel(
        self,
        content: bytes,
        created_by: str
    ):

        try:
            workbook = load_workbook(
                BytesIO(content),
                data_only=True
            )

        except Exception as exc:
            raise ValueError(
                "Không đọc được file Excel. "
                "Vui lòng dùng định dạng .xlsx!"
            ) from exc

        if "Questions" not in workbook.sheetnames:
            raise ValueError(
                "File Excel phải có sheet tên Questions!"
            )

        sheet = workbook["Questions"]

        headers = [
            str(cell.value).strip()
            if cell.value is not None
            else ""
            for cell in sheet[1]
        ]

        if len(headers) != len(set(headers)):
            raise ValueError(
                "File Excel có tên cột bị trùng!"
            )

        required = set(COMMON_FIELDS)

        if not required.issubset(set(headers)):
            raise ValueError(
                "Thiếu một hoặc nhiều cột chung: "
                "content, grade, topic, type, difficulty."
            )

        imported = []
        created_ids = []

        existing = await self.get_all_questions()

        seen = {
            (
                str(q.get("content") or "").strip().casefold(),
                q.get("grade"),
                q.get("type")
            )
            for q in existing
        }

        for row_no, values in enumerate(
            sheet.iter_rows(
                min_row=2,
                values_only=True
            ),
            start=2
        ):

            row = dict(zip(headers, values))

            if all(
                value is None or str(value).strip() == ""
                for value in values
            ):
                continue

            row["explanation"] = None

            try:
                q = self._validate_question(row)

                duplicate_key = (
                    q["content"].casefold(),
                    q["grade"],
                    q["type"]
                )

                if duplicate_key in seen:
                    raise ValueError(
                        "Câu hỏi bị trùng nội dung, grade và type!"
                    )

                seen.add(duplicate_key)

                key_data = self._answer_key(q)

                question_data = {
                    key: value
                    for key, value in q.items()
                    if key not in {
                        "correct_answer",
                        "accepted_answers",
                        "answer_a",
                        "answer_b",
                        "answer_c",
                        "answer_d"
                    }
                }

                question_data["created_by"] = created_by

                result = await self.repository.create(
                    "questions",
                    question_data
                )

                created = self._extract_record(result) or {}
                qid = (
                    created.get("_id")
                    or created.get("id")
                )

                if not qid:
                    raise ValueError(
                        "MindX không trả về ID câu hỏi sau khi tạo!"
                    )

                qid = str(qid)
                created_ids.append(qid)

                await question_answer_key_service.create_key({
                    "question_id": qid,
                    **key_data,
                    "explanation": None
                })

                imported.append({
                    "id": qid,
                    "content": q["content"],
                    "type": q["type"],
                    "max_score": q["max_score"]
                })

            except Exception as exc:

                for qid in reversed(created_ids):
                    try:
                        key = (
                            await question_answer_key_service.get_key_by_question(
                                qid
                            )
                        )

                        if key and key.get("_id"):
                            await question_answer_key_service.delete_key(
                                key["_id"]
                            )

                        await self.repository.delete(
                            "questions",
                            qid
                        )

                    except Exception:
                        pass

                raise ValueError(
                    f"Lỗi tại dòng {row_no}: {exc}"
                ) from exc

        if not imported:
            raise ValueError(
                "File Excel không có dòng câu hỏi hợp lệ để nhập!"
            )

        return {
            "imported_count": len(imported),
            "questions": imported
        }


question_service = QuestionService()
