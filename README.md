# SQL-CSV-JSON Engine

Собственный SQL-подобный движок запросов к CSV и JSON файлам на Python.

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
# Простое условие
execute(parse(tokenize("SELECT name, age FROM users.csv WHERE age > 20")))

# AND
execute(parse(tokenize("SELECT name, stack FROM users.json WHERE age > 20 AND city = 'SPB'")))

# OR
execute(parse(tokenize("SELECT name, stack, city FROM users.csv WHERE stack = 'Java' OR city = 'SPB'")))

# Все колонки
execute(parse(tokenize("SELECT * FROM users.csv WHERE salary >= 75000")))

# Сортировка
execute(parse(tokenize("SELECT name, age FROM users.csv ORDER BY age DESC")))

# Лимит
execute(parse(tokenize("SELECT * FROM users.csv LIMIT 3")))

# Группировка с агрегацией
execute(parse(tokenize("SELECT stack, COUNT(name) FROM users.csv GROUP BY stack ORDER BY stack ASC")))

# INNER JOIN
execute(parse(tokenize("SELECT * FROM sales.csv INNER JOIN pizzas.csv ON sales.pizza_id = pizzas.pizza_id")))

```

## Структура проекта

- tokenize() - лексер, разбивает строку SQL-строку на токены
- parse() - парсер, строит структуру запроса
- execute() - исполнитель, читает данные из CSV/JSON файла и выполняет запрос
- check_condition() - проверка одного условия
- to_number() - приводит строки к числу
- api.py - FastAPI - обертка для движка
- hash_join() - функция для соединения двух таблиц методом Hash Join

## Запуск
```python

python3 SQLEgine.py

```

## API

Движок можно запустить как веб-сервис с помощью FastAPI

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

- Разработано в качестве учебного проекта для понимания работы парсеров и движков запросов

