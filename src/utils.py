import csv, json
import os
from errors import LogicError

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, 'data')

_TO_NUMBER_CACHE = {}
# _to... - '_' - означает, что переменная только для внутреннего использования
# даже если мы импортируем, мы намекаем "это для использования внутри, не лезь"

def to_number(s: str) -> int | float | str | None:
    """Преобразует строку в число(float | int)

    если преобразование невозможно - возвращает исходную строку
    результат кешируется для оптимизации повторных вызовов

    :param s: преобразуемая строка
    :return: число, в противном случае - исходная строка
    """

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
    """Проверяет, соответствует ли строка 'row' заданному условию

    сравнивает значение из указанной колонки ('condition['column']')
    с необходимым значением ('condition['value']') с помощью оператора
    ('condition['operator']'). Перед сравнением пытается привести
    оба значения к числу через 'to_number', если хотя бы одно значение
    НЕ является числом - return False

    :param condition: хештаблица с ключами 'column', 'operator', 'value'
    :param row: строка из CSV/JSON/BD для проверки
    :return: True если истинно, иначе False
    """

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
def hash_join(main_rows: list[dict], join_rows: list[dict], left_key: str, right_key: str) -> list[dict]:
    """Соединяет две таблицы методом Hash Join

    Строит индекс (хеш таблицу) по правой таблице для быстрого поиска
    затем проходит по левой и находит совпадения за O(1) за каждый поиск.
    Общая сложность O(N+M)

    :param main_rows: Основная таблица (list[dict], представляющих строки)
    :param join_rows: Присоединяемая колонка такого же формата
    :param left_key: Имя колонки в левой таблице для соединения (например, 'pizza_id')
    :param right_key: Имя колонки в правой таблице для соединения

    :return: list[dict], где каждая строка содержит ключи из обеих таблиц.
             в противном случае - пустой список где нет совпадений.
    """

    # строим умный каталог
    catalog = {}
    for row in join_rows:
        catalog.setdefault(row[right_key], []).append(row)
        # создали каталог, было [{}] -> стало {x: [ {}, {}, ...], y: [{}]}, для O(1) поиска

    # склеиваем данные
    result = []
    for main_row in main_rows:
        key = main_row.get(left_key)
        # если есть в словаре ключ left_key - получает значение
        # в противном случае возвращает None
        # catalog[key] - список словарей
        if key in catalog:
            # есть ли ключ с таким значением в catalog
            for join_row in catalog[key]:
                combined_row = {**main_row, **join_row}
                # **main_row | **join_row - распаковка словаря. берет все пары ключ-значение и "высыпает их в новый словарь"
                result.append(combined_row)

    return result


_CONFIG_CACHE = None
def config_hash() -> dict:
    """Загружает и кеширует конфигурацию источников данных из JSON-файла

    При первом вызове читает 'settings.json', преобразует массив объектов
    в хеш таблицу (ключ - значение поля 'name') и сохраняет в глобальный кеш.
    При последующих вызовах возвращает кэшированную версию без повторного чтения файла

    :return: словарь с настройками источников. Ключи - алиасы таблиц,
             значения - словари с параметрами подключения
    """
    global _CONFIG_CACHE

    if _CONFIG_CACHE is not None:
        return _CONFIG_CACHE

    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    settings_path = os.path.join(base_dir, 'settings.json')

    with open(settings_path, 'r') as file:
        array_settings = json.load(file)
        hash_settings = {}

        for i, elem in enumerate(array_settings):
            hash_settings[elem["name"]] = elem
            elem.pop('name', None)

        _CONFIG_CACHE = hash_settings
        return _CONFIG_CACHE


def read_data(table_name: str) -> list[dict] | None:
    """Читает данные из указанного источника (CSV, JSON) и возвращает их

    Сначала проверяет, есть ли 'table_name' в динамическом конфиге 'config_hash()',
    читает согласно настройкам. Если нет - пытается найти файл с таким именем
    в файловой системе (сначала локально, потом в DATA_DIR)

    :param table_name: имя таблицы в конфиге или путь к файлу
    :return: list[dict] с данными, либо None если формат файла не поддерживается
    :raises LogicError: любая ошибка в логике
    """

    config_dict = config_hash()
    if table_name in config_dict:
        # проверяем, если название таблицы из конфигурационного файла то:
        source = config_dict[table_name]
        # то теперь sourse = словарю который описан для этой таблицы
        if source['type'] == 'csv':
            path = source['path']
            if not os.path.isabs(path):
                # если путь не абсолютный то
                path = os.path.join(DATA_DIR, path)
                # берем абсолютный
            with open(path, 'r') as file:
                return list(csv.DictReader(file))
        elif source['type'] == 'json':
            path = source['path']
            if not os.path.isabs(path):
                path = os.path.join(DATA_DIR, path)
            with open(path, 'r') as file:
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
            raise LogicError('Файл не существует')


def process_rows(data: list[dict], parced_query: dict) -> list[dict]:
    """Обрабатывает строки данных в соответствии с переданным SQL-подобным запросом

    Последовательно выполняет операции описанные в запросе:
    1. Фильтрация (WHERE, OR, AND)
    2. Группировка и агрегация (GROUP BY, COUNT, MIN, MAX, AVG, SUM)
    3. Сортировка (ORDER BY)
    4. Ограничение кол-ва строк (LIMIT)

    :param data: list[dict] для обработки
    :param parced_query: распарсенный запрос (результат работы 'parse()')
                         содержит ключи: 'columns', 'where' (опционально),
                         'group_by' (опционально), 'order_by' (опционально),
                         'limit' (опционально), 'aggregate' (опционально).
    :return: list[dict]
    :raises LogicError: любая ошибка в логике
    """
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
                raise LogicError('Колонка в группировке не существует')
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
            raise LogicError('Сортировка по несуществующей колонке')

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
                        raise LogicError(f'Колонка {col} не существует')
                result.append(row_data)

    return result