// адрес бэкенда - на локалке это localhost, на render поменяй на свой url после деплоя
const apiUrl = window.location.hostname.includes("localhost") || window.location.hostname === "127.0.0.1"
    ? "http://localhost:8000"  // локальная разработка - бэкенд на 8000 порту
    : "https://ВАШ-БЭКЕНД.onrender.com"  // после деплоя поменяй на свой url

// функция сохраняет пользователя в localStorage браузера
function setUser(user) {
    localStorage.setItem("runlet_user", JSON.stringify(user))  // превращаем объект в строку и кладем в хранилище
}

// функция читает пользователя из localStorage
function getUser() {
    const raw = localStorage.getItem("runlet_user")  // забираем строку из хранилища
    if (!raw) return null  // если пусто - значит никто не вошел
    return JSON.parse(raw)  // превращаем строку обратно в объект
}

// функция выхода - стирает пользователя и уводит на страницу входа
function logout() {
    localStorage.removeItem("runlet_user")  // удаляем запись
    window.location.href = "login.html"  // переходим на страницу входа
}

// универсальная функция запроса к api - используется всеми страницами
async function apiRequest(method, path, body) {
    const options = {  // опции для fetch
        method: method,  // http-метод
        headers: { "Content-Type": "application/json" },  // говорим что отправляем json
    }
    if (body !== undefined) {  // если есть тело запроса
        options.body = JSON.stringify(body)  // превращаем объект в json-строку
    }
    const res = await fetch(apiUrl + path, options)  // отправляем запрос и ждем ответа
    const data = await res.json()  // читаем ответ как json
    if (!res.ok) {  // если статус не 200-299
        const msg = data.detail || data.error || "ошибка запроса"  // достаем текст ошибки
        throw new Error(msg)  // бросаем ошибку наверх
    }
    return data  // возвращаем данные клиенту
}

// обертки для удобства - чтобы не писать apiRequest("GET", ...) каждый раз
function apiGet(path) { return apiRequest("GET", path) }  // get запрос
function apiPost(path, body) { return apiRequest("POST", path, body) }  // post запрос
function apiDelete(path) { return apiRequest("DELETE", path) }  // delete запрос