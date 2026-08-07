import sys
import os
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))
from parser import parse, tokenize
from SQLEngine import execute

def test_csv_select():
    result = execute(parse(tokenize(f"SELECT name, age FROM users.csv WHERE age > 20")))
    expected = [
        {'name': 'John', 'age': '26'},
        {'name': 'Mike', 'age': '30'},
        {'name': 'Anna', 'age': '22'},
        {'name': 'Tom', 'age': '35'}
    ]
    assert result == expected


test_csv_select()


def test_join_csv():
    result = execute(parse(tokenize(
        "SELECT * FROM my_csv.csv INNER JOIN pizzas.csv ON sales.pizza_id = pizzas.pizza_id WHERE price > 500"
    )))
    expected = [
        {'sale_id': '2', 'pizza_id': '2', 'quantity': '1', 'date': '2026-07-01', 'name': 'Пепперони', 'price': '600'}
    ]
    assert result == expected


test_join_csv()


def test_postgresql_users_pg():
    import utils
    utils._CONFIG_CACHE = None
    result = execute(parse(tokenize("SELECT * FROM users_pg WHERE age > 20")))
    # Проверяем, что результат — список словарей и что он не пустой
    assert isinstance(result, list)
    assert len(result) > 0
    # Проверяем, что у каждого элемента есть нужные ключи
    for row in result:
        assert 'name' in row
        assert 'age' in row


test_postgresql_users_pg()