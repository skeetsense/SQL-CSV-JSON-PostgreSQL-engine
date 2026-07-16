import csv, json
from utils import read_data, process_rows, hash_join
# обработка join
# заменяем открытие файла
# ну и заменяем огромные блоки кода в csv, json(where, no where) на одну функцию
from parser import parse, tokenize
# Лексер, парсер

# основная исполняющая функция
def execute(parced_query: dict) -> None:
    # определяем откуда брать данные(таблица)
    if 'join' in parced_query:
        table = parced_query['join']['main_table']
    else:
        table = parced_query['main_table']

    # читаем csv или json
    data = read_data(table)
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

    return process_rows(data, parced_query)



# 1. Простой INNER JOIN (должен склеить две таблицы)
print(execute(parse(tokenize("SELECT * FROM sales.csv INNER JOIN pizzas.csv ON sales.pizza_id = pizzas.pizza_id"))))

# 2. JOIN с фильтрацией WHERE (только пиццы дороже 500)
print(execute(parse(tokenize("SELECT * FROM sales.csv INNER JOIN pizzas.csv ON sales.pizza_id = pizzas.pizza_id WHERE price > 500"))))

# 3. JOIN с сортировкой ORDER BY DESC (по цене)
print(execute(parse(tokenize("SELECT * FROM sales.csv INNER JOIN pizzas.csv ON sales.pizza_id = pizzas.pizza_id ORDER BY price DESC"))))

# 4. JOIN с LIMIT (только первые 2 строки)
print(execute(parse(tokenize("SELECT * FROM sales.csv INNER JOIN pizzas.csv ON sales.pizza_id = pizzas.pizza_id LIMIT 2"))))

# 5. JOIN с GROUP BY и агрегацией (суммарное количество продаж по каждой пицце)
print(execute(parse(tokenize("SELECT name, SUM(quantity) FROM sales.csv INNER JOIN pizzas.csv ON sales.pizza_id = pizzas.pizza_id GROUP BY name"))))
