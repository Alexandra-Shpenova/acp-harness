import asyncio

from app.todo_store import TodoStore
from harness.tools import NEEDS_PERMISSION, execute_tool

MAX_STEPS = 10  # предохранитель от бесконечного цикла

async def print_report(kind: str, data: dict) -> None:
    """Отчёт по умолчанию — просто печать в консоль, как раньше."""
    if kind == "text":
        print("агент:", data["text"])
    elif kind == "tool_call":
        print(f"  ⚙ {data['name']}({data['input']})")
    elif kind == "tool_result":
        print(f"    → {data['result']}")

async def ask_in_console(call_id: str, name: str, args: dict) -> bool:
    """Спросить разрешение по умолчанию — прямо в консоли."""
    answer = await asyncio.to_thread(input, f"  ? агент хочет {name}({args}). Разрешить? [y/N] ")
    return answer.strip().lower() in ("y", "yes", "д", "да")

async def run_turn(brain, store: TodoStore, history: list, user_text: str,
                   report=print_report, ask_permission=ask_in_console) -> None:
    """Один ход агента: от сообщения пользователя до финального ответа."""
    history.append({"role": "user", "content": user_text})

    for step in range(MAX_STEPS):
        # 1. Спрашиваем «мозг», что делать дальше. Он видит всю историю.
        content = await brain.respond(history)
        history.append({"role": "assistant", "content": content})

        for block in content:
            if block["type"] == "text":
                #print("агент:", block["text"])
                await report("text", {"text": block["text"]}) 

        # 2. Если инструменты не нужны — ход закончен.
        tool_calls = [block for block in content if block["type"] == "tool_use"]
        if not tool_calls:
            return

        # 3. Выполняем каждый запрошенный инструмент.
        results = []
        for call in tool_calls:
            #print(f"  ⚙ {call['name']}({call['input']})")
            await report("tool_call", {"id": call["id"], "name": call["name"], "input": call["input"]}) 
            if call["name"] in NEEDS_PERMISSION and not await ask_permission(call["id"], call["name"], call["input"]):
                # Отказ — тоже результат: модель должна узнать, что действие не выполнено.
                result = "Пользователь не разрешил это действие."
                is_error = True
            else:
                try:
                    result = execute_tool(store, call["name"], call["input"])
                    is_error = False
                except Exception as e:
                    result = f"Ошибка: {e}"
                    is_error = True
            await report("tool_result", {"id": call["id"], "result": result, "ok": not is_error})
            results.append({
                "type": "tool_result",
                "tool_use_id": call["id"],  # к какой просьбе относится этот результат
                "content": result,
                "is_error": is_error,
            })

        # 4. Результаты — в историю, и на следующий круг: мозг их прочитает.
        history.append({"role": "user", "content": results})

    print("(слишком много шагов — останавливаюсь)")