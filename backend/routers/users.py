import hashlib  # импортируем модуль для хеширования паролей
from fastapi import APIRouter, HTTPException  # импортируем apirouter и http-исключение
from pydantic import BaseModel, EmailStr  # импортируем базовую модель и тип email
from database import execute, fetchone  # импортируем функции работы с базой

router = APIRouter(prefix="/users", tags=["users"])  # создаем роутер с префиксом /users


class AuthBody(BaseModel):  # модель тела запроса для входа и регистрации
    email: EmailStr  # email пользователя
    password: str  # пароль пользователя


def hash_password(password):  # функция превращает пароль в хеш
    return hashlib.sha256(password.encode()).hexdigest()  # возвращаем хеш строки


@router.post("/register")  # обрабатываем регистрацию на /users/register
def register(body: AuthBody):  # создает нового пользователя
    email = str(body.email).lower()  # приводим email к нижнему регистру
    if len(body.password) < 4:  # проверяем что пароль не слишком короткий
        raise HTTPException(status_code=400, detail="пароль должен быть не короче 4 символов")  # возвращаем 400
    existing = fetchone("select id from users where email = %s", (email,))  # ищем пользователя по email
    if existing:  # если пользователь уже есть
        raise HTTPException(status_code=400, detail="пользователь с таким email уже существует")  # возвращаем 400
    pwd_hash = hash_password(body.password)  # хешируем пароль
    execute("insert into users (email, password) values (%s, %s)", (email, pwd_hash))  # сохраняем нового пользователя
    new_user = fetchone("select id, email, credits from users where email = %s", (email,))  # забираем созданную запись
    execute("insert into transactions (user_id, amount, reason) values (%s, %s, %s)", (new_user["id"], 10, "signup"))  # пишем в историю стартовый бонус
    return {"id": new_user["id"], "email": new_user["email"], "credits": new_user["credits"]}  # возвращаем данные


@router.post("/login")  # обрабатываем вход на /users/login
def login(body: AuthBody):  # ищет пользователя по email и паролю
    email = str(body.email).lower()  # приводим email к нижнему регистру
    pwd_hash = hash_password(body.password)  # хешируем введенный пароль
    user = fetchone("select id, email, password, credits from users where email = %s", (email,))  # ищем пользователя по email
    if not user or user["password"] != pwd_hash:  # если юзера нет или пароли не совпали
        raise HTTPException(status_code=401, detail="неверный email или пароль")  # возвращаем 401
    return {"id": user["id"], "email": user["email"], "credits": user["credits"]}  # возвращаем данные без пароля


@router.get("/{user_id}")  # обрабатываем get запрос на /users/{user_id}
def get_user(user_id: int):  # возвращает информацию о пользователе
    user = fetchone("select id, email, credits, created_at from users where id = %s", (user_id,))  # ищем пользователя по id
    if not user:  # если пользователя нет
        raise HTTPException(status_code=404, detail="пользователь не найден")  # возвращаем 404
    return user  # возвращаем данные пользователя