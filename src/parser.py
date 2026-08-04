import re

def tokenize(query: str) -> list[str]:
    """Разбивает строку SQL-подобного запроса на токены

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


def _parse_columns(tokens: str) -> tuple:
    """Преобразует колонки из токена в структуру SQL-подобного запроса

    А так же преобразует условия ('MIN', 'MAX', 'AVG', 'COUNT', 'SUM', 'FROM')
    в хештаблицу для удобной работы в дальнейшем

    :param tokens: строка запроса преобразованная tokenize()
    :return: list столбцов, либо dict с ошибкой
    """
    aggregate = None
    columns = []
    ignore = -1
    for idx, i in enumerate(tokens[1:], start=1):
        if idx <= ignore:
            continue

        if i == ',':
            if tokens[idx + 1] in ('MIN', 'MAX', 'AVG', 'COUNT', 'SUM', 'FROM'):
                return ({'error': 'Висячая запятая'}, None)
            continue

        if i in ('MIN', 'MAX', 'AVG', 'COUNT', 'SUM'):
            if idx + 3 < len(tokens) and tokens[idx + 1] == '(' and tokens[idx + 3] == ')':
                aggregate = {
                    "function": i,
                    "column": tokens[idx + 2]
                }
                ignore = idx + 3
            else:
                return ({"error": "GROUP BY построен неправильно"}, None)
        elif i == "FROM":
            break
        else:
            columns.append(i)

    if not columns:
        return ({'error': 'Нет столбцов'}, None)
    return columns, aggregate


def _parse_from(tokens: str) -> str:
    """Проверяет наличие 'FROM' и преобразует из токена в структуру SQL-подобного запроса

    :param tokens: строка запроса преобразованная tokenize()
    :return: строка, название таблицы. в противном случае - dict с ошибкой
    """
    if 'FROM' in tokens:
        try:
            main_table = tokens[tokens.index('FROM') + 1]
        except IndexError:
            return {"error": "Отсутствует название файла"}
    else:
        return {'error': 'Отсутствует обязательное ключевое слово FROM'}

    return main_table


def _parse_join(tokens: str) -> dict:
    """

    :param tokens:
    :return:
    """
    data_join = {}
    if  'ON' in tokens and '=' in tokens:
        data_join['join'] = {}
        join_index = tokens.index('JOIN')
        from_index = tokens.index('FROM')
        data_join['join']['type'] = 'INNER'
        if join_index - from_index == 3:
            if tokens[join_index - 1] == 'INNER':
                pass
            else:
                return {'error': 'inner error'}

        elif join_index - from_index == 2 and 'INNER' not in tokens:
            pass
        else:
            return {'error': 'INNER JOIN error'}

        try:
            data_join['join']['main_table'] = tokens[from_index + 1]
            data_join['join']['join_table'] = tokens[join_index + 1]
        except IndexError:
            return {"error": "Отсутствует название файла"}

        if tokens[join_index + 2] == "ON":
            on_index = tokens.index('ON')
            if tokens[on_index + 2] == "=":
                data_join['join']['left_key'] = tokens[on_index + 1]
                try:
                    data_join['join']['right_key'] = tokens[on_index + 3]
                except IndexError:
                    return {'error': 'нет правого токена join'}
            else:
                return {'error': 'неверное ON'}

        else:
            return {'error': 'отсутствует название таблицы'}
    else:
        return {'error': 'отсутствует \'=\' или \'ON\''}

    return data_join


def _parse_where(tokens: str) -> dict[dict]:
    """

    :param tokens:
    :return:
    """
    where_index = tokens.index('WHERE')
    rest = tokens[where_index + 1:]

    if len(rest) < 3:
        return {"error": "Отсутствует условие"}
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
            return {"error": "Условие построено неправильно"}

        # обрабатывает конец запроса, когда впереди OR или AND нету
        where = {'logic': logic, 'conditions': conditions}

    else:
        # если логики в запросе вообще нету
        where = {
            "logic": None,
            "conditions": [{
                'column': rest[0],
                'operator': rest[1],
                'value': rest[2].strip("'")
            }]
        }

    return where


def _parse_limit(tokens: str) -> int:
    """

    :param tokens:
    :return:
    """
    limit_index = tokens.index('LIMIT')
    if limit_index + 1 < len(tokens):
        try:
            limit = int(tokens[limit_index + 1])
        except ValueError:
            return {"error": "LIMIT должен быть числом"}
    else:
        return {"error": "Отсутствует значение LIMIT"}

    return limit


def _parse_order(tokens: str) -> tuple:
    """

    :param tokens:
    :return:
    """
    order_index = tokens.index("ORDER")
    if tokens[tokens.index(order_index) + 1] == 'BY':
        if order_index + 2 < len(tokens):

            # пример: ORDER BY column (ASC тут по умолчанию)
            # для наглядного примера чтобы не запутатся по индексам:
            # order 0 by 1 column 2 asc 3 (len=4) 2 < 4
            # если будет только order by -> order_index = 2, и будет ошибка

            by_index = tokens.index("BY")
            if by_index + 1 < len(tokens):

                order_by = tokens[by_index + 1]
                if by_index + 2 < len(tokens) and tokens[by_index + 2] in ['ASC', 'DESC']:
                    order_direction = tokens[by_index + 2]
                else:
                    # по умолчанию если явно не указано в запросе
                    order_direction = 'ASC'

            else:
                return ({"error": "Неверный ORDER BY (ORDER BY column (ASC/DESC))"}, None)

        else:
            return ({"error": "Неверный ORDER BY"}, None)
    else:
        return ({'error': "Отсутствует часть ключевого слова (\'BY\')"}, None)

    return order_by, order_direction


def _parse_group(tokens: str) -> str:
    """

    :param tokens:
    :return:
    """
    group_index = tokens.index("GROUP")
    if tokens[tokens.index(group_index) + 1] == 'BY':
        try:
            group_by = tokens[group_index + 2]
        except IndexError:
            return {"error": "group by построен неправильно"}
    else:
        return {"error": "GROUP !!BY!!"}

    return group_by


def parse(tokens: list[str]) -> dict:
    """Преобразует список токенов в структуру SQL-подобного запроса

    Анализирует токены, выделяет SELECT, FROM, колонки,
    а так же опциональные части: WHERE, ORDER BY, LIMIT, GROUP BY, JOIN

    :param tokens: список токенов от лексера('tokenize()')
    :return: dict со структурой запроса. при ошибке return
             {'error': '...'}
    """
    data = {

    }
    # aggregate - дополнительный словарь для структуры условий

    if not tokens or tokens[0] != 'SELECT':
        return {"error": "SELECT не найден"}

    data['command'] = 'SELECT'
    columns, aggregate = _parse_columns(tokens)

    if isinstance(columns, dict) and 'error' in columns:
        return columns
    if aggregate:
        data['aggregate'] = aggregate
    data['columns'] = columns

    if 'JOIN' in tokens:
        data_join = _parse_join(tokens)
        if isinstance(data_join, dict) and 'error' in data_join:
            return data_join
        data = {**data, **data_join}
    else:
        main_table = _parse_from(tokens)
        if isinstance(main_table, dict) and 'error' in main_table:
            return main_table
        data['main_table'] = main_table

    if 'WHERE' in tokens:
        where = _parse_where(tokens)
        if isinstance(where, dict) and 'error' in where:
            return where
        data['where'] = where

    if 'LIMIT' in tokens:
        limit = _parse_limit(tokens)
        if isinstance(limit, dict) and 'error' in limit:
            return limit
        data['limit'] = limit

    if "ORDER" in tokens:
        order_by, order_direction = _parse_order(tokens)
        if isinstance(order_by, dict) and 'error' in order_by:
            return order_by
        data['order_by'] = order_by
        data['order_direction'] = order_direction

    if "GROUP" in tokens:
        group_by = _parse_group(tokens)
        if isinstance(group_by, dict) and 'error' in group_by:
            return group_by
        data['group_by'] = group_by

    return data