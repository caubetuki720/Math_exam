from datetime import datetime, timezone

from fastapi import HTTPException

from app.repositories.resource_repository import resource_repository


class AssignmentService:

    def __init__(self):
        self.repository = resource_repository

    # -------------------------
    # Helpers
    # -------------------------

    def _get_records(self, result):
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

            if data.get("_id") or data.get("id"):
                return [data]

        return []

    def _get_record(self, result):
        if isinstance(result, dict):
            data = result.get("data", result)

            if isinstance(data, dict):
                nested = data.get("data", data)

                if isinstance(nested, dict):
                    return nested

        return None

    def _id(self, record):
        return str(record.get("_id") or record.get("id") or "")

    async def _all(self, resource):
        result = await self.repository.get_all(resource)
        return self._get_records(result)

    async def _find(self, resource, record_id):
        records = await self._all(resource)

        for record in records:
            if self._id(record) == str(record_id):
                return record

        return None

    async def _create(self, resource, payload):
        result = await self.repository.create(resource, payload)
        record = self._get_record(result)

        if record and self._id(record):
            return record

        return None

    async def _delete(self, resource, record_id):
        return await self.repository.delete(resource, record_id)

    def _parse_datetime(self, value):
        if isinstance(value, datetime):
            return value

        if isinstance(value, str):
            return datetime.fromisoformat(
                value.replace("Z", "+00:00")
            )

        raise HTTPException(
            status_code=400,
            detail="Dữ liệu thời gian không hợp lệ!"
        )

    def _get_status(self, assignment):
        now = datetime.now(timezone.utc)

        start_at = self._parse_datetime(
            assignment["start_at"]
        )

        due_at = self._parse_datetime(
            assignment["due_at"]
        )

        if now < start_at:
            return "scheduled"

        if now <= due_at:
            return "active"

        return "closed"

    def _format_assignment(self, assignment, class_ids=None):
        return {
            "id": self._id(assignment),
            "title": assignment.get("title"),
            "exam_id": assignment.get("exam_id"),
            "assigned_by": assignment.get("assigned_by"),
            "class_ids": class_ids or [],
            "start_at": assignment.get("start_at"),
            "due_at": assignment.get("due_at"),
            "status": self._get_status(assignment),
            "created_at": assignment.get("created_at")
        }

    async def _get_assignment_classes(self, assignment_id):
        links = await self._all("assignment_classes")

        return [
            link.get("class_id")
            for link in links
            if str(link.get("assignment_id")) == str(assignment_id)
        ]

    async def _check_owner(self, assignment, user_id, role):
        if role == "admin":
            return

        if str(assignment.get("assigned_by")) != str(user_id):
            raise HTTPException(
                status_code=403,
                detail="Bạn không có quyền quản lý bài tập này!"
            )

    async def _check_student_access(self, assignment_id, user_id):
        assignment_classes = await self._get_assignment_classes(
            assignment_id
        )

        memberships = await self._all("class_members")

        student_class_ids = {
            str(member.get("class_id"))
            for member in memberships
            if str(member.get("user_id")) == str(user_id)
        }

        if not any(
            str(class_id) in student_class_ids
            for class_id in assignment_classes
        ):
            raise HTTPException(
                status_code=403,
                detail="Bài tập này không được giao cho lớp của bạn!"
            )

    async def _get_exam(self, exam_id):
        exam = await self._find("exams", exam_id)

        if not exam:
            raise HTTPException(
                status_code=404,
                detail="Không tìm thấy đề thi!"
            )

        if exam.get("status") != "published":
            raise HTTPException(
                status_code=400,
                detail="Chỉ được giao đề thi đã xuất bản!"
            )

        return exam

    # -------------------------
    # Create assignment
    # -------------------------

    async def create_assignment(self, payload, user_id, role="teacher"):
        exam = await self._get_exam(payload.exam_id)

        if role != "admin" and str(exam.get("created_by")) != str(user_id):
            raise HTTPException(
                status_code=403,
                detail="Bạn không có quyền giao đề thi do giáo viên khác tạo!"
            )

        class_records = await self._all("classes")
        available_class_ids = {
            self._id(item) for item in class_records
        }

        for class_id in payload.class_ids:
            if str(class_id) not in available_class_ids:
                raise HTTPException(
                    status_code=404,
                    detail=f"Không tìm thấy lớp {class_id}!"
                )

        assignment_data = {
            "title": payload.title,
            "exam_id": payload.exam_id,
            "assigned_by": str(user_id),
            "start_at": payload.start_at.isoformat(),
            "due_at": payload.due_at.isoformat(),
            "status": "scheduled",
            "created_at": datetime.now(
                timezone.utc
            ).isoformat()
        }

        assignment = await self._create(
            "assignments",
            assignment_data
        )

        if not assignment:
            raise HTTPException(
                status_code=500,
                detail="Không thể tạo bài tập!"
            )

        assignment_id = self._id(assignment)

        if not assignment_id:
            raise HTTPException(
                status_code=500,
                detail="Không lấy được ID bài tập!"
            )

        created_links = []

        try:
            for class_id in payload.class_ids:
                link = await self._create(
                    "assignment_classes",
                    {
                        "assignment_id": assignment_id,
                        "class_id": str(class_id)
                    }
                )

                if not link:
                    raise Exception("Không thể liên kết lớp!")

                created_links.append(link)

        except Exception:
            for link in created_links:
                await self._delete(
                    "assignment_classes",
                    self._id(link)
                )

            await self._delete(
                "assignments",
                assignment_id
            )

            raise HTTPException(
                status_code=500,
                detail="Tạo liên kết lớp thất bại. Đã thử hoàn tác bài tập!"
            )

        return {
            "assignment": self._format_assignment(
                assignment,
                payload.class_ids
            ),
            "exam": {
                "id": self._id(exam),
                "title": exam.get("title"),
                "grade": exam.get("grade"),
                "duration": exam.get("duration"),
                "total_score": exam.get("total_score")
            }
        }

    # -------------------------
    # List assignments
    # -------------------------

    async def get_assignments(self, user_id, role):
        assignments = await self._all("assignments")

        if role == "admin":
            visible = assignments

        elif role == "teacher":
            visible = [
                item for item in assignments
                if str(item.get("assigned_by")) == str(user_id)
            ]

        else:
            memberships = await self._all("class_members")

            student_class_ids = {
                str(item.get("class_id"))
                for item in memberships
                if str(item.get("user_id")) == str(user_id)
            }

            links = await self._all("assignment_classes")

            visible_assignment_ids = {
                str(link.get("assignment_id"))
                for link in links
                if str(link.get("class_id")) in student_class_ids
            }

            visible = [
                item for item in assignments
                if self._id(item) in visible_assignment_ids
            ]

        result = []

        for assignment in visible:
            assignment_id = self._id(assignment)

            class_ids = await self._get_assignment_classes(
                assignment_id
            )

            result.append(
                self._format_assignment(
                    assignment,
                    class_ids
                )
            )

        return result

    # -------------------------
    # Assignment detail
    # -------------------------

    async def get_assignment_detail(
        self,
        assignment_id,
        user_id,
        role
    ):
        assignment = await self._find(
            "assignments",
            assignment_id
        )

        if not assignment:
            raise HTTPException(
                status_code=404,
                detail="Không tìm thấy bài tập!"
            )

        if role == "student":
            await self._check_student_access(
                assignment_id,
                user_id
            )
        else:
            await self._check_owner(
                assignment,
                user_id,
                role
            )

        exam = await self._get_exam(
            assignment.get("exam_id")
        )

        class_ids = await self._get_assignment_classes(
            assignment_id
        )

        return {
            "assignment": self._format_assignment(
                assignment,
                class_ids
            ),
            "exam": {
                "id": self._id(exam),
                "title": exam.get("title"),
                "grade": exam.get("grade"),
                "duration": exam.get("duration"),
                "total_score": exam.get("total_score"),
                "question_count": exam.get("question_count")
            }
        }

    # -------------------------
    # Update assignment
    # -------------------------


    async def update_assignment(
        self,
        assignment_id,
        payload,
        user_id,
        role
    ):
        assignment = await self._find(
            "assignments",
            assignment_id
        )

        if not assignment:
            raise HTTPException(
                status_code=404,
                detail="Không tìm thấy bài tập!"
            )

        await self._check_owner(
            assignment,
            user_id,
            role
        )

        attempts = await self._all("attempts")

        has_attempts = any(
            str(item.get("assignment_id")) == str(assignment_id)
            for item in attempts
        )

        if has_attempts:
            raise HTTPException(
                status_code=400,
                detail="Không thể chỉnh sửa bài tập đã có học sinh làm bài!"
            )

        data = payload.model_dump(exclude_unset=True)

        if not data:
            raise HTTPException(
                status_code=400,
                detail="Không có thông tin cần cập nhật!"
            )

        start_at = self._parse_datetime(
            data.get("start_at", assignment.get("start_at"))
        )
        due_at = self._parse_datetime(
            data.get("due_at", assignment.get("due_at"))
        )

        if due_at <= start_at:
            raise HTTPException(
                status_code=400,
                detail="Hạn nộp phải sau thời gian bắt đầu!"
            )

        merged = {
            key: value
            for key, value in assignment.items()
            if key != "_id"
        }

        merged.update(data)
        merged["start_at"] = start_at.isoformat()
        merged["due_at"] = due_at.isoformat()

        result = await self.repository.update(
            "assignments",
            assignment_id,
            merged
        )

        updated = self._get_record(result) or merged

        class_ids = await self._get_assignment_classes(
            assignment_id
        )

        return self._format_assignment(
            updated,
            class_ids
        )

    # -------------------------
    # Delete assignment
    # -------------------------

    async def delete_assignment(
        self,
        assignment_id,
        user_id,
        role
    ):
        assignment = await self._find(
            "assignments",
            assignment_id
        )

        if not assignment:
            raise HTTPException(
                status_code=404,
                detail="Không tìm thấy bài tập!"
            )

        await self._check_owner(
            assignment,
            user_id,
            role
        )

        attempts = await self._all("attempts")

        has_attempts = any(
            str(item.get("assignment_id")) == str(assignment_id)
            for item in attempts
        )

        if has_attempts:
            raise HTTPException(
                status_code=400,
                detail="Không thể xóa bài tập đã có học sinh làm bài!"
            )

        links = await self._all("assignment_classes")

        for link in links:
            if str(link.get("assignment_id")) == str(assignment_id):
                await self._delete(
                    "assignment_classes",
                    self._id(link)
                )

        await self._delete(
            "assignments",
            assignment_id
        )

        return {
            "message": "Đã xóa bài tập thành công!"
        }

    # -------------------------
    # Get assigned classes
    # -------------------------

    async def get_assignment_classes(
        self,
        assignment_id,
        user_id,
        role
    ):
        assignment = await self._find(
            "assignments",
            assignment_id
        )

        if not assignment:
            raise HTTPException(
                status_code=404,
                detail="Không tìm thấy bài tập!"
            )

        await self._check_owner(
            assignment,
            user_id,
            role
        )

        class_ids = await self._get_assignment_classes(
            assignment_id
        )

        classes = await self._all("classes")

        return [
            item for item in classes
            if self._id(item) in {
                str(class_id) for class_id in class_ids
            }
        ]


assignment_service = AssignmentService()