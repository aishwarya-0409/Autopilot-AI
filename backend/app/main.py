from uuid import UUID

from fastapi import Depends, FastAPI, HTTPException, status
from sqlalchemy.orm import Session

from app.ai_parser import parse_instruction_to_workflow
from app.auth import create_access_token, get_current_user, hash_password, verify_password
from app.config import settings
from app.database import Base, engine, get_db
from app.models import ExecutionLog, User, Workflow
from app.schemas import (
    ExecutionLogRead,
    LoginRequest,
    ParseIntentRequest,
    ParseIntentResponse,
    RegisterRequest,
    TokenResponse,
    WorkflowCreate,
    WorkflowRead,
    WorkflowSpec,
)
from app.tasks import enqueue_workflow_run

Base.metadata.create_all(bind=engine)

app = FastAPI(title=settings.app_name)


@app.get("/health")
def health_check():
    return {"status": "ok"}


@app.post(f"{settings.api_prefix}/parse-intent", response_model=ParseIntentResponse)
def parse_intent(payload: ParseIntentRequest):
    parsed = parse_instruction_to_workflow(payload.instruction)
    return ParseIntentResponse(workflow=WorkflowSpec(**parsed))


@app.post(f"{settings.api_prefix}/auth/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    existing = db.query(User).filter(User.email == payload.email).first()
    if existing:
        raise HTTPException(status_code=409, detail="Email already registered")
    user = User(email=payload.email, password_hash=hash_password(payload.password))
    db.add(user)
    db.commit()
    db.refresh(user)
    return TokenResponse(access_token=create_access_token(user.id))


@app.post(f"{settings.api_prefix}/auth/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    return TokenResponse(access_token=create_access_token(user.id))


@app.post(f"{settings.api_prefix}/workflows", response_model=WorkflowRead)
def create_workflow(
    payload: WorkflowCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    workflow = Workflow(**payload.model_dump(), owner_id=current_user.id)
    db.add(workflow)
    db.commit()
    db.refresh(workflow)
    return workflow


@app.get(f"{settings.api_prefix}/workflows", response_model=list[WorkflowRead])
def list_workflows(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return (
        db.query(Workflow)
        .filter(Workflow.owner_id == current_user.id)
        .order_by(Workflow.created_at.desc())
        .all()
    )


@app.post(f"{settings.api_prefix}/workflows/{{workflow_id}}/run")
def run_workflow_now(
    workflow_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        workflow_uuid = UUID(workflow_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Invalid workflow_id") from exc

    workflow = (
        db.query(Workflow)
        .filter(Workflow.id == workflow_uuid, Workflow.owner_id == current_user.id)
        .first()
    )
    if not workflow:
        raise HTTPException(status_code=404, detail="Workflow not found")
    enqueue_workflow_run(str(workflow.id))
    return {"status": "queued", "workflow_id": workflow_id}


@app.get(f"{settings.api_prefix}/logs", response_model=list[ExecutionLogRead])
def list_logs(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return (
        db.query(ExecutionLog)
        .join(Workflow, Workflow.id == ExecutionLog.workflow_id)
        .filter(Workflow.owner_id == current_user.id)
        .order_by(ExecutionLog.started_at.desc())
        .limit(100)
        .all()
    )
