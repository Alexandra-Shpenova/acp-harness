"""ACP-клиент на официальном SDK.

Запуск:  python client.py            — обычный чат
         python client.py --trace    — плюс все JSON-сообщения «по проводу»
"""

import asyncio
import json
import sys

from acp import PROTOCOL_VERSION, connect_to_agent
from acp.schema import Implementation, TextContentBlock
from acp.ws import create_websocket_stream


class ConsoleClient:
    """Сторона клиента. Сервер вызывает эти методы по сети, SDK превращает JSON в вызов."""

    async def session_update(self, session_id: str, update, **kwargs) -> None:
        if update.session_update == "agent_message_chunk":
            print("агент:", update.content.text)
        elif update.session_update == "tool_call":
            print(f"  ⚙ {update.title}({update.raw_input})")
        elif update.session_update == "tool_call_update":
            print(f"    → {update.raw_output}")


def trace(event) -> None:
    arrow = "→" if event.direction.value == "outgoing" else "←"
    print(f"      {arrow} {json.dumps(event.message, ensure_ascii=False)}")


async def main() -> None:
    transport = await create_websocket_stream("ws://127.0.0.1:8765/acp")
    observers = [trace] if "--trace" in sys.argv else []
    conn = connect_to_agent(ConsoleClient(), transport, observers=observers)

    init = await conn.initialize(protocol_version=PROTOCOL_VERSION,
                                 client_info=Implementation(name="console-client", version="0.2.0"))
    print("Подключено к агенту:", init.agent_info.name)
    session = await conn.new_session(cwd=".", mcp_servers=[])

    while True:
        text = (await asyncio.to_thread(input, "\nвы: ")).strip()
        if not text:
            break
        result = await conn.prompt(session_id=session.session_id,
                                   prompt=[TextContentBlock(type="text", text=text)])
        print(f"(ход завершён: {result.stop_reason})")

    await conn.close()


asyncio.run(main())