import multiprocessing  # для запуска кода в отдельном процессе
import math  # математические функции для пользователя
import json  # работа с json для пользователя
from security.ast_validator import validate_code  # наш валидатор
from security import limits  # константы лимитов


def _child_worker(code, func_name, input_data, result_queue):  # функция которая работает в дочернем процессе
    try:  # пытаемся применить лимиты (это только linux/mac)
        import resource  # модуль управления ресурсами процесса
        mem_bytes = limits.memory_limit_mb * 1024 * 1024  # переводим мегабайты в байты
        resource.setrlimit(resource.RLIMIT_AS, (mem_bytes, mem_bytes))  # ограничиваем память
        cpu = limits.timeout_seconds  # берем таймаут как лимит cpu
        resource.setrlimit(resource.RLIMIT_CPU, (cpu, cpu + 1))  # ограничиваем cpu время
    except Exception:  # если не получилось (например windows)
        pass  # пропускаем, таймаут все равно сработает в родителе
    safe_globals = {  # словарь разрешенных глобальных имен
        "__builtins__": {},  # пустые встроенные функции python
        "abs": abs,  # разрешаем abs
        "min": min,  # разрешаем min
        "max": max,  # разрешаем max
        "sum": sum,  # разрешаем sum
        "len": len,  # разрешаем len
        "range": range,  # разрешаем range
        "int": int,  # разрешаем int
        "float": float,  # разрешаем float
        "str": str,  # разрешаем str
        "bool": bool,  # разрешаем bool
        "list": list,  # разрешаем list
        "dict": dict,  # разрешаем dict
        "tuple": tuple,  # разрешаем tuple
        "set": set,  # разрешаем set
        "round": round,  # разрешаем round
        "sorted": sorted,  # разрешаем sorted
        "enumerate": enumerate,  # разрешаем enumerate
        "zip": zip,  # разрешаем zip
        "pow": pow,  # разрешаем pow
        "reversed": reversed,  # разрешаем reversed
        "any": any,  # разрешаем any
        "all": all,  # разрешаем all
        "math": math,  # даем доступ к math
        "json": json,  # даем доступ к json
    }  # конец словаря safe_globals
    try:  # пытаемся выполнить код
        exec(code, safe_globals)  # выполняем код пользователя
        func = safe_globals.get(func_name)  # ищем функцию по имени
        if func is None:  # если функции нет
            result_queue.put({"ok": False, "error": f"функция {func_name} не найдена"})  # пишем ошибку
            return  # выходим
        result = func(input_data)  # вызываем функцию с входными данными
        result_queue.put({"ok": True, "result": result})  # отправляем результат
    except Exception as e:  # если внутри кода ошибка
        result_queue.put({"ok": False, "error": str(e)})  # отправляем текст ошибки


def run_user_function(code, func_name, input_data):  # публичная функция для вызова кода
    ok, error = validate_code(code)  # сначала проверяем код
    if not ok:  # если проверка не прошла
        return {"ok": False, "error": f"код отклонен: {error}"}  # возвращаем ошибку
    try:  # пытаемся получить контекст fork
        ctx = multiprocessing.get_context("fork")  # fork работает на linux
    except ValueError:  # если fork недоступен 
        ctx = multiprocessing.get_context("spawn")  # используем spawn
    result_queue = ctx.Queue()  # создаем очередь для результата
    p = ctx.Process(target=_child_worker, args=(code, func_name, input_data, result_queue))  # создаем процесс
    p.start()  # запускаем процесс
    p.join(limits.timeout_seconds)  # ждем не дольше таймаута
    if p.is_alive():  # если процесс все еще работает
        p.terminate()  # пробуем завершить мягко
        p.join(1)  # ждем еще одну секунду
        if p.is_alive():  # если все еще жив
            p.kill()  # убиваем жестко
        return {"ok": False, "error": "превышен лимит времени"}  # возвращаем ошибку таймаута
    if result_queue.empty():  # если очередь пуста
        return {"ok": False, "error": "процесс завершился без результата"}  # значит упал
    return result_queue.get()  # забираем и возвращаем результат