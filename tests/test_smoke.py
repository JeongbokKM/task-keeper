from sqlalchemy import event

from app.models import Tag, Task
from app.services import task_service


def test_create_and_list(client):
    res = client.post("/tasks", json={"title": "테스트 할 일", "tags": ["개인", "긴급"]})
    assert res.status_code == 201
    body = res.json()
    assert body["title"] == "테스트 할 일"
    assert {t["name"] for t in body["tags"]} == {"개인", "긴급"}

    res = client.get("/tasks")
    assert res.status_code == 200
    tasks = res.json()
    assert len(tasks) == 1
    assert tasks[0]["tags"]


def test_list_tasks_loads_tags_in_fixed_queries(db_session):
    tags = [Tag(name=f"태그{i}") for i in range(3)]
    db_session.add_all(tags)
    for i in range(20):
        db_session.add(Task(title=f"할 일 {i}", tags=tags))
    db_session.commit()
    db_session.expire_all()

    statements = []

    def record(conn, cursor, statement, parameters, context, executemany):
        statements.append(statement)

    engine = db_session.get_bind()
    event.listen(engine, "before_cursor_execute", record)
    try:
        tasks = task_service.list_tasks(db_session)
        assert all(len(task.tags) == 3 for task in tasks)
    finally:
        event.remove(engine, "before_cursor_execute", record)

    assert len(statements) == 2