from fastapi import APIRouter, HTTPException  # импортируем apirouter и http-исключение
from pydantic import BaseModel, EmailStr  # импортируем базовую модель и тип email
from database import execute, fetchone  # импортируем функции работы с базой

router = APIRouter(prefix="/users", tags=["users"])  # создаем роутер с префиксом /users


class LoginBody(BaseModel):  # модель тела запроса для входа или регистрации
    email: EmailStr  # email пользователя с автоматической валидацией


@router.post("/login")  # обрабатываем post запрос на /users/login
def login(body: LoginBody):  # ищет пользователя по email или создает нового
    email = str(body.email).lower()  # приводим email к нижнему регистру для единообразия
    user = fetchone("select id, email, credits from users where email = %s", (email,))  # ищем пользователя по email
    if user:  # если пользователь уже есть
        return {"id": user["id"], "email": user["email"], "credits": user["credits"], "is_new": False}  # возвращаем его с флагом что он не новый
    execute("insert into users (email) values (%s)", (email,))  # создаем нового пользователя (10 кредитов по умолчанию)
    new_user = fetchone("select id, email, credits from users where email = %s", (email,))  # забираем созданную запись
    execute("insert into transactions (user_id, amount, reason) values (%s, %s, %s)", (new_user["id"], 10, "signup"))  # пишем в историю стартовый бонус
    return {"id": new_user["id"], "email": new_user["email"], "credits": new_user["credits"], "is_new": True}  # возвращаем нового пользователя


@router.get("/{user_id}")  # обрабатываем get запрос на /users/{user_id}
def get_user(user_id: int):  # возвращает информацию о пользователе
    user = fetchone("select id, email, credits, created_at from users where id = %s", (user_id,))  # ищем пользователя по id
    if not user:  # если пользователя нет
        raise HTTPException(status_code=404, detail="пользователь не найден")  # возвращаем 404
    return user  # возвращаем данные пользователя