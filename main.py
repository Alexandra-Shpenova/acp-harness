from dotenv import load_dotenv

from app.todo_store import TodoStore
from harness.claude_brain import ClaudeBrain
from harness.loop import run_turn

load_dotenv()  # читает .env и кладёт ключ в переменные окружения

store = TodoStore("todos.json")
brain = ClaudeBrain()
history = []

print("Пишите агенту. Пустая строка — выход.")
while True:
    text = input("вы: ").strip()
    if not text:
        break
    run_turn(brain, store, history, text)