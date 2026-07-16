import csv, json
from utils import read_data, process_rows, hash_join
# обработка join
# заменяем открытие файла
# ну и заменяем огромные блоки кода в csv, json(where, no where) на одну функцию
from parser import parse, tokenize
# Лексер, парсер

# основная исполняющая функция
def execute(parced_query: dict) -> None:

    if 'error' in parced_query :
        return parced_query
    # если ошибка на уровне лексера/парсера

    # определяем откуда брать данные(таблица)
    if 'join' in parced_query:
        table = parced_query['join']['main_table']
    else:
        table = parced_query['main_table']

    # читаем csv или json
    data = read_data(table)
    if isinstance(data, dict) and 'error' in data:
        return data

    if data is None:
        return {'error': 'Файл пуст или не поддерживается'}

    # если есть join
    if 'join' in parced_query:
        join_table = parced_query['join']['join_table']
        left_key = parced_query['join']['left_key'].split('.')[1]
        right_key = parced_query['join']['right_key'].split('.')[1]

        join_data = read_data(join_table)
        if join_data is None:
            return {'error': 'Файл для JOIN не найден или пуст'}

        data = hash_join(data, join_data, left_key, right_key)
        if isinstance(data, dict) and 'error' in data:
            return data

    return process_rows(data, parced_query)



# 1. Простой INNER JOIN (должен склеить две таблицы)
print(execute(parse(tokenize("SELECT * FROM sales.csv INNER JOIN empty_file.csv ON sales.pizza_id = empty_file.pizza_id"))))
