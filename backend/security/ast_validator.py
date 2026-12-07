import ast  # импортируем модуль ast чтобы разбирать код в дерево

allowed_calls = {  # множество имен которые можно вызывать напрямую
    "abs", "min", "max", "sum", "len", "range",  # простые встроенные функции
    "int", "float", "str", "bool", "list", "dict",  # преобразования типов
    "tuple", "set", "round", "sorted", "enumerate",  # еще полезные функции
    "zip", "pow", "reversed", "any", "all",  # и последние нужные
}  # конец множества allowed_calls

forbidden_names = {  # имена которые нельзя использовать в коде
    "__builtins__",  # доступ к встроенным функциям запрещен
    "__import__",  # динамический импорт запрещен
    "eval",  # eval опасен для безопасности
    "exec",  # exec опасен для безопасности
    "compile",  # compile опасен для безопасности
    "open",  # доступ к файлам запрещен
    "globals",  # доступ к глобальным переменным запрещен
    "locals",  # доступ к локальным переменным запрещен
    "vars",  # аналог globals/locals
    "dir",  # интроспекция объектов
}  # конец множества forbidden_names

forbidden_nodes = (  # кортеж запрещенных типов узлов ast
    ast.Import,  # импорт модулей целиком
    ast.ImportFrom,  # импорт конкретных имен из модуля
    ast.Global,  # объявление глобальной переменной
    ast.Nonlocal,  # объявление nonlocal переменной
    ast.ClassDef,  # создание класса
    ast.Lambda,  # лямбда функция
    ast.Yield,  # генератор yield
    ast.YieldFrom,  # yield from
    ast.Await,  # await
    ast.AsyncFunctionDef,  # асинхронная функция
    ast.AsyncFor,  # асинхронный цикл for
    ast.AsyncWith,  # асинхронный with
    ast.Try,  # try/except может скрыть ошибки
    ast.Raise,  # явное выбрасывание исключения
    ast.With,  # менеджер контекста
    ast.Delete,  # удаление переменной
    ast.Starred,  # распаковка *args
)  # конец кортежа forbidden_nodes


def is_dunder(name):  # функция проверки что имя это dunder (обернуто __)
    return name.startswith("__") and name.endswith("__")  # true если имя так выглядит


def validate_code(code):  # главная функция проверки кода
    try:  # пытаемся разобрать код
        tree = ast.parse(code)  # парсим строку в дерево ast
    except SyntaxError as e:  # если синтаксическая ошибка
        return False, f"синтаксическая ошибка: {e}"  # возвращаем неудачу с текстом
    user_funcs = set()  # множество имен функций определенных пользователем
    for node in ast.walk(tree):  # обходим все узлы дерева
        if isinstance(node, ast.FunctionDef):  # если узел это определение функции
            user_funcs.add(node.name)  # запоминаем имя функции
    if len(user_funcs) == 0:  # если пользователь не определил ни одной функции
        return False, "код должен содержать хотя бы одну функцию"  # отклоняем
    for node in ast.walk(tree):  # снова обходим все узлы
        if isinstance(node, forbidden_nodes):  # если узел запрещенного типа
            return False, f"запрещенный узел: {type(node).__name__}"  # отклоняем
        if isinstance(node, ast.Name):  # если это обращение к имени
            if node.id in forbidden_names:  # если имя в черном списке
                return False, f"запрещенное имя: {node.id}"  # отклоняем
            if is_dunder(node.id):  # если имя выглядит как dunder
                return False, f"запрещенное dunder имя: {node.id}"  # отклоняем
        if isinstance(node, ast.Attribute):  # если это обращение к атрибуту
            if is_dunder(node.attr):  # если атрибут dunder
                return False, f"запрещенный dunder атрибут: {node.attr}"  # отклоняем
        if isinstance(node, ast.Call):  # если это вызов функции
            if isinstance(node.func, ast.Name):  # если вызывается по прямому имени
                name = node.func.id  # берем имя функции
                if name not in allowed_calls and name not in user_funcs:  # если не разрешено
                    return False, f"вызов не разрешен: {name}"  # отклоняем
    return True, ""  # если все ок возвращаем успех с пустой ошибкой