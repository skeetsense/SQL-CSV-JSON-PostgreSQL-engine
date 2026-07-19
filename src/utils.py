from unittest import result

from packaging import _tokenizer

from db_adapter import fetch_all_from_postgres
from db_config import DB_CONFIG
import csv, json
import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, 'data')


_TO_NUMBER_CACHE = {}
# _to... - '_' - означает, что переменная только для внутреннего использования
# даже если мы импортируем, мы намекаем "это для использования внутри, не лезь"
# переводит значение в число, все элементы таблицы csv-file - являются строкой
def to_number(s):
    if s in _TO_NUMBER_CACHE:
        return _TO_NUMBER_CACHE[s]
    # проверяем, считали мы это значение раньше или нет

    try:
        result = int(s)
    except (ValueError, TypeError):
        try:
            result = float(s)
        except (ValueError, TypeError):
            result = None

    _TO_NUMBER_CACHE[s] = result
    # вычислили - положили в кеш
    # если результат раньше уже считали - выведем его без перевода
    # меняем память на скорость. во всем правильный трейд.
    return result


# функция для проверки условий
def check_condition(condition: dict, row: dict) -> bool:
    operator = condition['operator']
    column = to_number(row[condition['column']])
    value = to_number(condition['value'].strip("'"))

    if column is None or value is None:
        return False

    if operator == '>' and column > value:
        return True
    elif operator == '<' and column < value:
        return True
    elif operator == '=' and column == value:
        return True
    elif operator == '!=' and column != value:
        return True
    elif operator == '>=' and column >= value:
        return True
    elif operator == '<=' and column <= value:
        return True

    return False

# для обработки INNER JOIN
def hash_join(main_rows, join_rows, left_key, right_key):
    # где main_rows - основная таблица
    # join rows - присоед. таблица
    # left key - строка по которой будем искать совпадения
    # right key - такая же строка для поиска совпадений
    # строим умный каталог
    catalog = {}
    for row in join_rows:
        try:
            catalog[row[right_key]] = row
        except KeyError:
            return {'error': f'колонка {right_key} не найдена'}
        # создали каталог, было [{}] -> стало {{}}, для O(1) поиска

    # склеиваем данные
    result = []
    for main_row in main_rows:
        if main_row[left_key] in catalog:

            # берем строку main_row - и достаем значение по ключу left_key
            # тут мы смотрим есть ли это значение среди ключей в catalog - поиск совпадений

            join_row = catalog[main_row[left_key]]
            # если проверка прошла - сохраняем полную строку для удобства
            combined_row = {**main_row, **join_row}
            # **main_row | **join_row - распаковка словаря. берет все пары ключ-значение и "высыпает их в новый словарь"

            result.append(combined_row)
            # добавляем склееную строку в результат

    return result


def read_data(table_name):
    # читает данные из csv/json file и return list(dict{})
    if table_name in DB_CONFIG:
        # проверяем, если название таблицы из конфигурационного файла то:
        source = DB_CONFIG[table_name]
        # то теперь sourse = словарю который описан для этой таблицы
        if source['type'] == 'csv':
            with open(table_name, 'r') as file:
                return list(csv.DictReader(file))
        elif source['type'] == 'json':
            with open(table_name, 'r') as file:
                return json.load(file)

    try:
        if table_name.endswith('.csv'):
            with open(table_name, 'r') as file:
                return list(csv.DictReader(file))
        if table_name.endswith('.json'):
            with open(table_name, 'r') as file:
                return json.load(file)
        else:
            return None

    except FileNotFoundError:

        try:
            path = os.path.join(DATA_DIR, table_name)
            with open(path, 'r') as file:
                return list(csv.DictReader(file))
        except FileNotFoundError:
            return {'error': 'файл не существует'}

# заменяет все 4 блока(csv, json, с where и без)
def process_rows(data, parced_query):

    if isinstance(data, dict) and 'error' in data:
        return data

    matched_rows = []
    result = []
    grouped = False

    where = parced_query.get('where')

    if where:
        conditions = where.get('conditions')
        logic = where.get('logic')

        for row in data:
            if logic is None:
                match = check_condition(conditions[0], row)

            elif logic == "AND":
                match = True
                for i in conditions:
                    if not check_condition(i, row):
                        match = False
                        break

            elif logic == "OR":
                match = False
                for i in conditions:
                    if check_condition(i, row):
                        match = True
                        break

            if match:
                matched_rows.append(row)

    else:
        matched_rows = list(data)

    if parced_query.get('group_by'):
        groups = {}
        for row in matched_rows:
            try:
                key = row[parced_query['group_by']]
            except KeyError:
                return {'error': f'колонка в группировке не существует'}
            if key not in groups:
                groups[key] = []
            groups[key].append(row)

        grouped_result = []
        agg = parced_query['aggregate']
        func_name = agg['function']
        col_name = agg['column']

        for key, rows in groups.items():
            if func_name == "COUNT":
                value = len(rows)
            elif func_name == 'SUM':
                value = sum(to_number(r[col_name]) for r in rows)
            elif func_name == 'AVG':
                value = sum(to_number(r[col_name]) for r in rows) / len(rows)
            elif func_name == 'MAX':
                value = max(to_number(r[col_name]) for r in rows)
            elif func_name == 'MIN':
                value = min(to_number(r[col_name]) for r in rows)

            new_row = {parced_query['group_by']: key, f"{func_name}_{col_name}": value}
            grouped_result.append(new_row)

        matched_rows = grouped_result
        grouped = True

    order_by = parced_query.get('order_by')
    if order_by:
        reverse = parced_query.get('order_direction') == 'DESC'
        try:
            matched_rows.sort(
                key=lambda r: to_number(r.get(order_by, '')),
                reverse=reverse
            )
        except TypeError:
            return {'error': 'сортировка по несуществующей колонке'}

    limit = parced_query.get('limit')
    for i, row in enumerate(matched_rows):
        if limit and i >= limit:
            break

        if grouped:
            if parced_query['columns'] == ["*"]:
                result.append(dict(row))
            else:
                result.append(dict(row))

        else:
            if parced_query['columns'] == ['*']:
                result.append(dict(row))
            else:
                row_data = {}
                for col in parced_query['columns']:
                    try:
                        row_data[col] = row[col]
                    except KeyError:
                        return {'error': f'колонка {col} не существует'}
                result.append(row_data)

    return result