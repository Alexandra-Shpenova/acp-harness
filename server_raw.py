"""ACP-сервер «голыми руками»: только websockets + json, без ACP SDK.

Запуск:  python server_raw.py     → слушает ws://127.0.0.1:8765/acp
"""

import asyncio
import json
import uuid

from dotenv import load_dotenv
from websockets.asyncio.server import serve

from app.todo_store import TodoStore
from harness.claude_brain import ClaudeBrain
from harness.loop import run_turn

load_dotenv()
store = TodoStore("todos.json")
brain = ClaudeBrain()


def to_session_update(session_id: str, kind: str, data: dict) -> dict:
    """Переводит событие харнеса в ACP-уведомление session/update."""
    if kind == "text":
        update = {"sessionUpdate": "agent_message_chunk", "content": {"type": "text", "text": data["text"]}}
    elif kind == "tool_call":
        update = {"sessionUpdate": "tool_call", "toolCallId": data["id"], "title": data["name"],
                  "status": "in_progress", "rawInput": data["input"]}
    else:  # tool_result
        update = {"sessionUpdate": "tool_call_update", "toolCallId": data["id"],
                  "status": "completed" if data["ok"] else "failed", "rawOutput": data["result"]}
    # Уведомление: есть method, но НЕТ id — ответа на него не ждут.
    return {"jsonrpc": "2.0", "method": "session/update", "params": {"sessionId": session_id, "update": update}}


async def handle_connection(websocket) -> None:
    """Одно WebSocket-подключение = одно ACP-соединение со своими сессиями."""
    sessions = {}  # session_id -> history

    async for raw in websocket:  # каждое текстовое сообщение — один JSON-RPC запрос
        request = json.loads(raw)
        print("←", request)
        method, params = request["method"], request.get("params", {})

        if method == "initialize":
            result = {"protocolVersion": 1, "agentCapabilities": {},
                      "agentInfo": {"name": "todo-harness", "version": "0.1.0"}}

        elif method == "session/new":
            session_id = uuid.uuid4().hex
            sessions[session_id] = []
            result = {"sessionId": session_id}

        elif method == "session/prompt":
            session_id = params["sessionId"]
            text = "".join(block.get("text", "") for block in params["prompt"])
            events = []
            # run_turn — обычная (не async) функция, и она долго ждёт модель.
            # to_thread запускает её в отдельном потоке, чтобы сервер не «замёрз».
            await asyncio.to_thread(run_turn, brain, store, sessions[session_id], text,
                                    lambda kind, data: events.append((kind, data)))
            for kind, data in events:
                await websocket.send(json.dumps(to_session_update(session_id, kind, data), ensure_ascii=False))
            result = {"stopReason": "end_turn"}

        else:
            error = {"code": -32601, "message": f"Method not found: {method}"}
            await websocket.send(json.dumps({"jsonrpc": "2.0", "id": request.get("id"), "error": error}))
            continue

        # Ответ: тот же id, что в запросе, — так клиент поймёт, на что это ответ.
        response = {"jsonrpc": "2.0", "id": request["id"], "result": result}
        print("→", response)
        await websocket.send(json.dumps(response, ensure_ascii=False))


async def main() -> None:
    async with serve(handle_connection, "127.0.0.1", 8765) as server:
        print("ACP-сервер слушает ws://127.0.0.1:8765/acp")
        await server.serve_forever()


asyncio.run(main())