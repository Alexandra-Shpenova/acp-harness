import asyncio

from dotenv import load_dotenv

from app.todo_store import TodoStore
from harness.claude_brain import ClaudeBrain
from harness.loop import run_turn

load_dotenv()


async def main() -> None:
    store = TodoStore("todos.json")
    brain = ClaudeBrain()
    history = []
    print("Пишите агенту. Пустая строка — выход.")
    while True:
        text = (await asyncio.to_thread(input, "вы: ")).strip()
        if not text:
            break
        await run_turn(brain, store, history, text)


asyncio.run(main())