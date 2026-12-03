from app.todo_store import TodoStore
from harness.brains import RuleBrain
from harness.loop import run_turn

store = TodoStore("todos.json")
brain = RuleBrain()
history = []  # память разговора: всё, что сказали пользователь, агент и инструменты

print("Пишите агенту. Пустая строка — выход.")
while True:
    text = input("вы: ").strip()
    if not text:
        break
    run_turn(brain, store, history, text)