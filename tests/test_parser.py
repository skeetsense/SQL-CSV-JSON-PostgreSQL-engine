import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))\
# где __file__ - путь к текущ. файлу
# os.path.dirname(__file__) - папка в которой лежит исполняемый файл
# os.path.join(..., '..', 'src') - поднимаемся на уровень выше, переходим в папку src
# sys.path.insert(0, ...) - добавляем этот путь в начало списка где питон ищет модули
from parser import parse, tokenize
# и после этого импортируем наши модули

def test_select():
    tokens = tokenize("SELECT name FROM users.csv")
    result = parse(tokens)
    assert result == {
        # если верно - ничего не происходит
        # в противном случае выкинет ошибку AssertionError -> тест упадет
        'command': 'SELECT',
        'columns': ['name'],
        'main_table': 'users.csv'
    }

test_select()


def error_no_columns():
    tokens = tokenize("SELECT FROM users.csv")
    result = parse(tokens)
    assert result == {'error': 'Нет столбцов'}


error_no_columns()


def error_hanging_comma():
    tokens = tokenize("SELECT name, FROM users.csv")
    result = parse(tokens)
    assert result == {'error': 'Висячая запятая'}


error_hanging_comma()