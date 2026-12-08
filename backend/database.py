import psycopg2  # импортируем библиотеку для работы с postgres
import psycopg2.extras  # импортируем дополнения
from config import database_url  # импортируем строку подключения из config


def get_connection():  # функция создает новое подключение к базе
    conn = psycopg2.connect(database_url)  # подключаемся к neon по строке из config
    return conn  # возвращаем готовое подключение


def execute(query, params=None):  # выполняет запрос без возврата строк
    conn = get_connection()  # открываем новое подключение
    try:  # пытаемся выполнить запрос
        with conn.cursor() as cur:  # открываем курсор через with (закроется сам)
            cur.execute(query, params)  # выполняем запрос с подстановкой параметров
        conn.commit()  # фиксируем изменения в базе
    finally:  # в любом случае (даже если ошибка)
        conn.close()  # закрываем подключение чтобы не текло


def fetchone(query, params=None):  # возвращает одну строку или none
    conn = get_connection()  # открываем новое подключение
    try:  # пытаемся выполнить запрос
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:  # курсор возвращает dict
            cur.execute(query, params)  # выполняем запрос
            row = cur.fetchone()  # забираем одну строку
            return row  # возвращаем dict
    finally:  # в любом случае
        conn.close()  # закрываем подключение


def fetchall(query, params=None):  # возвращает список строк
    conn = get_connection()  # открываем новое подключение
    try:  # пытаемся выполнить запрос
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:  # курсор возвращает dict
            cur.execute(query, params)  # выполняем запрос
            rows = cur.fetchall()  # забираем все строки
            return rows  # возвращаем список dict
    finally:  # в любом случае
        conn.close()  # закрываем подключение

def execute_returning(query, params=None):  # выполняет запрос и возвращает одну строку 
    conn = get_connection()  # открываем новое подключение
    try:  # пытаемся выполнить запрос
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:  # курсор возвращает dict
            cur.execute(query, params)  # выполняем запрос 
            row = cur.fetchone()  # забираем строку которую вернул returning
        conn.commit()  # фиксируем изменения
        return row  # возвращаем строку (или none если returning ничего не вернул)
    finally:  # в любом случае
        conn.close()  # закрываем подключение

def init_db():  # создает таблицы если их еще нет
    execute("""
        create table if not exists users (
            id serial primary key,
            email text unique not null,
            password text not null default '',
            credits integer not null default 10,
            created_at timestamp not null default now()
        )
    """)  # таблица пользователей с 10 стартовыми кредитами
    execute("""
        create table if not exists functions (
            id serial primary key,
            user_id integer not null references users(id) on delete cascade,
            name text not null,
            description text,
            code text not null,
            price integer not null default 1,
            created_at timestamp not null default now()
        )
    """)  # таблица функций пользователя
    execute("""
        create table if not exists calls (
            id serial primary key,
            function_id integer not null references functions(id) on delete cascade,
            user_id integer not null references users(id) on delete cascade,
            input_data text,
            output_data text,
            status text not null,
            created_at timestamp not null default now()
        )
    """)  # таблица истории вызовов

    # ВОТ ЭТОТ БЛОК МЫ ДОБАВИЛИ:
    execute("""
        create table if not exists transactions (
            id serial primary key,
            user_id integer not null references users(id) on delete cascade,
            amount integer not null,
            reason text not null,
            function_id integer references functions(id) on delete set null,
            created_at timestamp not null default now()
        )
    """)  # таблица истории изменения баланса (пополнения и списания)

    print("таблицы созданы или уже существовали")  # сообщение что база готова