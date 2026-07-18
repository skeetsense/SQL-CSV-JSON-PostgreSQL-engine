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



# Простой SELECT
print(parse(tokenize("SELECT name, age FROM users.csv WHERE age > 20")))

# JOIN с фильтрацией
print(parse(tokenize("SELECT * FROM sales.csv INNER JOIN pizzas.csv ON sales.pizza_id = pizzas.pizza_id WHERE price > 500")))

# GROUP BY с агрегацией
print(parse(tokenize("SELECT stack, COUNT(name) FROM users.csv GROUP BY stack ORDER BY stack ASC")))

# ORDER BY с LIMIT
print(parse(tokenize("SELECT name, salary FROM users.csv ORDER BY salary DESC LIMIT 3")))

# Нет колонок
print(parse(tokenize("SELECT FROM users.csv")))

# Несуществующий файл
print(parse(tokenize("SELECT * FROM non_existent_file.csv")))

# Висячая запятая
print(parse(tokenize("SELECT name, FROM users.csv")))

# Неверный JOIN
print(parse(tokenize("SELECT * FROM sales.csv INNER JOIN pizzas.csv ON sales.pizza_id = pizzas.pizza_id WHERE nonexistent_column > 100")))

# Перед запуском убедись, что таблица users создана в sk33t_db:
# CREATE TABLE users (name TEXT, age INT, stack TEXT, salary INT, city TEXT);
# INSERT INTO users VALUES ('John', 26, 'Java', 80000, 'NY'), ('Vlad', 18, 'Python', 60000, 'SPB'), ('Mike', 30, 'Java', 90000, 'MSK');

# Простой запрос к PostgreSQL
print(parse(tokenize("SELECT * FROM users_pg WHERE age > 20")))

# JOIN между CSV и PostgreSQL (если sales в CSV, а pizzas в PostgreSQL — настрой конфиг)
print(parse(tokenize("SELECT * FROM sales.csv INNER JOIN pizzas_pg ON sales.pizza_id = pizzas_pg.pizza_id")))
