import multiprocessing  # для запуска кода в отдельном процессе
import math  # математические функции
import json  # работа с json
import time  # работа со временем
import random  # случайные числа
import datetime  # работа с датами
import collections  # расширенные структуры данных
import http  # http-статусы и базовые исключения
import os  # для получения переменных окружения
import urllib.parse  # разбор url-адресов
import urllib.request  # стандартный urllib (для обертки)
import socket  # для резолвинга хоста в ip
import ipaddress  # для проверки ip-адресов
from security.ast_validator import validate_code  # наш валидатор
from security import limits  # константы лимитов
import time
import random
import datetime
import collections
import http

# Получаем домен нашего бэкенда из переменной окружения Render (или ставим заглушку)
# На Render переменная RENDER_EXTERNAL_HOSTNAME автоматически содержит ваш домен
API_DOMAIN = os.getenv("RENDER_EXTERNAL_HOSTNAME", "runlet-backend.onrender.com")

# --- БЕЗОПАСНАЯ ОБЕРТКА ДЛЯ СЕТЕВЫХ ЗАПРОСОВ ---
class SafeRequest(urllib.request.Request):
    """обертка для Request, чтобы пользователь мог передавать заголовки и метод"""
    pass

class SafeUrllib:
    """обертка над urllib, которая разрешает запросы только к api платформы"""
    Request = SafeRequest

    @staticmethod
    def urlopen(url, data=None, timeout=5, *args, **kwargs):
        """безопасный urlopen"""
        # извлекаем строку url если передали объект Request
        url_str = url.full_url if isinstance(url, urllib.request.Request) else url
        
        # 1. парсим url
        parsed = urllib.parse.urlparse(url_str)
        
        # 2. проверяем схему (только http и https)
        if parsed.scheme not in {"http", "https"}:
            raise ValueError(f"схема '{parsed.scheme}' запрещена. разрешены только http и https")
        
        # 3. проверяем хост (только наш домен)
        host = parsed.hostname or ""
        if host != API_DOMAIN:
            raise ValueError(f"хост '{host}' запрещен. разрешены только: {API_DOMAIN}")
        
        # 4. резолвим хост и проверяем ip (защита от dns rebinding)
        try:
            resolved_ip = socket.gethostbyname(host)
        except socket.gaierror:
            raise ValueError(f"не удалось разрешить хост '{host}'")
            
        ip = ipaddress.ip_address(resolved_ip)
        # запрещаем локальные, приватные и служебные адреса
        if ip.is_loopback or ip.is_private or ip.is_link_local:
            raise ValueError(f"запрос к приватному ip '{resolved_ip}' запрещен")
        
        # 5. отключаем автоматические редиректы (безопасность)
        kwargs['allow_redirects'] = False
        
        # 6. выполняем оригинальный запрос
        return urllib.request.urlopen(url, data, timeout, *args, **kwargs)

# создаем объект, который будет доступен пользователю
safe_urllib = SafeUrllib()
# ------------------------------------------------

def _child_worker(code, func_name, input_data, result_queue):
    try:
        import resource
        mem_bytes = limits.memory_limit_mb * 1024 * 1024
        resource.setrlimit(resource.RLIMIT_AS, (mem_bytes, mem_bytes))
        cpu = limits.timeout_seconds
        resource.setrlimit(resource.RLIMIT_CPU, (cpu, cpu + 1))
    except Exception:
        pass
    
    safe_globals = {  # словарь разрешенных глобальных имен
        "__builtins__": {},  # пустые встроенные функции python
        # базовые встроенные функции
        "abs": abs, "min": min, "max": max, "sum": sum, "len": len,
        "range": range, "int": int, "float": float, "str": str,
        "bool": bool, "list": list, "dict": dict, "tuple": tuple,
        "set": set, "round": round, "sorted": sorted, "enumerate": enumerate,
        "zip": zip, "pow": pow, "reversed": reversed, "any": any, "all": all,
        
        # РАЗРЕШЕННЫЕ БИБЛИОТЕКИ :
        "math": math,
        "json": json,
        "time": time,               
        "random": random,           
        "datetime": datetime,       
        "collections": collections, 
        "http": http,               
        "urllib": safe_urllib,      
    }
    
    try:
        exec(code, safe_globals)
        func = safe_globals.get(func_name)
        if func is None:
            result_queue.put({"ok": False, "error": f"функция {func_name} не найдена"})
            return
        result = func(input_data)
        result_queue.put({"ok": True, "result": result})
    except Exception as e:
        result_queue.put({"ok": False, "error": str(e)})


def run_user_function(code, func_name, input_data):
    ok, error = validate_code(code)
    if not ok:
        return {"ok": False, "error": f"код отклонен: {error}"}
    
    try:
        ctx = multiprocessing.get_context("spawn")
        result_queue = ctx.Queue()
        p = ctx.Process(target=_child_worker, args=(code, func_name, input_data, result_queue))
        p.start()
        p.join(limits.timeout_seconds)
        
        if p.is_alive():
            p.terminate()
            p.join(1)
            if p.is_alive():
                p.kill()
            return {"ok": False, "error": "превышен лимит времени"}
            
        if result_queue.empty():
            return {"ok": False, "error": "процесс завершился без результата"}
            
        return result_queue.get()
    except Exception as e:
        return {"ok": False, "error": f"ошибка запуска процесса: {str(e)}"}