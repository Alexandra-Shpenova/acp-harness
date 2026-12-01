from app.todo_store import TodoStore

store = TodoStore("todos.json")
store.add("купить молоко")
store.add("дочитать про ACP")
store.complete(1)

for task in store.list_tasks():
    mark = "x" if task.done else " "
    print(f"#{task.id} [{mark}] {task.title}")

#print(store.delete(2))   # должна напечататься удалённая задача
#store.delete(999)        # должна упасть ошибка KeyError: 'Задачи #999 нет'