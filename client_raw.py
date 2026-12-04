"""ACP-клиент «голыми руками»: показывает каждое сообщение, которое идёт по сети.

Запуск (сервер должен работать):  python client_raw.py
"""

import asyncio
import json

from websockets.asyncio.client import connect


async def main() -> None:
    async with connect("ws://127.0.0.1:8765/acp") as websocket:
        next_id = 0

        async def call(method: str, params: dict) -> dict:
            """Отправить запрос и читать всё подряд, пока не придёт ответ с нашим id."""
            nonlocal next_id
            next_id += 1
            request = {"jsonrpc": "2.0", "id": next_id, "method": method, "params": params}
            print("\n→", json.dumps(request, ensure_ascii=False))
            await websocket.send(json.dumps(request, ensure_ascii=False))
            while True:
                message = json.loads(await websocket.recv())
                print("←", json.dumps(message, ensure_ascii=False))
                if message.get("id") == next_id:
                    return message.get("result") or message.get("error")

        await call("initialize", {"protocolVersion": 1, "clientCapabilities": {}})
        session = await call("session/new", {"cwd": ".", "mcpServers": []})

        while True:
            # input() в отдельном потоке — пока вы думаете, клиент продолжает отвечать на ping
            text = (await asyncio.to_thread(input, "\nвы: ")).strip()
            if not text:
                break
            await call("session/prompt", {
                "sessionId": session["sessionId"],
                "prompt": [{"type": "text", "text": text}],
            })


asyncio.run(main())