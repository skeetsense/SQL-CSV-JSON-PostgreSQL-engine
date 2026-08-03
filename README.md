# SQL-CSV-JSON-PostgreSQL Engine

Собственный SQL-подобный движок запросов к CSV, JSON файлам и BD PostgreSQL на Python.

## Что это такое?
Если у вас есть данные в Excel-таблицах (CSV), JSON-файлах или базе данных PostgreSQL,
этот инструмент позволяет задавать вопросы на языке запросов (SQL) и получать мгновенные ответы. 
Вам больше не нужно вручную фильтровать, сортировать и считать данные — движок сделает всё за вас.

## Поддержка PostgreSQL
Движок умеет работать с реальной базой данных. Настройки подключения хранятся в `DB_CONFIG`. 
Пример настройки для таблицы `users`:
```python
DB_CONFIG = {
    "users_pg": {
        'type': 'postgresql',
        'dbname': 'sk33t_db',
        'user': 'sk33t',
        'host': 'localhost',
        'table': 'users'
    }
    # где "users_pg" - название таблицы
}
```
После этого можно выполнять запросы: `SELECT * FROM users_pg WHERE age > 20`

## Возможности

- Поддержка SQL-подобного синтаксиса: `SELECT`, `FROM`, `WHERE`
- Логические операторы: `AND`, `OR`
- Операторы сравнения: `=`, `!=`, `>`, `<`, `>=`, `<=`
- Работа с CSV и JSON файлами
- Автоматическое приведение типов (числа/строки)
- Обработка ошибок в запросах
- Сортировка: `ORDER BY column ASC/DESC`
- Ограничение вывода: `LIMIT N`
- Группировка и агрегация: `GROUP BY column`, функции `COUNT`, `SUM`, `AVG`, `MAX`, `MIN`
- Соединение таблиц: `INNER JOIN ... ON ... = ...`

## Примеры использования

```python
# SELECT
print(parse(tokenize("SELECT name, age FROM users.csv WHERE age > 20")))

# JOIN с фильтрацией
print(parse(tokenize("SELECT * FROM my_csv.csv INNER JOIN pizzas.csv ON sales.pizza_id = pizzas.pizza_id WHERE price > 500")))

# GROUP BY с агрегацией
print(parse(tokenize("SELECT stack, COUNT(name) FROM users.csv GROUP BY stack ORDER BY stack ASC")))

# ORDER BY с LIMIT
print(parse(tokenize("SELECT name, salary FROM users.csv ORDER BY salary DESC LIMIT 3")))

# error: нет колонок
print(parse(tokenize("SELECT FROM users.csv")))

# error:несуществующий файл
print(parse(tokenize("SELECT * FROM non_existent_file.csv")))

# error: висячая запятая
print(parse(tokenize("SELECT name, FROM users.csv")))

# error: неверный JOIN
print(parse(tokenize("SELECT * FROM my_csv.csv INNER JOIN pizzas.csv ON sales.pizza_id = pizzas.pizza_id WHERE nonexistent_column > 100")))

# Простой запрос к PostgreSQL
print(parse(tokenize("SELECT * FROM users_pg WHERE age > 20")))

# JOIN между CSV и PostgreSQL (если sales в CSV, а pizzas в PostgreSQL — настрой конфиг)
print(parse(tokenize("SELECT * FROM my_csv.csv INNER JOIN pizzas_pg ON sales.pizza_id = pizzas_pg.pizza_id")))

```
## Быстрый старт
1. `git clone https://github.com/skeetsense/SQL-CSV-JSON-PostgreSQL-engine`
2. `pip install -r requirements.txt`
3. `python tests/...` — для тестов
4. `uvicorn src.api:app --reload` — для API

## Структура проекта

- tokenize() - лексер, разбивает строку SQL-строку на токены
- parse() - парсер, строит структуру запроса
- execute() - исполнитель, читает данные из CSV/JSON файла и выполняет запрос
- check_condition() - проверка одного условия
- to_number() - приводит строки к числу
- api.py - FastAPI - обертка для движка
- hash_join() - функция для соединения двух таблиц методом Hash Join
- read_data() - открывает файл/таблицу, читает данные
- fetch_all_from_postgres() - функция для подключение, обработки таблицы из PostgreSQL
- process_rows() - вся логика движка

## Запуск
```python

python3 SQLEgine.py

```

## Тестирование

Проект покрыт тестами на ключевые модули: парсер, исполнитель, работа с CSV и PostgreSQL.

Для запуска тестов убедитесь, что установлен `pytest`:

```bash
pip install pytest

## API

Движок можно запустить как веб-сервис с помощью FastAPI
```

## Установка и запуск
```bash
pip install fastapi uvicorn
uvicorn api:app --reload
```
Сервер запустится на - http://127.0.0.1:8000

## Эндпоинты

GET / - статус сервера
GET /query?q=SELECT ... - выполнить SQL-запрос и получить JSON 

Пример запроса:
GET /query?q=SELECT name, age FROM users.csv WHERE age > 20

Пример ответа:
{
  "query": "SELECT name, age FROM users.csv WHERE age > 20",
  "count": 4,
  "data": [
    {"name": "John", "age": "26"},
    {"name": "Mike", "age": "30"}
  ]
}

## Docker
```bash
docker build -t sql-engine
docker run -p 8000:8000 sql-engine
```

## Автор

**sk33t** skeetsense

Этот проект создан как демонстрация способности проектировать и реализовывать сложные системы с нуля: от лексера и парсера SQL-подобного синтаксиса до интеграции с PostgreSQL и упаковки в Docker.

Цель — не заменить существующие СУБД, а показать глубокое понимание принципов их работы и навыки построения архитектуры на Python.