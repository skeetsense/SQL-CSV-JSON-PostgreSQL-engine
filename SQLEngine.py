import csv, re, json
# Лексер, парсер AND/OR, CSV-files

# лексер
def tokenize(query: str) -> list[str]:
    token_pattern = r'(>=|<=|!=|=|>|<|,|;|\'.*?\'|\*|\(|\)|[\w.]+)'
    # регулярка, убирает лишние символы из запроса и разбивает на список
    tokens = re.findall(token_pattern, query)
    # преобразуем запрос с помощью регулярки

    keywords = {'SELECT', 'FROM', 'WHERE', 'AND', 'OR', 'LIMIT', 'ORDER', 'BY', 'GROUP', 'MIN', 'MAX', 'COUNT', 'AVG', 'SUM', 'INNER', 'JOIN', 'ON'}
    # ключевые слова для запросов
    tokens = [t.upper() if t.upper() in keywords else t for t in tokens]
    # приводит все ключевые слова в верхний регистр
    # select -> SELECT
    return tokens

# парсер
def parse(tokens: list[str]) -> dict:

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

    if tokens[0] != 'SELECT':
        # если запрос начат неправильно, не с ключевого слова
        return {"error": "SELECT не найден"}
    
    data['command'] = 'SELECT'
    # в ином случае command = select
    columns = []
    # список для столбцов

    ignore = -1
    for idx, i in enumerate(tokens[1:], start=1):

        if idx <= ignore:continue

        if i in (','): continue

        if i in ('MIN', 'MAX', 'AVG', 'COUNT', 'SUM'):
            if idx + 3 < len(tokens) and tokens[idx+1] == '(' and tokens[idx+3] == ')':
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
    
    if aggregate:
        data['aggregate'] = aggregate

    data['columns'] = columns
    # присваиваем ключу значение списка из пред. цикла


    if 'JOIN' in tokens and 'ON' in tokens and '=' in tokens:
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
                data['join']['right_key'] = tokens[on_index + 3]
            else:
                return {'error': 'неверное on'}
            
        else:
            return {'error': 'отсутствует ON after JOIN'}
        
    else:
        try:
            data['main_table'] = tokens[tokens.index('FROM')+1]
        except IndexError:
            return {"error": "Отсутствует название файла"}
            # берем название файла, оно в любом случае будет после FROM


    if 'WHERE' in tokens:
        # если есть условие(логика) в запросе
        where_index = tokens.index('WHERE')
        rest = tokens[where_index + 1:]
        # получаем список после where

        if len(rest) < 3:
            return {"error": "Отсутствует column/operator/value"}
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
                return {"error": "IndexError  |  group by построен неправильно"}
        else:
            {"error": "GROUP !!BY!!"}
    
    return data

# переводит значение в число, все элементы таблицы csv-file - являются строкой
def to_number(s):
    try:
        return int(s)
    except ValueError:
        try:
            return float(s)
        except:
            return s

# функция для проверки условий
def check_condition(condition: dict, row: dict) -> bool:
    operator = condition['operator']
    column = to_number(row[condition['column']])
    value = to_number(condition['value'].strip("'"))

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
        catalog[row[right_key]] = row
        # создали каталог, было [{}] -> стало {{}}, для O(1) поиска

    # склеиваем данные 
    result = []
    for main_row in main_rows:
        if main_row[left_key] in catalog:

            # берем строку main_row - и достаем значение по ключу left_key
            # left_key = right_key - обязательно
            # тут мы смотрим есть ли это значение среди ключей в catalog - поиск совпадений

            join_row = catalog[main_row[left_key]]
            # если проверка прошла - сохраняем полную строку для удобства
            combined_row = {**main_row, **join_row}
            # **main_row | **join_row - распаковка словаря. берет все пары ключ-значение и "высыпает их в новый словарь"

            result.append(combined_row)
            # добавляем склееную строку в результат

    return result

# основная исполняющая функция
def execute(parced_query: dict) -> None:
    table = parced_query['join']['main_table']

    result = []
    # для return _результат

    # определяем формат по расширению
    # -- CSV --
    if table.endswith('.csv'):

        with open(table, 'r') as file:
            # table = users.csv

            reader_main = csv.DictReader(file)  # reader теперь объект DictReader
            where = parced_query.get('where')  #  where = parced_query['where']
            matched_rows = [] # для сортировки строк с последующим выводом
            grouped = False # наш флаг для group by
            
            if 'join' in parced_query:
                join_table = parced_query['join']['join_table']
                left_key = parced_query['join']['left_key'].split('.')[1]
                right_key = parced_query['join']['right_key'].split('.')[1]

                main_rows = list(reader_main)
            
                with open(join_table, 'r') as file:
                    join_rows = list(csv.DictReader(file))
                
                    result_join = hash_join(main_rows, join_rows, left_key, right_key)
                    reader_main = result_join



            if where:
                # если условие есть
                conditions = where.get('conditions')
                # conditions = parced_query['where']['conditions']
                logic = where.get('logic')
                # logic = parced_query['where']['logic']
                

                for row in reader_main:
                    if logic is None:
                        # одно условие
                        match = check_condition(conditions[0], row)
                    elif logic == "AND":
                        # все условия - TRUE
                        match = True
                        for i in conditions:
                            if not check_condition(i, row):
                                match = False
                                break
                    elif logic == "OR":
                        # хотя бы одно TRUE
                        match = False
                        for i in conditions:
                            if check_condition(i, row):
                                match = True
                                break

                    if match:
                        # вместо вывода строк сразу, будем собирать их в один list
                        matched_rows.append(row)
                
                # если есть group by
                if parced_query.get('group_by'):
                    groups = {}
                    # пустой словарь для групп
                    for row in matched_rows:
                        # напомню - matched_rows список словарей | каждый словарь - одна строка
                        key = row[parced_query['group_by']]
                        # берем значение колонки по которой будем группировать
                        if key not in groups:
                            groups[key] = []
                            # если такой ключ впервые встречается - создаем пустой список для него 
                        groups[key].append(row)
                        # текущ. строку добавляем в список своей группы

                    grouped_result = []
                    # пустой список для результатов группировки
                    agg = parced_query['aggregate']
                    # agg = {'function': 'COUNT', 'column': 'name'}
                    func_name = agg['function']
                    # func_name = 'COUNT'
                    col_name = agg['column']
                    # col_name = 'name'

                    for key, rows in groups.items():
                        # проходим по каждой группе, где: key - значение колонки группировки rows - список строк всей этой группы
                        if func_name == "COUNT":
                            value = len(rows)
                        elif func_name == 'SUM':
                            value = sum(to_number(r[col_name]) for r in rows)
                        # если сумма - суммируем значения колонки col_name по всем строкам группы
                        # to_number - в число
                        # sum() - складывает их, и так все остальные агрегатные функции
                        elif func_name == 'AVG':
                            value = sum(to_number(r[col_name]) for r in rows) / len(rows)
                        elif func_name == 'MAX':
                            value = max(to_number(r[col_name]) for r in rows)
                        elif func_name == 'MIN':
                            value = min(to_number(r[col_name]) for r in rows)
                    
                        new_row = {parced_query['group_by']: key, f"{func_name}_{col_name}":value}
                        # создаем новый словарь - одну строку результата
                        # {'stack': 'Java', 'COUNT_name': 3}
                        grouped_result.append(new_row)
                        # добавляем строку в итоговый список

                    matched_rows = grouped_result
                    # заменяем исходный список на сгруппированный результат 
                    grouped = True
                    # флаг для определения есть group by или нет


                # дальше сортируем
                order_by = parced_query.get('order_by')
                # если сортировки в запросе нету - None, и она не выполнится
                if order_by:
                    reverse = parced_query.get('order_direction') == 'DESC'
                    # ASC или DESC, == 'DESC' дает True -> значит DESC, в противном случае ASC
                    # reverse = True - по убыванию  |  reverse = False - по возрастанию

                    matched_rows.sort(
                        key=lambda r: to_number(r.get(order_by, '')),
                        # для каждого элемента r возвращает значение по которому сортируем
                        # ну и превращаем строку в число если это возможно
                        reverse = reverse
                        # тип сортировки ASC/DESC
                        )
                    # sort - сортирует список по признаку внутри ()


                limit = parced_query.get('limit')
                # нету -> LIMIT = None
                for i, row in enumerate(matched_rows):
                    if limit and i >= limit:
                        break

                    if grouped:
                        # GROUP BY: выводим все поля из сгруппированной строки
                        if parced_query['columns'] == ["*"]:
                            result.append(dict(row))
                        else:
                            # берём все ключи из row
                            result.append(dict(row))

                    else:
                        # и если group by нету
                        if parced_query['columns'] == ['*']:
                            result.append(dict(row))
                            # собираем словарь и добавляем подходящие строки
                        else:
                            row_data = {}
                            for col in parced_query['columns']:
                                row_data[col] = row[col]
                                # проходимся по указаным в запросе колонкам и добавляем их в row_data
                            result.append(row_data)
                            # после конца цикла добавляем в конечный list результат

            else:

                # если WHERE отсутствует
                for row in reader_main:
                    matched_rows.append(row)
                # собираем все строки(без проверки, where нет)

                if parced_query.get('group_by'):
                    groups = {}
                    for row in matched_rows:
                        key = row[parced_query['group_by']]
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
                    
                        new_row = {parced_query['group_by']: key, f"{func_name}_{col_name}":value}
                        grouped_result.append(new_row)

                    matched_rows = grouped_result
                    grouped = True

                order_by = parced_query.get('order_by')
                if order_by:
                    reverse = parced_query.get('order_direction') == 'DESC'
                    matched_rows.sort(
                        key=lambda r: to_number(r.get(order_by, '')),
                        reverse = reverse
                    )


                limit = parced_query.get('limit')
                for i, row in enumerate(matched_rows):
                    if limit and i >= limit:
                        break

                    if grouped:
                        # GROUP BY: выводим все поля из сгруппированной строки
                        if parced_query['columns'] == ["*"]:
                            result.append(dict(row))
                        else:
                            # берём все ключи из row
                            result.append(dict(row))

                    else:
                        if parced_query['columns'] == ['*']:
                            result.append(dict(row))
                        else:
                            row_data = {}
                            for col in parced_query['columns']:
                                row_data[col] = row[col]
                            result.append(row_data)

    
    # -- JSON --
    elif table.endswith('.json'):
        with open(table, 'r') as file:
            data = json.load(file)
            # [{}]

            # все отличие json от csv здесь - заголовки
            # ну и то, что json читается весь сразу, а не построчно
            if len(data) > 0:

                # headers = list(data[0].keys())
                # if parced_query['columns'] == ['*']:
                #     print(headers)
                # else:
                #     for col in parced_query['columns']:
                #         print(col, end=" ")
                #     print()

                where = parced_query.get('where')
                matched_rows = []
                # если LIMIT нету в запросе = None | счетчик для limit
                grouped = False

                if 'join' in parced_query:
                    join_table = parced_query['join']['join_table']
                    left_key = parced_query['join']['left_key'].split('.')[1]
                    right_key = parced_query['join']['right_key'].split('.')[1]

                    main_rows = data
                
                    with open(join_table, 'r') as file:
                        join_rows = json.load(file)
                    
                        data = hash_join(main_rows, join_rows, left_key, right_key)

                if where:
                    conditions = where.get('conditions')
                    logic = where.get('logic')


                    for row in data:
                        # тут вместо reader - data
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
                
                    if parced_query.get('group_by'):
                        groups = {}
                        for row in matched_rows:
                            key = row[parced_query['group_by']]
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
                        
                            new_row = {parced_query['group_by']: key, f"{func_name}_{col_name}":value}
                            grouped_result.append(new_row)

                        matched_rows = grouped_result
                        grouped = True

                    order_by = parced_query.get('order_by')
                    if order_by:
                        reverse = parced_query.get('order_direction') == 'DESC'
                        matched_rows.sort(
                            key=lambda r: to_number(r.get(order_by, '')),
                            reverse = reverse
                        )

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
                                    row_data[col] = row[col]
                                result.append(row_data)

                else:
                    for row in data:
                        matched_rows.append(row)

                    if parced_query.get('group_by'):
                        groups = {}
                        for row in matched_rows:
                            key = row[parced_query['group_by']]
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
                        
                            new_row = {parced_query['group_by']: key, f"{func_name}_{col_name}":value}
                            grouped_result.append(new_row)

                        matched_rows = grouped_result
                        grouped = True

                    order_by = parced_query.get('order_by')
                    if order_by:
                        reverse = parced_query.get('order_direction') == 'DESC'
                        matched_rows.sort(
                            key=lambda r: to_number(r.get(order_by, '')),
                            reverse = reverse
                        )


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
                                    row_data[col] = row[col]
                                result.append(row_data)
            else:
                return {"error": "Файл пуст"}
    
    else:
        return {"error": f"Неподдерживаемый формат файла - {table}"}
    
    return result


# 1. Простой INNER JOIN (должен склеить две таблицы)
print(execute(parse(tokenize("SELECT * FROM sales.csv INNER JOIN pizzas.csv ON sales.pizza_id = pizzas.pizza_id"))))

# 2. JOIN с фильтрацией WHERE (только пиццы дороже 500)
print(execute(parse(tokenize("SELECT * FROM sales.csv INNER JOIN pizzas.csv ON sales.pizza_id = pizzas.pizza_id WHERE price > 500"))))

# 3. JOIN с сортировкой ORDER BY DESC (по цене)
print(execute(parse(tokenize("SELECT * FROM sales.csv INNER JOIN pizzas.csv ON sales.pizza_id = pizzas.pizza_id ORDER BY price DESC"))))

# 4. JOIN с LIMIT (только первые 2 строки)
print(execute(parse(tokenize("SELECT * FROM sales.csv INNER JOIN pizzas.csv ON sales.pizza_id = pizzas.pizza_id LIMIT 2"))))

# 5. JOIN с GROUP BY и агрегацией (суммарное количество продаж по каждой пицце)
print(execute(parse(tokenize("SELECT name, SUM(quantity) FROM sales.csv INNER JOIN pizzas.csv ON sales.pizza_id = pizzas.pizza_id GROUP BY name"))))
