import json  # импортируем модуль json для сохранения данных в виде текста
from fastapi import APIRouter, HTTPException  # импортируем apirouter и http-исключение
from pydantic import BaseModel  # импортируем базовую модель pydantic для тела запроса
from database import execute, fetchone  # импортируем функции работы с базой
from services.credits import spend_credits  # импортируем функцию списания кредитов
from services.executor import run_user_function  # импортируем безопасный запуск кода

router = APIRouter(prefix="/execute", tags=["execute"])  # создаем роутер с префиксом /execute


class ExecuteBody(BaseModel):  # модель тела запроса для вызова функции
    user_id: int  # id пользователя который вызывает 
    input_data: dict = {}  # входные данные для функции 


@router.post("/{function_id}")  # обрабатываем post запрос на /execute/{function_id}
def execute_function(function_id: int, body: ExecuteBody):  # выполняет функцию пользователя
    func = fetchone("select id, user_id, name, code, price from functions where id = %s", (function_id,))  # ищем функцию по id
    if not func:  # если функции нет
        raise HTTPException(status_code=404, detail="функция не найдена")  # возвращаем 404
    
    # списываем кредиты до запуска, чтобы нельзя было запустить бесконечный цикл бесплатно
    ok, err, new_balance = spend_credits(body.user_id, func["price"], function_id)  # списываем кредиты
    if not ok:  # если кредитов не хватило или пользователя нет
        raise HTTPException(status_code=402, detail=err)  # возвращаем 402 payment required
        
    # запускаем код в отдельном изолированном процессе
    result = run_user_function(func["code"], func["name"], body.input_data)  # запускаем код
    
    if result.get("ok"):  # если код выполнился без ошибок
        output = result.get("result")  # забираем результат работы функции
        # записываем успешный вызов в историю
        execute("insert into calls (function_id, user_id, input_data, output_data, status) values (%s, %s, %s, %s, %s)", (function_id, body.user_id, json.dumps(body.input_data), json.dumps(output, default=str), "success"))  # пишем в базу
        return {"ok": True, "result": output, "credits_left": new_balance}  # возвращаем результат и остаток кредитов
        
    else:  # если код упал или не уложился в таймаут
        err_msg = result.get("error", "неизвестная ошибка")  # забираем текст ошибки
        # записываем вызов с ошибкой в историю (кредиты все равно списаны так как попытка была)
        execute("insert into calls (function_id, user_id, input_data, output_data, status) values (%s, %s, %s, %s, %s)", (function_id, body.user_id, json.dumps(body.input_data), None, "error"))  # пишем в базу
        return {"ok": False, "error": err_msg, "credits_left": new_balance}  # возвращаем ошибку и остаток кредитов