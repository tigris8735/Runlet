from database import execute, execute_returning, fetchone  # импортируем нужные функции базы


def get_balance(user_id):  # возвращает текущий баланс пользователя
    row = fetchone("select credits from users where id = %s", (user_id,))  # ищем пользователя по id
    if not row:  # если пользователя нет
        return None  # возвращаем none 
    return row["credits"]  # возвращаем число кредитов


def add_credits(user_id, amount, reason="topup"):  # пополняет баланс и пишет в историю
    if amount <= 0:  # защита от отрицательного или нулевого пополнения
        return False, "сумма пополнения должна быть больше нуля"  # возвращаем ошибку
    row = execute_returning("update users set credits = credits + %s where id = %s returning credits", (amount, user_id))  # атомарно увеличиваем баланс
    if not row:  # если пользователь не найден
        return False, "пользователь не найден"  # возвращаем ошибку
    execute("insert into transactions (user_id, amount, reason) values (%s, %s, %s)", (user_id, amount, reason))  # пишем запись в историю
    return True, row["credits"]  # возвращаем успех и новый баланс


def spend_credits(user_id, amount, function_id=None):  # списывает кредиты если их хватает
    if amount <= 0:  # защита от отрицательного или нулевого списания
        return False, "сумма списания должна быть больше нуля", None  # возвращаем ошибку
    row = execute_returning("update users set credits = credits - %s where id = %s and credits >= %s returning credits", (amount, user_id, amount))  # атомарно списываем только если хватает
    if not row:  # если строка не обновилась (не хватает кредитов или юзера нет)
        return False, "недостаточно кредитов или пользователь не найден", None  # возвращаем ошибку
    execute("insert into transactions (user_id, amount, reason, function_id) values (%s, %s, %s, %s)", (user_id, -amount, "call", function_id))  # пишем в историю отрицательную сумму
    return True, "", row["credits"]  # возвращаем успех и новый баланс