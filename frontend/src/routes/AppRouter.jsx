
import { Routes, Route } from "react-router-dom";

import MainLayout from "../layouts/MainLayout";
import HomePage from "../pages/HomePage";
import LoginPage from "../pages/LoginPage";
import NotFoundPage from "../pages/NotFoundPage";
import ExamsPage from "../pages/ExamsPage";
import QuestionReviewPage from "../pages/QuestionReviewPage";
import ClassesPage from "../pages/ClassesPage";
import ClassDetailPage from "../pages/ClassDetailPage";
import AssignmentsPage from "../pages/AssignmentsPage";
import ResultsPage from "../pages/ResultsPage";
import StudentAssignmentsPage from "../pages/StudentAssignmentsPage";
import AttemptPage from "../pages/AttemptPage";
import StudentResultsPage from "../pages/StudentResultsPage";
import SettingsPage from "../pages/SettingsPage";

import ProtectedRoute from "./ProtectedRoute";

const MANAGEMENT_ROLES = ["admin", "teacher"];

function AppRouter() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />

      <Route element={<ProtectedRoute />}>
        <Route element={<MainLayout />}>
          {/* Trang tổng quan: tất cả vai trò */}
          <Route index element={<HomePage />} />

          {/* Chức năng quản lý: Admin và Giáo viên */}
          <Route
            element={
              <ProtectedRoute allowedRoles={MANAGEMENT_ROLES} />
            }
          >
            <Route path="/exams" element={<ExamsPage />} />
            <Route
              path="/questions/review"
              element={<QuestionReviewPage />}
            />
            <Route path="/classes" element={<ClassesPage />} />
            <Route
              path="/classes/:classId"
              element={<ClassDetailPage />}
            />
            <Route
              path="/assignments"
              element={<AssignmentsPage />}
            />
            <Route path="/results" element={<ResultsPage />} />
          </Route>

          {/* Khu vực học sinh */}
          <Route
            element={<ProtectedRoute allowedRoles={["student"]} />}
          >
            <Route path="/student/assignments" element={<StudentAssignmentsPage />} />
            <Route path="/student/results" element={<StudentResultsPage />} />
            <Route path="/attempts/:attemptId" element={<AttemptPage />} />
          </Route>

          {/* Cài đặt tài khoản */}
          <Route path="/settings" element={<SettingsPage />} />
        </Route>
      </Route>

      <Route path="*" element={<NotFoundPage />} />
    </Routes>
  );
}

export default AppRouter;
