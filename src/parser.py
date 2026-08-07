import re
from errors import ParserError

def tokenize(query: str) -> list[str]:
    """Разбивает строку SQL-подобного запроса на токены

    Приводит все ключевые слова к вернему регистру

    :param query: строка запроса (str)
    :return: токены (list[str])
    """

    token_pattern = r'(>=|<=|!=|=|>|<|,|;|\'.*?\'|\*|\(|\)|[\w.]+)'
    tokens = re.findall(token_pattern, query)
    # преобразуем запрос с помощью регулярки

    keywords = {'SELECT', 'FROM', 'WHERE', 'AND', 'OR', 'LIMIT', 'ORDER', 'BY', 'GROUP', 'MIN', 'MAX', 'COUNT', 'AVG',
                'SUM', 'INNER', 'JOIN', 'ON'}
    tokens = [t.upper() if t.upper() in keywords else t for t in tokens]
    # приводит все ключевые слова в верхний регистр
    return tokens


def _parse_columns(tokens: list[str], index: int) -> tuple[list[str], dict | None, int]:
    """Извлекает список колонок и агрегатные функции из токенов.

    Начинает разбор с переданного индекса (сразу после SELECT) и продолжает,
    пока не встретит FROM. Распознаёт агрегатные функции (MIN, MAX, AVG,
    COUNT, SUM) и проверяет висячие запятые.

    :param tokens: список токенов от tokenize()
    :param index: индекс первого токена после SELECT
    :return: tuple (список колонок, словарь агрегата или None, новый индекс).
    :raises ParserError: если колонки отсутствуют, запятая висячая,
                         или синтаксис агрегатной функции неверный
    """
    aggregate = None
    columns = []
    new_index = index

    while tokens[new_index] != 'FROM':
        token = tokens[new_index]

        if token == ',':
            if new_index + 1 < len(tokens) and tokens[new_index + 1] in ('MIN', 'MAX', 'AVG', 'COUNT', 'SUM', 'FROM'):
                raise ParserError('Висячая запятая')
            new_index += 1
            continue

        if token in ('MIN', 'MAX', 'AVG', 'COUNT', 'SUM'):
            if new_index + 3 < len(tokens) and tokens[new_index + 1] == '(' and tokens[new_index + 3] == ')':
                aggregate = {
                    "function": token,
                    "column": tokens[new_index + 2]
                }
                new_index += 4
                continue
            else:
                raise ParserError("GROUP BY построен неправильно")

        columns.append(token)
        new_index += 1

    if not columns:
        raise ParserError('Нет столбцов')
    return columns, aggregate, new_index


def _parse_from(tokens: list[str], index: int) -> tuple[str, int]:
    """Извлекает имя таблицы из токенов после ключевого слова FROM.

    Ожидает, что вызов происходит, когда tokens[index] == 'FROM'.
    Забирает следующий токен как имя таблицы и возвращает индекс
    после него

    :param tokens: список токенов от tokenize()
    :param index: индекс токена 'FROM'
    :return: tuple (имя таблицы, новый индекс)
    :raises ParserError: если после FROM отсутствует название таблицы
    """
    try:
        main_table = tokens[index + 1]
        new_index = index + 2
        return main_table, new_index
    except IndexError:
        raise ParserError("Отсутствует название файла")


def _parse_join(tokens: list[str], index: int) -> tuple[dict, int]:
    """Разбирает конструкцию JOIN ... ON ... = ... начиная с переданного индекса.

    Индекс должен указывать на токен 'JOIN'. Функция определяет тип JOIN
    (опциональный INNER), извлекает присоединяемую таблицу и ключи для
    условия ON. Основная таблица (main_table) здесь НЕ обрабатывается,
    она будет добавлена в parse().

    :param tokens: список токенов
    :param index: индекс токена 'JOIN'
    :return: tuple (словарь с ключом 'join', новый индекс после правого ключа ON)
    :raises ParserError: при любых нарушениях синтаксиса JOIN
    """
    # определяем тип JOIN (опциональный INNER)
    if index > 0 and tokens[index - 1] == 'INNER':
        join_type = 'INNER'
    else:
        join_type = 'INNER'  # по умолчанию INNER

    # забираем присоединяемую таблицу (токен сразу после JOIN)
    if index + 1 >= len(tokens):
        raise ParserError("Отсутствует название присоединяемой таблицы")
    join_table = tokens[index + 1]

    # проверяем наличие ON (должен быть сразу после имени таблицы)
    on_index = index + 2
    if on_index >= len(tokens) or tokens[on_index] != 'ON':
        raise ParserError("Ожидается ON после имени таблицы")

    # извлекаем left_key, '=', right_key
    if on_index + 2 >= len(tokens):
        raise ParserError("Неполное условие ON")
    left_key = tokens[on_index + 1]

    if tokens[on_index + 2] != '=':
        raise ParserError("Ожидается '=' в условии ON")

    if on_index + 3 >= len(tokens):
        raise ParserError("Отсутствует правый ключ в условии ON")

    right_key = tokens[on_index + 3]

    # собираем результат | main_table -> parse()
    join_dict = {
        'join': {
            'type': join_type,
            'join_table': join_table,
            'left_key': left_key,
            'right_key': right_key
        }
    }

    # новый индекс - после right_key
    new_index = on_index + 4

    return join_dict, new_index

def _parse_where(tokens: list[str], index: int) -> tuple[dict, int]:
    """Разбирает конструкцию WHERE в токенах.

    Поддерживает одиночные условия, AND и OR. Каждое условие состоит
    из трёх токенов: column operator value

    :param tokens: список токенов от tokenize()
    :param index: индекс токена 'WHERE'
    :return: кортеж (словарь с ключами 'logic' и 'conditions', новый индекс)
    :raises ParserError: если WHERE неполное или условие построено неверно
    """
    rest = tokens[index + 1:]

    if len(rest) < 3:
        raise ParserError("Отсутствует условие")
        # если условие есть, меньше чем 3 элемента в rest быть НЕ МОЖЕТ

    logic = None
    if "AND" in rest:
        logic = "AND"
    elif "OR" in rest:
        logic = "OR"

    if logic:
        conditions = []
        # разбиваем по логическому оператору
        current = []
        # и создаем временный список для накопления токенов текущего уровня
        for token in rest:
            if token in ('AND', 'OR'):
                if len(current) == 3:
                    conditions.append({
                        'column': current[0],
                        'operator': current[1],
                        'value': current[2].strip("'")
                    })
                    current = []
                else:
                    raise ParserError('Неполное условие перед логическим оператором')
            else:
                current.append(token)
                # накапливает в себе токены текущ. уровня пока не закончится список
                # ИЛИ пока не встретит ('AND', 'OR')

        if len(current) == 3:
            conditions.append({
                'column': current[0],
                'operator': current[1],
                'value': current[2].strip("'")
            })
        else:
            raise ParserError("Условие построено неправильно")

        # обрабатывает конец запроса, когда впереди OR или AND нету
        where = {'logic': logic, 'conditions': conditions}
        new_index = index + 1 + len(rest)

    else:
        # если логики в запросе вообще нету
        where = {
            "logic": None,
            "conditions": [{
                'column': tokens[index+1],
                'operator': tokens[index+2],
                'value': tokens[index+3].strip("'")
            }]
        }

    new_index = index + 4


    return where, new_index

def _parse_limit(tokens: list[str], index: int) -> tuple[int, int]:
    """Извлекает значение LIMIT из токенов.

    Ожидает, что вызов происходит, когда tokens[index] == 'LIMIT'.
    Забирает следующий токен, преобразует в целое число и возвращает
    индекс после него

    :param tokens: список токенов от tokenize()
    :param index: индекс токена 'LIMIT'
    :return: tuple (лимит как целое число, новый индекс)
    :raises ParserError: если LIMIT отсутствует, не является числом
                         или не указано значение
    """
    if index + 1 < len(tokens):
        try:
            limit = int(tokens[index + 1])
        except ValueError:
            raise ParserError("LIMIT должен быть числом")
    else:
        raise ParserError("Отсутствует значение LIMIT")

    new_index = index + 2

    return limit, new_index


def _parse_order(tokens: list[str], index: int) -> tuple[str, str, int]:
    """Разбирает конструкцию ORDER BY ... ASC/DESC.

    Ожидает, что вызов происходит, когда tokens[index] == 'ORDER'.
    ASC или DESC опциональны, по умолчанию ASC

    :param tokens: список токенов от tokenize()
    :param index: индекс токена 'ORDER'
    :return: tuple (имя колонки, направление сортировки, новый индекс)
    :raises ParserError: если нарушен синтаксис ORDER BY
    """
    new_index = index
    if tokens[index + 1] == 'BY':
        if index + 2 < len(tokens):

            # пример: ORDER BY column (ASC тут по умолчанию)
            # для наглядного примера чтобы не запутатся по индексам:
            # order 0 by 1 column 2 asc 3 (len=4) 2 < 4
            # если будет только order by -> order_index = 2, и будет ошибка

            by_index = index + 1
            if by_index + 1 < len(tokens):

                order_by = tokens[by_index + 1]
                if by_index + 2 < len(tokens) and tokens[by_index + 2] in ['ASC', 'DESC']:
                    order_direction = tokens[by_index + 2]
                    new_index += 1
                else:
                    # по умолчанию если явно не указано в запросе
                    order_direction = 'ASC'
            else:
                raise ParserError("Неверный ORDER BY (ORDER BY column (ASC/DESC))")
        else:
            raise ParserError("Неверный ORDER BY")
    else:
        raise ParserError("Отсутствует часть ключевого слова (\'BY\')")

    new_index += 3

    return order_by, order_direction, new_index



def _parse_group(tokens: list[str], index: int) -> tuple[str, int]:
    """Разбирает конструкцию GROUP BY ....

    Ожидает, что вызов происходит, когда tokens[index] == 'GROUP'.
    Забирает следующую за BY колонку как цель группировки

    :param tokens: список токенов от tokenize()
    :param index: индекс токена 'GROUP'
    :return: tuple (имя колонки для группировки, новый индекс)
    :raises ParserError: если нарушен синтаксис GROUP BY
    """
    if tokens[index + 1] == 'BY':
        try:
            group_by = tokens[index + 2]
        except IndexError:
            raise ParserError("GROUP BY построен неправильно")
    else:
        raise ParserError("BY является обязательным составляющим ключевого слова GROUP BY")

    new_index = index + 3

    return group_by, new_index


def parse(tokens: list[str]) -> dict:
    """Главный дирижер рекурсивного спуска."""
    if not tokens or tokens[0] != 'SELECT':
        raise ParserError("SELECT не найден")

    data = {'command': 'SELECT'}
    index = 1  # начинаем после SELECT

    # колонки
    columns, aggregate, index = _parse_columns(tokens, index)
    data['columns'] = columns
    if aggregate:
        data['aggregate'] = aggregate

    # FROM
    if index >= len(tokens) or tokens[index] != 'FROM':
        raise ParserError("Ожидается FROM")
    main_table, index = _parse_from(tokens, index)
    data['main_table'] = main_table

    # опциональный JOIN (+INNER)
    if index < len(tokens) and tokens[index] in ('JOIN', 'INNER'):
        # если курсор остановился на inner: index + 1
        if tokens[index] == 'INNER':
            index += 1
        if index < len(tokens) and tokens[index] == 'JOIN':
            join_dict, index = _parse_join(tokens, index)
            join_dict['join']['main_table'] = main_table
            # добавляем поле в структуру join-a
            data = {**data, **join_dict}
            # мержим
            # структура осталась такой же как и до перехода на рекурсивный спуск

    # опциональный WHERE
    if index < len(tokens) and tokens[index] == 'WHERE':
        where, index = _parse_where(tokens, index)
        data['where'] = where

    # опциональный GROUP BY
    if index < len(tokens) and tokens[index] == 'GROUP':
        group_by, index = _parse_group(tokens, index)
        data['group_by'] = group_by

    # опциональный ORDER BY
    if index < len(tokens) and tokens[index] == 'ORDER':
        order_by, order_direction, index = _parse_order(tokens, index)
        data['order_by'] = order_by
        data['order_direction'] = order_direction

    # опциональный LIMIT
    if index < len(tokens) and tokens[index] == 'LIMIT':
        limit, index = _parse_limit(tokens, index)
        data['limit'] = limit

    # все, что осталось после LIMIT — игнорируем.
    return data