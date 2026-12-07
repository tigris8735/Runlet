from dotenv import load_dotenv  # импортируем функцию загрузки .env файла
load_dotenv()  # загружаем переменные из .env файла 
import os  # импортируем модуль для чтения переменных окружения

database_url = os.getenv("DATABASE_URL")  # читаем строку подключения к neon из переменной окружения

if not database_url:  # проверяем что переменная вообще есть
    raise ValueError("не задана переменная окружения DATABASE_URL")  # падаем с понятным сообщением