from app.todo_store import TodoStore
from harness.tools import execute_tool

MAX_STEPS = 10  # предохранитель от бесконечного цикла


def run_turn(brain, store: TodoStore, history: list, user_text: str) -> None:
    """Один ход агента: от сообщения пользователя до финального ответа."""
    history.append({"role": "user", "content": user_text})

    for step in range(MAX_STEPS):
        # 1. Спрашиваем «мозг», что делать дальше. Он видит всю историю.
        content = brain.respone(history)
        history.append({"role": "assistant", "content": content})

        for block in content:
            if block["type"] == "text":
                print("агент:", block["text"])

        # 2. Если инструменты не нужны — ход закончен.
        tool_calls = [block for block in content if block["type"] == "tool_use"]
        if not tool_calls:
            return

        # 3. Выполняем каждый запрошенный инструмент.
        results = []
        for call in tool_calls:
            print(f"  ⚙ {call['name']}({call['input']})")
            try:
                result = execute_tool(store, call["name"], call["input"])
                is_error = False
            except Exception as e:
                result = f"Ошибка: {e}"
                is_error = True
            print(f"    → {result}")
            results.append({
                "type": "tool_result",
                "tool_use_id": call["id"],  # к какой просьбе относится этот результат
                "content": result,
                "is_error": is_error,
            })

        # 4. Результаты — в историю, и на следующий круг: мозг их прочитает.
        history.append({"role": "user", "content": results})

    print("(слишком много шагов — останавливаюсь)")