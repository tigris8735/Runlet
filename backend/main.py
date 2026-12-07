import os  # импортируем модуль для чтения переменных окружения
from fastapi import FastAPI, Request  # импортируем класс приложения и объект запроса
from fastapi.middleware.cors import CORSMiddleware  # импортируем middleware для cors
from fastapi.responses import JSONResponse  # импортируем ответ в формате json
from database import init_db  # импортируем создание таблиц
from routers import functions, credits, execute, users  # импортируем все роутеры

app = FastAPI(title="Runlet", version="0.1.0")  # создаем приложение с названием и версией

allowed_origins = os.getenv("ALLOWED_ORIGINS", "https://runlet-frontend.onrender.com").split(",")  # читаем разрешенные домены из переменной или берем локальные по умолчанию

app.add_middleware(  # добавляем middleware cors к приложению
    CORSMiddleware,  # указываем какой именно middleware
    allow_origins=allowed_origins,  # список разрешенных доменов
    allow_credentials=True,  # разрешаем передавать куки и заголовки авторизации
    allow_methods=["*"],  # разрешаем все http-методы
    allow_headers=["*"],  # разрешаем любые заголовки
)  # конец настройки cors

@app.exception_handler(Exception)  # ловим все непойманные ошибки сервера
async def catch_all_exception(request: Request, exc: Exception):  # функция-обработчик
    origin = request.headers.get("Origin")  # получаем адрес с которого пришел запрос
    headers = {}  # создаем пустой словарь для заголовков
    if origin:  # если адрес есть
        headers["Access-Control-Allow-Origin"] = origin  # разрешаем этому адресу читать ответ
        headers["Access-Control-Allow-Credentials"] = "true"  # разрешаем куки
    return JSONResponse(  # возвращаем ответ
        status_code=500,  # с кодом 500 (внутренняя ошибка)
        content={"detail": f"внутренняя ошибка сервера: {str(exc)}"},  # с текстом реальной ошибки
        headers=headers  # и правильными заголовками cors
    )  # конец возврата

app.include_router(users.router)  # подключаем роутер пользователей
app.include_router(functions.router)  # подключаем роутер функций
app.include_router(credits.router)  # подключаем роутер кредитов
app.include_router(execute.router)  # подключаем роутер выполнения

@app.on_event("startup")  # регистрируем функцию которая выполнится при старте
def on_startup():  # создает таблицы если их нет
    init_db()  # вызываем инициализацию базы
    print("runlet запущен")  # пишем в консоль для наглядности

@app.get("/health")  # обрабатываем get запрос на /health
def health():  # простой эндпоинт для проверки что сервис жив
    return {"status": "ok"}  # всегда отвечаем ok