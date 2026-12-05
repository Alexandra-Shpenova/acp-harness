import re

class RuleBrain:

    '''
    Притворяется моделью пока нет настоящей 
    '''
    def __init__(self) -> None:
        self.counter = 0

    async def respond(self, history: list) -> list:
        '''Получеает историю и возвращает ответ ассистента (список блоков)'''
        last = history[-1]["content"]

        if isinstance(last, list):
            results =  "\n".join(block["content"] for block in last)
            return [{'type':'text', 'text':'Готово:\n' + results}]
        text = last.lower()
        number = re.search(r"\d+", text)
        if text.startswith("добавь"):
            return [self._call("add_task", {"title": last[len("добавь"):].strip()})]
        if text.startswith("покажи"):
            return [self._call("list_tasks", {})]
        if text.startswith("сделала") and number:
            return [self._call("complete_task", {"task_id": int(number.group())})]
        if text.startswith("удали") and number:
            return [self._call("delete_task", {"task_id": int(number.group())})]
        
        return [{"type": "text", "text": "Я понимаю: «добавь …», «покажи задачи», «сделала N», «удали N» ."}]

    def _call(self, name: str, args: dict) -> dict:
        self.counter += 1
        return {"type": "tool_use", "id": f"call_{self.counter}", "name": name, "input": args}

    