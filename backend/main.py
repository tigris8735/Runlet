import os  # импортируем модуль для чтения переменных окружения
from fastapi import FastAPI  # импортируем класс приложения fastapi
from fastapi.middleware.cors import CORSMiddleware  # импортируем middleware для cors
from database import init_db  # импортируем создание таблиц
from routers import functions, credits, execute, users  # импортируем все роутеры

app = FastAPI(title="Runlet", version="0.1.0")  # создаем приложение с названием и версией

allowed_origins = os.getenv("ALLOWED_ORIGINS", "http://localhost:8000,http://127.0.0.1:8000,http://localhost:3000").split(",")  # читаем разрешенные домены из переменной или берем локальные по умолчанию

app.add_middleware(  # добавляем middleware cors к приложению
    CORSMiddleware,  # указываем какой именно middleware
    allow_origins=allowed_origins,  # список разрешенных доменов
    allow_credentials=True,  # разрешаем передавать куки и заголовки авторизации
    allow_methods=["*"],  # разрешаем все http-методы (get, post, delete...)
    allow_headers=["*"],  # разрешаем любые заголовки
)  # конец настройки cors

app.include_router(users.router)  # подключаем роутер пользователей
app.include_router(functions.router)  # подключаем роутер функций
app.include_router(credits.router)  # подключаем роутер кредитов
app.include_router(execute.router)  # подключаем роутер выполнения


@app.on_event("startup")  # регистрируем функцию которая выполнится при старте приложения
def on_startup():  # создает таблицы если их нет
    init_db()  # вызываем инициализацию базы при каждом запуске
    print("runlet запущен")  # пишем в консоль для наглядности


@app.get("/health")  # обрабатываем get запрос на /health
def health():  # простой эндпоинт для проверки что сервис жив
    return {"status": "ok"}  # всегда отвечаем ok