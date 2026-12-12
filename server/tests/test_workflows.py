import uuid
from datetime import UTC, datetime
from types import SimpleNamespace

from fastapi.testclient import TestClient

from app.api.deps import get_current_user, get_db
from app.main import create_app
from app.models import Workflow


class FakeResult:
    def __init__(self, rows):
        self.rows = rows

    def all(self):
        return self.rows


class FakeDB:
    def __init__(self, user_id):
        self.user_id = user_id
        self.workflows = []

    def add(self, workflow):
        self.workflows.append(workflow)

    def commit(self):
        now = datetime.now(UTC)
        for workflow in self.workflows:
            if workflow.id is None:
                workflow.id = uuid.uuid4()
            if workflow.created_at is None:
                workflow.created_at = now
            workflow.updated_at = now

    def delete(self, workflow):
        self.workflows.remove(workflow)

    def scalar(self, _statement):
        assert _statement is not None
        return next(
            (
                workflow
                for workflow in self.workflows
                if workflow.user_id == self.user_id
            ),
            None,
        )

    def scalars(self, _statement):
        assert _statement is not None
        return FakeResult(
            [workflow for workflow in self.workflows if workflow.user_id == self.user_id]
        )


def valid_definition():
    return {
        "trigger": {
            "type": "gmail.newemail",
            "params": {"query": "in:inbox"},
        },
        "reactions": [
            {
                "type": "gmail.send_email",
                "params": {
                    "to": "recipient@example.com",
                    "subject": "New mail",
                    "body": "Hello",
                },
            }
        ],
    }


def create_client(db, user_id):
    app = create_app()
    app.dependency_overrides[get_db] = lambda: db
    app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(id=user_id)
    return TestClient(app)


def test_create_list_get_patch_and_delete_workflow(api_prefix):
    user_id = uuid.uuid4()
    db = FakeDB(user_id)

    with create_client(db, user_id) as client:
        created = client.post(
            f"{api_prefix}/workflows",
            json={
                "name": "Mail workflow",
                "enabled": True,
                "definition": valid_definition(),
            },
        )
        workflow_id = created.json()["id"]

        listed = client.get(f"{api_prefix}/workflows")
        fetched = client.get(f"{api_prefix}/workflows/{workflow_id}")
        patched = client.patch(
            f"{api_prefix}/workflows/{workflow_id}",
            json={
                "name": "Updated workflow",
                "enabled": False,
                "definition": valid_definition(),
            },
        )
        deleted = client.delete(f"{api_prefix}/workflows/{workflow_id}")
        missing = client.get(f"{api_prefix}/workflows/{workflow_id}")

    assert created.status_code == 201
    assert created.json()["name"] == "Mail workflow"
    assert listed.status_code == 200
    assert listed.json()[0]["id"] == workflow_id
    assert fetched.status_code == 200
    assert patched.status_code == 200
    assert patched.json()["name"] == "Updated workflow"
    assert patched.json()["enabled"] is False
    assert deleted.status_code == 204
    assert missing.status_code == 404
    assert missing.json()["code"] == "workflow_not_found"


def test_create_rejects_invalid_workflow_shape(api_prefix):
    user_id = uuid.uuid4()
    db = FakeDB(user_id)

    with create_client(db, user_id) as client:
        response = client.post(
            f"{api_prefix}/workflows",
            json={
                "name": "Invalid",
                "definition": {
                    "trigger": {
                        "type": "gmail.newemail",
                        "params": {"query": "in:inbox"},
                    }
                },
            },
        )

    assert response.status_code == 422
    assert response.json()["code"] == "invalid_workflow"


def test_create_rejects_unknown_node(api_prefix):
    user_id = uuid.uuid4()
    db = FakeDB(user_id)

    with create_client(db, user_id) as client:
        response = client.post(
            f"{api_prefix}/workflows",
            json={
                "name": "Unknown",
                "definition": {
                    "trigger": {"type": "unknown.trigger", "params": {}},
                    "reactions": [
                        {
                            "type": "gmail.send_email",
                            "params": {
                                "to": "recipient@example.com",
                                "subject": "New mail",
                                "body": "Hello",
                            },
                        }
                    ],
                },
            },
        )

    assert response.status_code == 422
    assert response.json()["code"] == "invalid_workflow"
    assert response.json()["details"][0]["field"] == "trigger"


def test_workflows_are_isolated_by_user(api_prefix):
    user_id = uuid.uuid4()
    other_user_id = uuid.uuid4()
    db = FakeDB(user_id)
    db.workflows.append(
        Workflow(
            user_id=other_user_id,
            name="Other",
            definition=valid_definition(),
        )
    )
    db.commit()

    with create_client(db, user_id) as client:
        listed = client.get(f"{api_prefix}/workflows")
        fetched = client.get(f"{api_prefix}/workflows/{db.workflows[0].id}")

    assert listed.json() == []
    assert fetched.status_code == 404
