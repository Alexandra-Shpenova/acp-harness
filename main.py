import json
from app.todo_store import TodoStore
from harness.tools import TOOLS, execute_tool

store = TodoStore("todos.json")

# 1. Вот что увидит модель — только описание, никакого Python-кода:
print(json.dumps(TOOLS[0], ensure_ascii=False, indent=2))

# 2. Притворимся моделью. Модель отвечает не текстом, а «просьбой вызвать инструмент»:
model_requests = [
    {"name": "add_task", "input": {"title": "разобраться с tool use"}},
    {"name": "list_tasks", "input": {}},
    {"name": "complete_task", "input": {"task_id": 1}},
    {"name": "fly_to_mars", "input": {}},
    {"name": "delete_task", "input": {"task_id":"1"}}
]

# 3. А наш код эти просьбы выполняет:
for request in model_requests:
    try:
        result = execute_tool(store, request["name"], request["input"])
    except Exception as e:
        result = f"Ошибка: {e}"
    print(f"\n>>> {request['name']}({request['input']})\n{result}")