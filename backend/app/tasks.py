from datetime import datetime, timedelta
from uuid import UUID

from sqlalchemy.exc import IntegrityError

from app.celery_app import celery_app
from app.database import SessionLocal
from app.models import ExecutionLog, Workflow, WorkflowRun


def _is_due_daily_at(now_utc: datetime, hh_mm: str) -> bool:
    return now_utc.strftime("%H:%M") == hh_mm


def _slot_start(now_utc: datetime) -> datetime:
    return now_utc.replace(second=0, microsecond=0)


def enqueue_workflow_run(workflow_id: str, scheduled_for: datetime | None = None) -> bool:
    db = SessionLocal()
    try:
        workflow_uuid = UUID(workflow_id)
        slot = scheduled_for or _slot_start(datetime.utcnow())
        run = WorkflowRun(workflow_id=workflow_uuid, scheduled_for_utc=slot, status="queued")
        db.add(run)
        db.commit()
        db.refresh(run)
        execute_workflow.delay(str(run.id))
        return True
    except IntegrityError:
        db.rollback()
        return False
    finally:
        db.close()


@celery_app.task(name="app.tasks.scan_and_schedule_due_workflows")
def scan_and_schedule_due_workflows() -> int:
    db = SessionLocal()
    queued = 0
    try:
        now = datetime.utcnow()
        workflows = db.query(Workflow).filter(Workflow.is_active.is_(True)).all()
        scheduled_for = _slot_start(now)
        for workflow in workflows:
            if workflow.schedule_type == "daily_at" and _is_due_daily_at(now, workflow.schedule_time_utc):
                if enqueue_workflow_run(str(workflow.id), scheduled_for=scheduled_for):
                    queued += 1
        return queued
    finally:
        db.close()


@celery_app.task(
    name="app.tasks.execute_workflow",
    bind=True,
    max_retries=3,
)
def execute_workflow(self, workflow_run_id: str) -> str:
    db = SessionLocal()
    started = datetime.utcnow()
    status = "success"
    message = "Workflow executed"
    metadata = {}
    try:
        run_uuid = UUID(workflow_run_id)
        run = db.query(WorkflowRun).filter(WorkflowRun.id == run_uuid).first()
        if not run:
            return "failed"
        if run.status == "success":
            # Idempotency guard if task is retried after success.
            return "success"

        workflow = db.query(Workflow).filter(Workflow.id == run.workflow_id).first()
        if workflow is None:
            status = "failed"
            message = "Workflow not found"
            metadata = {"workflow_run_id": workflow_run_id}
            run.status = status
            run.finished_at = datetime.utcnow()
            db.commit()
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

        run.status = status
        run.finished_at = datetime.utcnow()
        db.add(
            ExecutionLog(
                workflow_id=workflow.id,
                status=status,
                message=message,
                metadata_json=metadata,
                started_at=started,
                finished_at=datetime.utcnow(),
            )
        )
        db.commit()
        return status
    except Exception as exc:  # noqa: BLE001
        if self.request.retries < self.max_retries:
            raise self.retry(exc=exc, countdown=2 ** (self.request.retries + 1)) from exc
        status = "failed"
        message = f"Execution error: {exc}"
        try:
            run_uuid = UUID(workflow_run_id)
            run = db.query(WorkflowRun).filter(WorkflowRun.id == run_uuid).first()
            if run:
                run.status = status
                run.finished_at = datetime.utcnow()
                db.add(
                    ExecutionLog(
                        workflow_id=run.workflow_id,
                        status=status,
                        message=message,
                        metadata_json={"workflow_run_id": workflow_run_id},
                        started_at=started,
                        finished_at=datetime.utcnow(),
                    )
                )
                db.commit()
        except Exception:  # noqa: BLE001
            db.rollback()
        return status
    finally:
        db.close()
