import os

from anthropic import AsyncAnthropic

from harness.tools import TOOLS

SYSTEM_PROMPT = (
    "Ты помощник, который ведёт список задач пользователя. "
    "Все изменения делай только через инструменты. Отвечай коротко и по-русски."
)


class ClaudeBrain:
    """«Мозг» на настоящей модели. Интерфейс тот же, что у RuleBrain: respond(history) -> список блоков."""

    def __init__(self) -> None:
        self.client = AsyncAnthropic(
            api_key=os.environ["PLUSVIBE_API_KEY"],
            base_url=os.environ.get("API_BASE_URL", "https://plusvibeapi.ru"),
        )
        self.model = os.environ.get("MODEL", "claude-opus-5.5")

    async def respond(self, history: list) -> list:
        response = await self.client.messages.create(
            model=self.model,
            max_tokens=4096,
            system=SYSTEM_PROMPT,
            tools=TOOLS,
            messages=history,
        )
        # Ответ приходит объектами SDK — превращаем их в обычные словари, как у RuleBrain.
        return [block.model_dump(exclude_none=True) for block in response.content]