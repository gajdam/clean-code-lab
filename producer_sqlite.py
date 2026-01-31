import uuid
from datetime import datetime
from db import init_db, get_conn, DB_NAME

def create_task(name: str) -> dict:
    task_id = str(uuid.uuid4())
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    return {
        "id": task_id,
        "name": name,
        "created_at": now,
        "updated_at": now,
        "status": "pending",
        "worker_id": None,
    }

def save_task(task: dict, db_name: str = DB_NAME):
    with get_conn(db_name) as conn:
        conn.execute(
            """
            INSERT INTO tasks (id, name, created_at, status, updated_at, worker_id)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (task["id"], task["name"], task["created_at"], task["status"], task["updated_at"], task["worker_id"])
        )

if __name__ == "__main__":
    init_db(DB_NAME)
    print("Producer started. Generating tasks...")
    task = create_task("rozmowa telefoniczna")
    save_task(task, DB_NAME)
    print(f"Task created: {task}")
