import re

def tokenize(query: str) -> list[str]:
    """Разбивает строку SQL-подобного запроса на токены

    :param query: строка запроса (str)
    :return: токены (list[str])
    """

    token_pattern = r'(>=|<=|!=|=|>|<|,|;|\'.*?\'|\*|\(|\)|[\w.]+)'
    # регулярка, убирает лишние символы из запроса и разбивает на список
    tokens = re.findall(token_pattern, query)
    # преобразуем запрос с помощью регулярки

    keywords = {'SELECT', 'FROM', 'WHERE', 'AND', 'OR', 'LIMIT', 'ORDER', 'BY', 'GROUP', 'MIN', 'MAX', 'COUNT', 'AVG',
                'SUM', 'INNER', 'JOIN', 'ON'}
    tokens = [t.upper() if t.upper() in keywords else t for t in tokens]
    # приводит все ключевые слова в верхний регистр
    return tokens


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
    # основной словарь под запрос
    where = {

    }
    aggregate = None
    # дополнительный словарь для структуры условия(-ий)
    # доп словарь под group by
    # function - агрегат(функция)
    # column - имя колонки

    if not tokens or tokens[0] != 'SELECT':
        # если запрос начат неправильно, не с ключевого слова
        return {"error": "SELECT не найден"}

    data['command'] = 'SELECT'
    columns = []
    # список для столбцов

    ignore = -1
    for idx, i in enumerate(tokens[1:], start=1):

        if idx <= ignore: continue

        if i == ',':
            if tokens[idx + 1] in ('MIN', 'MAX', 'AVG', 'COUNT', 'SUM', 'FROM'):
                return {'error': 'Висячая запятая'}
            continue

        if i in ('MIN', 'MAX', 'AVG', 'COUNT', 'SUM'):
            if idx + 3 < len(tokens) and tokens[idx + 1] == '(' and tokens[idx + 3] == ')':
                aggregate = {
                    "function": i,
                    "column": tokens[idx + 2]
                }
                ignore = idx + 3
            else:
                return {"error": "GROUP BY построен неправильно"}

        elif i == "FROM":
            break

        else:
            columns.append(i)

    if not columns:
        return {'error':'Нет столбцов'}

    if aggregate:
        data['aggregate'] = aggregate

    data['columns'] = columns
    # присваиваем ключу значение списка из пред. цикла


    if 'JOIN' in tokens:
        if  'ON' in tokens and '=' in tokens:
            data['join'] = {}
            join_index = tokens.index('JOIN')
            from_index = tokens.index('FROM')
            data['join']['type'] = 'INNER'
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
                data['join']['main_table'] = tokens[from_index + 1]
                data['join']['join_table'] = tokens[join_index + 1]
            except IndexError:
                return {"error": "Отсутствует название файла"}

            if tokens[join_index + 2] == "ON":
                on_index = tokens.index('ON')
                if tokens[on_index + 2] == "=":
                    data['join']['left_key'] = tokens[on_index + 1]
                    try:
                        data['join']['right_key'] = tokens[on_index + 3]
                    except IndexError:
                        return {'error': 'нет правого токена join'}
                else:
                    return {'error': 'неверное on'}

            else:
                return {'error': 'отсутствует название таблицы'}
        else:
            return {'error': 'отсутствует \'=\' или \'ON\''}
    else:
        try:
            data['main_table'] = tokens[tokens.index('FROM') + 1]
        except IndexError:
            return {"error": "Отсутствует название файла"}
            # берем название файла, оно в любом случае будет после FROM

    if 'WHERE' in tokens:
        # если есть условие(логика) в запросе
        where_index = tokens.index('WHERE')
        rest = tokens[where_index + 1:]
        # получаем список после where

        if len(rest) < 3:
            return {"error": "Отсутствует условие"}
            # если условие есть, меньше чем 3 элемента в rest быть НЕ МОЖЕТ

        # ищем AND или OR
        logic = None
        if "AND" in rest:
            logic = "AND"
        elif "OR" in rest:
            logic = "OR"

        if logic:
            conditions = []
            # разбиваем по логическому оператору

            current = []
            # и создаем временный список для накопления токенов текущ уровня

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

        data['where'] = where
        # переносим уже готовый dict с условиями и логикой в основной словарь

    try:
        limit_index = tokens.index('LIMIT')
        if limit_index + 1 < len(tokens):
            try:
                data['limit'] = int(tokens[limit_index + 1])
                # limit в data, т.к limit может быть и без WHERE
            except ValueError:
                return {"error": "LIMIT должен быть числом"}
        else:
            return {"error": "Отсутствует значение LIMIT"}
    except:
        pass

    # проверка на ORDER BY ... ASC/DESC
    if "ORDER" in tokens and tokens[tokens.index('ORDER') + 1] == 'BY':
        order_index = tokens.index("ORDER")
        if order_index + 2 < len(tokens):

            # пример: ORDER BY column (ASC тут по умолчанию)
            # для наглядного примера чтобы не запутатся по индексам:
            # order 0 by 1 column 2 asc 3 (len=4) 2 < 4
            # если будет только order by -> order_index = 2, и будет ошибка

            by_index = tokens.index("BY")
            if by_index + 1 < len(tokens):

                data['order_by'] = tokens[by_index + 1]
                # сортировка по колонке
                # 'order_by' будет содержать ее имя
                # ASC OR DESC
                if by_index + 2 < len(tokens) and tokens[by_index + 2] in ['ASC', 'DESC']:
                    data['order_direction'] = tokens[by_index + 2]
                    # ORDER BY age ASC | by + 2 = asc/desc
                    # где 'order_direction' будет типом сортировки asc/desc
                else:
                    # по умолчанию если явно не указано в запросе
                    data['order_direction'] = 'ASC'

            else:
                return {"error": "Неверный ORDER BY (ORDER BY column (ASC/DESC))"}

        else:
            return {"error": "Неверный ORDER BY"}

    if "GROUP" in tokens and tokens[tokens.index('GROUP') + 1] == 'BY':
        group_index = tokens.index("GROUP")
        if tokens[group_index + 1] == "BY":
            try:
                data['group_by'] = tokens[group_index + 2]
            except IndexError:
                return {"error": "group by построен неправильно"}
        else:
            return {"error": "GROUP !!BY!!"}

    return data