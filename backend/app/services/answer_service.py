
import ast
import operator
from fractions import Fraction

from fastapi import HTTPException

from app.repositories.resource_repository import resource_repository
from app.services.question_answer_key_service import question_answer_key_service
from app.services.exam_service import exam_service


class AnswerService:

    TF_SCORE = {
        0: 0.0,
        1: 0.1,
        2: 0.25,
        3: 0.5,
        4: 1.0,
    }

    OPERATORS = {
        ast.Add: operator.add,
        ast.Sub: operator.sub,
        ast.Mult: operator.mul,
        ast.Div: operator.truediv,
        ast.Pow: operator.pow,
    }

    def __init__(self):
        self.repository = resource_repository

    def _records(self, result):
        if isinstance(result, list):
            return result

        if not isinstance(result, dict):
            return []

        data = result.get("data", result)

        if isinstance(data, list):
            return data

        if isinstance(data, dict):
            nested = data.get("data", data.get("items"))

            if isinstance(nested, list):
                return nested

            if isinstance(nested, dict):
                return [nested]

        return []

    def _record(self, result):
        if not isinstance(result, dict):
            return None

        data = result.get("data", result)

        if isinstance(data, dict):
            nested = data.get("data", data)

            if isinstance(nested, dict):
                return nested

        return None

    def _id(self, item):
        return str(item.get("_id") or item.get("id") or "")

    async def _all(self, resource):
        result = await self.repository.get_all(resource)
        return self._records(result)

    async def _create(self, resource, data):
        result = await self.repository.create(resource, data)
        record = self._record(result)

        if record and self._id(record):
            return record

        raise HTTPException(
            status_code=500,
            detail="Không thể lưu dữ liệu!"
        )

    async def _update(self, resource, record_id, data):
        return await self.repository.update(
            resource,
            record_id,
            data
        )

    @classmethod
    def _calculate_expression(cls, node):
        if isinstance(node, ast.Expression):
            return cls._calculate_expression(node.body)

        if isinstance(node, ast.Constant):
            if isinstance(node.value, bool):
                raise ValueError("Giá trị không hợp lệ!")

            if isinstance(node.value, (int, float)):
                return Fraction(str(node.value))

        if isinstance(node, ast.UnaryOp):
            value = cls._calculate_expression(node.operand)

            if isinstance(node.op, ast.UAdd):
                return value

            if isinstance(node.op, ast.USub):
                return -value

        if isinstance(node, ast.BinOp):
            left = cls._calculate_expression(node.left)
            right = cls._calculate_expression(node.right)

            operation = cls.OPERATORS.get(type(node.op))

            if operation is None:
                raise ValueError("Phép toán không được hỗ trợ!")

            if isinstance(node.op, ast.Pow):
                if right.denominator != 1:
                    raise ValueError("Số mũ phải là số nguyên!")

                exponent = int(right)

                if abs(exponent) > 100:
                    raise ValueError("Số mũ quá lớn!")

            return operation(left, right)

        raise ValueError("Biểu thức không hợp lệ!")

    @classmethod
    def _parse_number(cls, value):
        text = str(value).strip().replace(",", ".")

        if not text:
            raise ValueError("Câu trả lời trống!")

        try:
            tree = ast.parse(text, mode="eval")
            return cls._calculate_expression(tree)
        except Exception:
            return None

    @classmethod
    def _compare_short_answer(cls, student_answer, accepted_answers):
        student_text = str(student_answer).strip()

        student_number = cls._parse_number(student_text)

        for accepted in accepted_answers:
            accepted_text = str(accepted).strip()

            accepted_number = cls._parse_number(accepted_text)

            if (
                student_number is not None
                and accepted_number is not None
            ):
                if student_number == accepted_number:
                    return True

            elif (
                student_text.casefold()
                == accepted_text.casefold()
            ):
                return True

        return False

    async def save_answer(
        self,
        attempt_id,
        question_id,
        student_answer
    ):
        attempts = await self._all("attempts")

        attempt = next(
            (
                item for item in attempts
                if self._id(item) == str(attempt_id)
            ),
            None
        )

        if not attempt:
            raise HTTPException(
                status_code=404,
                detail="Không tìm thấy lượt làm bài!"
            )

        if attempt.get("status") != "in_progress":
            raise HTTPException(
                status_code=400,
                detail="Lượt làm bài đã kết thúc!"
            )

        exam_questions = await exam_service.get_exam_question_rows(
            str(attempt.get("exam_id"))
        )

        exam_question = next(
            (
                item for item in exam_questions
                if str(item.get("question_id")) == str(question_id)
            ),
            None
        )

        if not exam_question:
            raise HTTPException(
                status_code=400,
                detail="Câu hỏi không thuộc đề thi này!"
            )

        questions = await self._all("questions")

        question = next(
            (
                item for item in questions
                if self._id(item) == str(question_id)
            ),
            None
        )

        if not question:
            raise HTTPException(
                status_code=404,
                detail="Không tìm thấy câu hỏi!"
            )

        question_type = question.get("type")

        if question_type == "multiple_choice":
            if not isinstance(student_answer, str):
                raise HTTPException(
                    status_code=400,
                    detail="Đáp án trắc nghiệm phải là A, B, C hoặc D!"
                )

            student_answer = student_answer.strip().upper()

            if student_answer not in {"A", "B", "C", "D"}:
                raise HTTPException(
                    status_code=400,
                    detail="Đáp án phải là A, B, C hoặc D!"
                )

        elif question_type == "true_false":
            if not isinstance(student_answer, dict):
                raise HTTPException(
                    status_code=400,
                    detail="Đáp án đúng/sai phải có dạng object!"
                )

            if not student_answer or not set(student_answer.keys()).issubset(set("abcd")):
                raise HTTPException(
                    status_code=400,
                    detail="Đáp án đúng/sai phải chứa ít nhất một ý hợp lệ trong a, b, c, d!"
                )

            if not all(
                isinstance(value, bool)
                for value in student_answer.values()
            ):
                raise HTTPException(
                    status_code=400,
                    detail="Các đáp án phải là TRUE hoặc FALSE!"
                )

        elif question_type == "short_answer":
            if not isinstance(student_answer, str):
                raise HTTPException(
                    status_code=400,
                    detail="Câu trả lời ngắn phải là chuỗi!"
                )

            student_answer = student_answer.strip()

        else:
            raise HTTPException(
                status_code=400,
                detail="Loại câu hỏi không hợp lệ!"
            )

        answers = await self._all("answers")

        old_answer = next(
            (
                item for item in answers
                if str(item.get("attempt_id")) == str(attempt_id)
                and str(item.get("question_id")) == str(question_id)
            ),
            None
        )

        answer_data = {
            "attempt_id": str(attempt_id),
            "question_id": str(question_id),
            "student_answer": student_answer,
            "score": None,
            "is_correct": None,
        }

        if old_answer:
            await self._update(
                "answers",
                self._id(old_answer),
                answer_data
            )

            return {
                "id": self._id(old_answer),
                **answer_data
            }

        created = await self._create(
            "answers",
            answer_data
        )

        return {
            "id": self._id(created),
            **answer_data
        }

    @staticmethod
    def _normalize_boolean(value):
        """Chuẩn hóa đáp án đúng/sai từ MindX về kiểu bool."""
        if isinstance(value, bool):
            return value

        if isinstance(value, (int, float)) and value in (0, 1):
            return bool(value)

        if isinstance(value, str):
            normalized = value.strip().casefold()
            if normalized in {"true", "1", "đúng", "dung"}:
                return True
            if normalized in {"false", "0", "sai"}:
                return False

        raise HTTPException(
            status_code=500,
            detail="Đáp án đúng/sai trong question_answer_keys không hợp lệ!"
        )

    async def grade_attempt(self, attempt):
        attempt_id = self._id(attempt)
        exam_id = str(attempt.get("exam_id"))

        exam_questions = await exam_service.get_exam_question_rows(
            exam_id
        )

        answers = [
            item for item in await self._all("answers")
            if str(item.get("attempt_id")) == attempt_id
        ]

        answer_map = {
            str(item.get("question_id")): item
            for item in answers
        }

        questions = await self._all("questions")

        question_map = {
            self._id(item): item
            for item in questions
        }

        total_score = 0.0

        for exam_question in exam_questions:
            question_id = str(exam_question.get("question_id"))
            question = question_map.get(question_id)
            answer = answer_map.get(question_id)

            if not question:
                continue

            question_score = float(
                exam_question.get("score", 0)
            )

            earned_ratio = 0.0
            is_correct = False

            if answer:
                key = await question_answer_key_service.get_key_by_question(
                    question_id
                )

                if not key:
                    raise HTTPException(
                        status_code=500,
                        detail="Không tìm thấy đáp án chuẩn của câu hỏi!"
                    )

                question_type = question.get("type")
                student_answer = answer.get("student_answer")

                if question_type == "multiple_choice":
                    is_correct = (
                        str(student_answer).strip().upper()
                        == str(key.get("correct_answer", "")).strip().upper()
                    )

                    earned_ratio = 1.0 if is_correct else 0.0

                elif question_type == "true_false":
                    correct_count = 0

                    for suffix in "abcd":
                        expected = self._normalize_boolean(
                            key.get(f"answer_{suffix}")
                        )
                        actual = student_answer.get(suffix)
                        if actual is expected:
                            correct_count += 1

                    raw_score = self.TF_SCORE[correct_count]

                    earned_ratio = raw_score

                    is_correct = correct_count == 4

                elif question_type == "short_answer":
                    accepted = key.get("accepted_answers") or []

                    if isinstance(accepted, str):
                        accepted = [
                            item.strip()
                            for item in accepted.split(";")
                            if item.strip()
                        ]
                    elif not isinstance(accepted, list):
                        accepted = []

                    is_correct = self._compare_short_answer(
                        student_answer,
                        accepted
                    )

                    earned_ratio = 1.0 if is_correct else 0.0

            earned_score = round(
                question_score * earned_ratio,
                6
            )

            total_score += earned_score

            if answer:
                await self._update(
                    "answers",
                    self._id(answer),
                    {
                        "score": earned_score,
                        "is_correct": is_correct
                    }
                )

        return round(total_score, 6)


answer_service = AnswerService()
