from app.todo_store import TodoStore

# Опасные инструменты: перед ними харнес спросит разрешение у человека.
NEEDS_PERMISSION = {"delete_task"}

TOOLS = [
    {
        "name": "add_task",
        "description": "Добавить новую задачу в список дел пользователя.",
        "input_schema": {
            "type": "object",
            "properties": {
                "title": {"type": "string", "description": "Текст задачи, например «купить молоко»"},
            },
            "required": ["title"],
        },
    },
    {
        "name": "list_tasks",
        "description": "Показать все задачи с номерами и отметкой, выполнены ли они.",
        "input_schema": {"type": "object", "properties": {}},
    },
    {
        "name": "complete_task",
        "description": "Отметить задачу выполненной. Номер задачи можно узнать через list_tasks.",
        "input_schema": {
            "type": "object",
            "properties": {
                "task_id": {"type": "integer", "description": "Номер задачи"},
            },
            "required": ["task_id"],
        },
    },
        {
        "name": "delete_task",
        "description": "Удалить задачу навсегда. Вызывай ТОЛЬКО если пользователь прямо попросил удалить. Если задача просто сделана — используй complete_task.",
        "input_schema": {
            "type": "object",
            "properties": {
                "task_id": {"type": "integer", "description": "Номер задачи"},
            },
            "required": ["task_id"],
        },
    },
]


def execute_tool(store: TodoStore, name: str, args: dict) -> str:
    """Выполнить инструмент по имени. Возвращает текст — его прочитает модель."""
    if name == "add_task":
        task = store.add(args["title"])
        return f"Добавлена задача #{task.id}: {task.title}"
    if name == "list_tasks":
        tasks = store.list_tasks()
        if not tasks:
            return "Список пуст."
        return "\n".join(f"#{t.id} [{'x' if t.done else ' '}] {t.title}" for t in tasks)
    if name == "complete_task":
        task = store.complete(args["task_id"])
        return f"Задача #{task.id} выполнена: {task.title}"
    if name == "delete_task":
        task = store.delete_task(int(args["task_id"]))
        return f"Задача #{task.id} удалена: {task.title}"
    raise ValueError(f"Неизвестный инструмент: {name}")