import json
from dataclasses import asdict, dataclass
from pathlib import Path


@dataclass
class Task:
    id: int
    title: str
    done: bool = False


class TodoStore:
    """Список задач, который хранится в JSON-файле."""

    def __init__(self, path: str) -> None:
        self.path = Path(path)
        if not self.path.exists():
            self._save([])

    def _load(self) -> list[Task]:
        data = json.loads(self.path.read_text(encoding="utf-8"))
        return [Task(**item) for item in data]

    def _save(self, tasks: list[Task]) -> None:
        text = json.dumps([asdict(t) for t in tasks], ensure_ascii=False, indent=2)
        self.path.write_text(text, encoding="utf-8")

    def add(self, title: str) -> Task:
        tasks = self._load()
        new_id = max((t.id for t in tasks), default=0) + 1
        task = Task(id=new_id, title=title)
        tasks.append(task)
        self._save(tasks)
        return task

    def list_tasks(self) -> list[Task]:
        return self._load()

    def complete(self, task_id: int) -> Task:
        tasks = self._load()
        for t in tasks:
            if t.id == task_id:
                t.done = True
                self._save(tasks)
                return t
        raise KeyError(f"Задачи #{task_id} нет")

    def delete_task(self, task_id: int) -> Task:
        tasks = self._load()
        for t in tasks:
            if t.id == task_id:
                tasks.remove(t)
                self._save(tasks)
                return t
        raise KeyError(f"Задачи #{task_id} нет")