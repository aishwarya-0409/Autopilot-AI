from datetime import datetime
from uuid import UUID

from app.celery_app import celery_app
from app.database import SessionLocal
from app.models import ExecutionLog, Workflow


def _is_due_daily_at(now_utc: datetime, hh_mm: str) -> bool:
    return now_utc.strftime("%H:%M") == hh_mm


@celery_app.task(name="app.tasks.scan_and_schedule_due_workflows")
def scan_and_schedule_due_workflows() -> int:
    db = SessionLocal()
    queued = 0
    try:
        now = datetime.utcnow()
        workflows = db.query(Workflow).filter(Workflow.is_active.is_(True)).all()
        for workflow in workflows:
            if workflow.schedule_type == "daily_at" and _is_due_daily_at(now, workflow.schedule_time_utc):
                execute_workflow.delay(str(workflow.id))
                queued += 1
        return queued
    finally:
        db.close()


@celery_app.task(name="app.tasks.execute_workflow")
def execute_workflow(workflow_id: str) -> str:
    db = SessionLocal()
    started = datetime.utcnow()
    status = "success"
    message = "Workflow executed"
    metadata = {}
    workflow_uuid = None
    try:
        workflow_uuid = UUID(workflow_id)
        workflow = db.query(Workflow).filter(Workflow.id == workflow_uuid).first()
        if not workflow:
            status = "failed"
            message = "Workflow not found"
            metadata = {"workflow_id": workflow_id}
            return status

        if workflow.action_type == "send_email":
            message = "Simulated email send"
            metadata = workflow.action_payload
        elif workflow.action_type == "create_log_entry":
            message = workflow.action_payload.get("text", "Log entry created")
            metadata = workflow.action_payload
        else:
            status = "failed"
            message = f"Unsupported action: {workflow.action_type}"

        return status
    except Exception as exc:  # noqa: BLE001
        status = "failed"
        message = f"Execution error: {exc}"
        return status
    finally:
        if workflow_uuid is not None:
            db.add(
                ExecutionLog(
                    workflow_id=workflow_uuid,
                    status=status,
                    message=message,
                    metadata_json=metadata,
                    started_at=started,
                    finished_at=datetime.utcnow(),
                )
            )
            db.commit()
        db.close()
