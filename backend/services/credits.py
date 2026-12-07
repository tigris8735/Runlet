from fastapi import APIRouter, HTTPException  # импортируем apirouter и http-исключение
from pydantic import BaseModel  # импортируем базовую модель pydantic для тела запроса
from database import fetchall  # импортируем функцию чтения списка строк из базы
from services.credits import get_balance, add_credits  # импортируем наши функции работы с кредитами

router = APIRouter(prefix="/credits", tags=["credits"])  # создаем роутер с префиксом /credits

max_topup_per_call = 100  # максимальная сумма одного пополнения (заглушка вместо реальной оплаты)


class TopupBody(BaseModel):  # модель тела запроса для пополнения
    amount: int  # сколько кредитов добавить


@router.get("/{user_id}")  # обрабатываем get запрос на /credits/{user_id}
def read_balance(user_id: int):  # возвращает текущий баланс
    balance = get_balance(user_id)  # получаем баланс через сервис
    if balance is None:  # если пользователя нет
        raise HTTPException(status_code=404, detail="пользователь не найден")  # возвращаем 404
    return {"user_id": user_id, "credits": balance}  # отдаем баланс в json


@router.post("/{user_id}/topup")  # обрабатываем post запрос на /credits/{user_id}/topup
def topup_balance(user_id: int, body: TopupBody):  # пополняет баланс (в мвп бесплатно)
    if body.amount <= 0:  # если сумма не положительная
        raise HTTPException(status_code=400, detail="сумма должна быть больше нуля")  # возвращаем 400
    if body.amount > max_topup_per_call:  # если больше лимита на один запрос
        raise HTTPException(status_code=400, detail=f"за один раз можно добавить не больше {max_topup_per_call} кредитов")  # возвращаем 400
    ok, result = add_credits(user_id, body.amount, reason="topup")  # пытаемся пополнить
    if not ok:  # если не получилось
        raise HTTPException(status_code=404, detail=result)  # возвращаем 404 с причиной
    return {"user_id": user_id, "credits": result}  # возвращаем новый баланс


@router.get("/{user_id}/history")  # обрабатываем get запрос на /credits/{user_id}/history
def read_history(user_id: int):  # возвращает последние 50 изменений баланса
    rows = fetchall("select id, amount, reason, function_id, created_at from transactions where user_id = %s order by id desc limit 50", (user_id,))  # читаем последние 50 транзакций
    return rows  # отдаем список