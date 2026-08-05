import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

import pytest
from parser import parse, tokenize
from errors import ParserError

def test_select():
    tokens = tokenize("SELECT name FROM users.csv")
    result = parse(tokens)
    assert result == {
        'command': 'SELECT',
        'columns': ['name'],
        'main_table': 'users.csv'
    }

def test_error_no_columns():
    tokens = tokenize("SELECT FROM users.csv")
    with pytest.raises(ParserError) as exc_info:
        parse(tokens)
    assert 'Нет столбцов' in str(exc_info.value)

def test_error_trailing_comma():
    tokens = tokenize("SELECT name, FROM users.csv")
    with pytest.raises(ParserError) as exc_info:
        parse(tokens)
    assert 'Висячая запятая' in str(exc_info.value)