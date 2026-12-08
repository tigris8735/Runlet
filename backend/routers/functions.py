from fastapi import APIRouter, HTTPException  # импортируем apirouter и http-исключение
from pydantic import BaseModel  # импортируем базовую модель pydantic для тела запроса
from database import execute, fetchone, fetchall  # импортируем наши функции работы с базой
from security.ast_validator import validate_code  # импортируем валидатор кода

router = APIRouter(prefix="/functions", tags=["functions"])  # создаем роутер с префиксом /functions


class CreateFunctionBody(BaseModel):  # модель тела запроса для создания функции
    user_id: int  # id пользователя который создает функцию
    name: str  # имя функции внутри кода 
    description: str = ""  # описание для отображения в интерфейсе
    code: str  # код функции на python
    price: int = 1  # цена одного вызова в кредитах


class UpdateFunctionBody(BaseModel):  # модель тела запроса для обновления функции
    user_id: int  # id пользователя (для проверки прав)
    name: str  # новое имя функции
    description: str = ""  # новое описание
    code: str  # новый код функции
    price: int = 1  # новая цена


@router.post("")  # обрабатываем post запрос на /functions
def create_function(body: CreateFunctionBody):  # функция создания новой функции
    user = fetchone("select id from users where id = %s", (body.user_id,))  # ищем пользователя по id
    if not user:  # если пользователя нет
        raise HTTPException(status_code=404, detail="пользователь не найден")  # возвращаем 404
    ok, error = validate_code(body.code)  # прогоняем код через ast-валидатор
    if not ok:  # если валидатор отклонил код
        raise HTTPException(status_code=400, detail=f"код отклонен: {error}")  # возвращаем 400 с причиной
    existing = fetchone("select id from functions where user_id = %s and name = %s", (body.user_id, body.name))  # проверяем что имя не занято у этого пользователя
    if existing:  # если функция с таким именем уже есть
        raise HTTPException(status_code=400, detail="функция с таким именем уже существует")  # возвращаем 400
    execute("insert into functions (user_id, name, description, code, price) values (%s, %s, %s, %s, %s)", (body.user_id, body.name, body.description, body.code, body.price))  # вставляем функцию в базу
    created = fetchone("select id, user_id, name, description, code, price, created_at from functions where user_id = %s and name = %s", (body.user_id, body.name))  # забираем только что созданную запись
    return created  # возвращаем созданную функцию клиенту


@router.get("")  # обрабатываем get запрос на /functions
def list_functions(user_id: int):  # функция возвращает список функций пользователя
    rows = fetchall("select id, user_id, name, description, price, created_at from functions where user_id = %s order by id desc", (user_id,))  # забираем все функции пользователя
    return rows  # возвращаем список


@router.get("/{function_id}")  # обрабатываем get запрос на /functions/{id}
def get_function(function_id: int):  # функция возвращает одну функцию целиком
    row = fetchone("select id, user_id, name, description, code, price, created_at from functions where id = %s", (function_id,))  # ищем функцию по id
    if not row:  # если функции нет
        raise HTTPException(status_code=404, detail="функция не найдена")  # возвращаем 404
    return row  # возвращаем функцию


@router.put("/{function_id}")  # обрабатываем put запрос на /functions/{id}
def update_function(function_id: int, body: UpdateFunctionBody):  # функция обновления существующей функции
    row = fetchone("select id, user_id from functions where id = %s", (function_id,))  # ищем функцию по id
    if not row:  # если функции нет
        raise HTTPException(status_code=404, detail="функция не найдена")  # возвращаем 404
    if row["user_id"] != body.user_id:  # если функция принадлежит другому пользователю
        raise HTTPException(status_code=403, detail="нельзя редактировать чужую функцию")  # возвращаем 403
    ok, error = validate_code(body.code)  # прогоняем новый код через валидатор
    if not ok:  # если валидатор отклонил код
        raise HTTPException(status_code=400, detail=f"код отклонен: {error}")  # возвращаем 400
    existing = fetchone("select id from functions where user_id = %s and name = %s and id != %s", (body.user_id, body.name, function_id))  # проверяем что новое имя не занято другой функцией
    if existing:  # если имя занято
        raise HTTPException(status_code=400, detail="функция с таким именем уже существует")  # возвращаем 400
    execute("update functions set name=%s, description=%s, code=%s, price=%s where id=%s", (body.name, body.description, body.code, body.price, function_id))  # обновляем данные в базе
    return {"ok": True}  # возвращаем успех


@router.delete("/{function_id}")  # обрабатываем delete запрос на /functions/{id}
def delete_function(function_id: int, user_id: int):  # функция удаляет функцию пользователя
    row = fetchone("select id, user_id from functions where id = %s", (function_id,))  # ищем функцию по id
    if not row:  # если функции нет
        raise HTTPException(status_code=404, detail="функция не найдена")  # возвращаем 404
    if row["user_id"] != user_id:  # если функция принадлежит другому пользователю
        raise HTTPException(status_code=403, detail="нельзя удалить чужую функцию")  # возвращаем 403
    execute("delete from functions where id = %s", (function_id,))  # удаляем функцию из базы
    return {"ok": True}  # подтверждаем удаление