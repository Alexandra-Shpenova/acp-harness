"""Харнес как ACP-сервис на официальном SDK.

Запуск:  python server.py     → ws://127.0.0.1:8765/acp
"""

import uuid

import uvicorn
from acp import PROTOCOL_VERSION, InitializeResponse, NewSessionResponse, PromptResponse
from acp.schema import (
    AgentMessageChunk,
    Implementation,
    PermissionOption,
    TextContentBlock,
    ToolCallProgress,
    ToolCallStart,
    ToolCallUpdate,
)
from acp.ws.server import handle_websocket
from dotenv import load_dotenv
from starlette.applications import Starlette
from starlette.routing import WebSocketRoute

from app.todo_store import TodoStore
from harness.claude_brain import ClaudeBrain
from harness.loop import run_turn

load_dotenv()
store = TodoStore("todos.json")
brain = ClaudeBrain()


class TodoAgent:
    """ACP-агент. SDK сам разбирает JSON и вызывает нужный метод:
    initialize → initialize(), session/new → new_session(), session/prompt → prompt()."""

    def __init__(self, conn) -> None:
        self.conn = conn      # соединение с клиентом: через него шлём уведомления
        self.sessions = {}    # session_id -> history

    async def initialize(self, protocol_version: int, **kwargs) -> InitializeResponse:
        return InitializeResponse(
            protocol_version=PROTOCOL_VERSION,
            agent_info=Implementation(name="todo-harness", version="0.2.0"),
        )

    async def new_session(self, cwd: str, **kwargs) -> NewSessionResponse:
        session_id = uuid.uuid4().hex
        self.sessions[session_id] = []
        return NewSessionResponse(session_id=session_id)

    async def prompt(self, session_id: str, prompt: list, **kwargs) -> PromptResponse:
        text = "".join(block.text for block in prompt if block.type == "text")

        async def report(kind: str, data: dict) -> None:
            # Каждое событие уходит клиенту СРАЗУ, пока агент ещё работает.
            if kind == "text":
                update = AgentMessageChunk(session_update="agent_message_chunk",
                                           content=TextContentBlock(type="text", text=data["text"]))
            elif kind == "tool_call":
                update = ToolCallStart(session_update="tool_call", tool_call_id=data["id"],
                                       title=data["name"], status="in_progress", raw_input=data["input"])
            else:
                update = ToolCallProgress(session_update="tool_call_update", tool_call_id=data["id"],
                                          status="completed" if data["ok"] else "failed",
                                          raw_output=data["result"])
            await self.conn.session_update(session_id=session_id, update=update)

        async def ask_permission(call_id: str, name: str, args: dict) -> bool:
            # Это ЗАПРОС от сервера к клиенту. Сервер ждёт, пока человек ответит.
            response = await self.conn.request_permission(
                session_id=session_id,
                tool_call=ToolCallUpdate(tool_call_id=call_id, title=f"{name}({args})"),
                options=[
                    PermissionOption(option_id="allow", name="Разрешить", kind="allow_once"),
                    PermissionOption(option_id="reject", name="Запретить", kind="reject_once"),
                ],
            )
            return response.outcome.outcome == "selected" and response.outcome.option_id == "allow"

        await run_turn(brain, store, self.sessions[session_id], text, report, ask_permission)
        return PromptResponse(stop_reason="end_turn")


async def acp_endpoint(websocket) -> None:
    # Новое WebSocket-подключение → новый TodoAgent. SDK сам гоняет JSON-RPC туда-обратно.
    await handle_websocket(TodoAgent, websocket)


app = Starlette(routes=[WebSocketRoute("/acp", acp_endpoint)])

if __name__ == "__main__":
    print("ACP-сервер (SDK) слушает ws://127.0.0.1:8765/acp")
    uvicorn.run(app, host="127.0.0.1", port=8765, log_level="warning")