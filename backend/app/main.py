from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.endpoints.mindx import router as mindx_router
from app.api.endpoints.resources import router as resources_router
from app.api.endpoints.auth import router as auth_router
from app.api.endpoints.users import router as users_router
from app.api.endpoints.classes import router as classes_router
from app.api.endpoints.class_members import router as class_members_router
from app.api.endpoints.questions import router as questions_router
from app.api.endpoints.exams import router as exams_router
from app.api.endpoints.assignments import router as assignments_router
from app.api.endpoints.attempts import router as attempts_router
from app.api.endpoints.results import router as results_router

app = FastAPI(
    title="Math Exercise API",
    description="Backend for Math Exercise Management System",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "https://math-exam-testing.vercel.app",
        "https://math-exam-testing-l5hdswk97-wunood-2934.vercel.app",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(mindx_router, prefix="/api")
app.include_router(resources_router, prefix="/api")
app.include_router(auth_router, prefix="/api")
app.include_router(users_router, prefix="/api")
app.include_router(classes_router, prefix="/api")
app.include_router(class_members_router, prefix="/api")
app.include_router(questions_router, prefix="/api")
app.include_router(exams_router)
app.include_router(assignments_router)
app.include_router(attempts_router)
app.include_router(results_router)



@app.get("/")
def root():
    return {
        "message": "Math Exercise API is running!"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy"
    }