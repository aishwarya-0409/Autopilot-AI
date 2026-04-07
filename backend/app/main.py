from uuid import UUID

from fastapi import Depends, FastAPI, HTTPException
from sqlalchemy.orm import Session

from app.ai_parser import parse_instruction_to_workflow
from app.config import settings
from app.database import Base, engine, get_db
from app.models import ExecutionLog, Workflow
from app.schemas import (
    ExecutionLogRead,
    ParseIntentRequest,
    ParseIntentResponse,
    WorkflowCreate,
    WorkflowRead,
    WorkflowSpec,
)
from app.tasks import execute_workflow

Base.metadata.create_all(bind=engine)

app = FastAPI(title=settings.app_name)


@app.get("/health")
def health_check():
    return {"status": "ok"}


@app.post(f"{settings.api_prefix}/parse-intent", response_model=ParseIntentResponse)
def parse_intent(payload: ParseIntentRequest):
    parsed = parse_instruction_to_workflow(payload.instruction)
    return ParseIntentResponse(workflow=WorkflowSpec(**parsed))


@app.post(f"{settings.api_prefix}/workflows", response_model=WorkflowRead)
def create_workflow(payload: WorkflowCreate, db: Session = Depends(get_db)):
    workflow = Workflow(**payload.model_dump())
    db.add(workflow)
    db.commit()
    db.refresh(workflow)
    return workflow


@app.get(f"{settings.api_prefix}/workflows", response_model=list[WorkflowRead])
def list_workflows(db: Session = Depends(get_db)):
    return db.query(Workflow).order_by(Workflow.created_at.desc()).all()


@app.post(f"{settings.api_prefix}/workflows/{{workflow_id}}/run")
def run_workflow_now(workflow_id: str, db: Session = Depends(get_db)):
    try:
        workflow_uuid = UUID(workflow_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Invalid workflow_id") from exc

    workflow = db.query(Workflow).filter(Workflow.id == workflow_uuid).first()
    if not workflow:
        raise HTTPException(status_code=404, detail="Workflow not found")
    execute_workflow.delay(workflow_id)
    return {"status": "queued", "workflow_id": workflow_id}


@app.get(f"{settings.api_prefix}/logs", response_model=list[ExecutionLogRead])
def list_logs(db: Session = Depends(get_db)):
    return db.query(ExecutionLog).order_by(ExecutionLog.started_at.desc()).limit(100).all()
