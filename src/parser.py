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


def _parse_columns(tokens: str) -> tuple:
    """Извлекает список колонок и агрегатные функции из токенов

    А так же преобразует условия ('MIN', 'MAX', 'AVG', 'COUNT', 'SUM', 'FROM')
    в хештаблицу для удобной работы в дальнейшем

    :param tokens: список токенов от tokenize().
    :return: tuple (список колонок, словарь агрегата или None).
    :raises ParserError: eсли колонки отсутствуют, запятая висячая,
                         или синтаксис агрегатной функции неверный.
    """
    aggregate = None
    columns = []
    ignore = -1
    for idx, i in enumerate(tokens[1:], start=1):

        if i == ',':
            if tokens[idx + 1] in ('MIN', 'MAX', 'AVG', 'COUNT', 'SUM', 'FROM'):
                raise ParserError('Висячая запятая')
            continue

        if idx <= ignore:
            continue

        if i in ('MIN', 'MAX', 'AVG', 'COUNT', 'SUM'):
            if idx + 3 < len(tokens) and tokens[idx + 1] == '(' and tokens[idx + 3] == ')':
                aggregate = {
                    "function": i,
                    "column": tokens[idx + 2]
                }
                ignore = idx + 3
            else:
                raise ParserError("GROUP BY построен неправильно")
        elif i == "FROM":
            break
        else:
            columns.append(i)

    if not columns:
        raise ParserError('Нет столбцов')
    return columns, aggregate


def _parse_from(tokens: str) -> str:
    """Проверяет наличие 'FROM' и извлекает имя таблицы из токенов после 'FROM'

    :param tokens: список токенов от tokenize()
    :return: имя таблицы (строка)
    :raises ParserError: усли FROM отсутствует или после него нет названия
    """
    if 'FROM' in tokens:
        try:
            main_table = tokens[tokens.index('FROM') + 1]
            return main_table
        except IndexError:
            raise ParserError("Отсутствует название файла")
    else:
        raise ParserError('Отсутствует обязательное ключевое слово FROM')



def _parse_join(tokens: str) -> dict:
    """Разбирает конструкцию JOIN ... ON ... = ... в токенах.

    Поддерживает INNER JOIN (INNER - опционально). Определяет основную и
    присоединяемую таблицы, а также ключи для соединения.

    :param tokens: список токенов от tokenize()
    :return: словарь с ключом 'join', содержащий настройки соединения
    :raises ParserError: при любых нарушениях синтаксиса JOIN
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
                raise ParserError('Неправильное использование JOIN с INNER')

        elif join_index - from_index == 2 and 'INNER' not in tokens:
            pass
        else:
            raise ParserError('INNER JOIN error')

        try:
            data_join['join']['main_table'] = tokens[from_index + 1]
            data_join['join']['join_table'] = tokens[join_index + 1]
        except IndexError:
            raise ParserError("Отсутствует название файла")

        if tokens[join_index + 2] == "ON":
            on_index = tokens.index('ON')
            if tokens[on_index + 2] == "=":
                data_join['join']['left_key'] = tokens[on_index + 1]
                try:
                    data_join['join']['right_key'] = tokens[on_index + 3]
                except IndexError:
                    raise ParserError('Нет правого токена join')
            else:
                raise ParserError('Неверное ON')
        else:
            raise ParserError('Отсутствует название таблицы')

    else:
        raise ParserError('Отсутствует \'=\' или \'ON\'')

    return data_join


def _parse_where(tokens: str) -> dict:
    """Разбирает конструкцию WHERE в токенах.

    Поддерживает одиночные условия, AND и OR. Каждое условие состоит
    из трёх токенов: column operator value

    :param tokens: список токенов от tokenize()
    :return: словарь с ключами 'logic' и 'conditions'
    :raises ParserError: если WHERE неполное или условие построено неверно
    """
    where_index = tokens.index('WHERE')
    rest = tokens[where_index + 1:]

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
    """Извлекает значение LIMIT из токенов.

    :param tokens: список токенов от tokenize()
    :return: целое число — лимит строк
    :raises ParserError: Если LIMIT отсутствует, не является числом
                         или не указано значение
    """
    limit_index = tokens.index('LIMIT')
    if limit_index + 1 < len(tokens):
        try:
            limit = int(tokens[limit_index + 1])
        except ValueError:
            raise ParserError("LIMIT должен быть числом")
    else:
        raise ParserError("Отсутствует значение LIMIT")

    return limit




def _parse_order(tokens: str) -> tuple:
    """Разбирает конструкцию ORDER BY ... ASC/DESC.

    ASC или DESC - опционально. (ASC - по умолчанию)

    :param tokens: список токенов от tokenize()
    :return: tuple (имя колонки, направление сортировки)
    :raises ParserError: eсли нарушен синтаксис ORDER BY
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
                raise ParserError("Неверный ORDER BY (ORDER BY column (ASC/DESC))")
        else:
            raise ParserError("Неверный ORDER BY")
    else:
        raise ParserError("Отсутствует часть ключевого слова (\'BY\')")

    return order_by, order_direction


def _parse_group(tokens: str) -> str:
    """Разбирает конструкцию GROUP BY ....

    :param tokens: список токенов от tokenize()
    :return: имя колонки для группировки
    :raises ParserError: если нарушен синтаксис GROUP BY
    """
    group_index = tokens.index("GROUP")
    if tokens[tokens.index(group_index) + 1] == 'BY':
        try:
            group_by = tokens[group_index + 2]
        except IndexError:
            raise ParserError("GROUP BY построен неправильно")
    else:
        raise ParserError("BY является обязательным составляющим ключевого слова GROUP BY")

    return group_by


def parse(tokens: list[str]) -> dict:
    """Преобразует список токенов в структуру SQL-подобного запроса

    Анализирует токены, выделяет SELECT, FROM, колонки,
    а так же опциональные части: WHERE, ORDER BY, LIMIT, GROUP BY, JOIN

    :param tokens: список токенов от лексера('tokenize()')
    :return: словарь со структурой запроса
    :raises ParserError: При любой синтаксической ошибке в запросе
    """
    data = {

    }
    # aggregate - дополнительный словарь для структуры условий

    if not tokens or tokens[0] != 'SELECT':
        raise ParserError("SELECT не найден")

    data['command'] = 'SELECT'
    columns, aggregate = _parse_columns(tokens)

    if aggregate:
        data['aggregate'] = aggregate
    data['columns'] = columns

    if 'JOIN' in tokens:
        data_join = _parse_join(tokens)
        data = {**data, **data_join}
    else:
        main_table = _parse_from(tokens)
        data['main_table'] = main_table

    if 'WHERE' in tokens:
        where = _parse_where(tokens)
        data['where'] = where

    if 'LIMIT' in tokens:
        limit = _parse_limit(tokens)
        data['limit'] = limit

    if "ORDER" in tokens:
        order_by, order_direction = _parse_order(tokens)
        data['order_by'] = order_by
        data['order_direction'] = order_direction

    if "GROUP" in tokens:
        group_by = _parse_group(tokens)
        data['group_by'] = group_by

    return data