import uuid
from datetime import UTC, datetime
from types import SimpleNamespace

from fastapi.testclient import TestClient

from app.api.deps import get_current_user, get_db
from app.main import create_app
from app.models import Run, RunStatus, Workflow


class FakeResult:
    def __init__(self, rows):
        self.rows = rows

    def all(self):
        return self.rows


class FakeHistoryDB:
    def __init__(self, workflow, runs, selected_run):
        self.workflow = workflow
        self.runs = runs
        self.selected_run = selected_run
        self.scalar_calls = 0

    def scalar(self, _statement):
        assert _statement is not None
        self.scalar_calls += 1
        if self.scalar_calls == 1:
            return self.workflow
        return self.selected_run

    def scalars(self, _statement):
        assert _statement is not None
        return FakeResult(self.runs)


def create_client(db, user_id):
    app = create_app()
    app.dependency_overrides[get_db] = lambda: db
    app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(id=user_id)
    return TestClient(app)


def make_run(workflow_id, *, status=RunStatus.SUCCEEDED):
    now = datetime.now(UTC)
    return Run(
        id=uuid.uuid4(),
        workflow_id=workflow_id,
        status=status,
        node_results=[{"type": "gmail.send_email", "outputs": {"message_id": "123"}}],
        error=None,
        started_at=now,
        finished_at=now,
    )


def test_list_and_get_workflow_run(api_prefix):
    user_id = uuid.uuid4()
    workflow_id = uuid.uuid4()
    workflow = Workflow(
        id=workflow_id,
        user_id=user_id,
        name="Mail workflow",
        definition={},
    )
    run = make_run(workflow_id)
    db = FakeHistoryDB(workflow, [run], run)

    with create_client(db, user_id) as client:
        listed = client.get(f"{api_prefix}/workflows/{workflow_id}/runs")
        fetched = client.get(f"{api_prefix}/workflows/{workflow_id}/runs/{run.id}")

    assert listed.status_code == 200
    assert listed.json()[0]["id"] == str(run.id)
    assert listed.json()[0]["status"] == "succeeded"
    assert listed.json()[0]["node_results"] == run.node_results
    assert fetched.status_code == 200
    assert fetched.json()["workflow_id"] == str(workflow_id)


def test_workflow_run_routes_reject_missing_resources(api_prefix):
    user_id = uuid.uuid4()
    workflow_id = uuid.uuid4()
    missing_workflow_db = FakeHistoryDB(None, [], None)

    with create_client(missing_workflow_db, user_id) as client:
        missing_workflow = client.get(f"{api_prefix}/workflows/{workflow_id}/runs")

    workflow = Workflow(
        id=workflow_id,
        user_id=user_id,
        name="Mail workflow",
        definition={},
    )
    missing_run_db = FakeHistoryDB(workflow, [], None)
    with create_client(missing_run_db, user_id) as client:
        missing_run = client.get(
            f"{api_prefix}/workflows/{workflow_id}/runs/{uuid.uuid4()}"
        )

    assert missing_workflow.status_code == 404
    assert missing_workflow.json()["code"] == "workflow_not_found"
    assert missing_run.status_code == 404
    assert missing_run.json()["code"] == "run_not_found"
