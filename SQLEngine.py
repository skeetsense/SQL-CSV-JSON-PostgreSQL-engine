import csv, re, json
# Лексер, парсер AND/OR, CSV-files


def tokenize(query: str) -> list[str]:
    token_pattern = r'(>=|<=|!=|=|>|<|,|;|\'.*?\'|\*|[\w.]+)'
    # регулярка, убирает лишние символы из запроса и разбивает на список
    tokens = re.findall(token_pattern, query)
    # преобразуем запрос с помощью регулярки

    keywords = {'SELECT', 'FROM', 'WHERE', 'AND', 'OR'}
    # ключевые слова для запросов
    tokens = [t.upper() if t.upper() in keywords else t for t in tokens]
    # приводит все ключевые слова в верхний регистр
    # select -> SELECT
    return tokens


def parse(tokens: list[str]) -> dict:

    data = {

    }
    # основной словарь под запрос
    where = {

    }
    # дополнительный словарь для структуры условия(-ий)

    if tokens[0] != 'SELECT':
        # если запрос начат неправильно, не с ключевого слова
        print('Error - can\'t found "SELECT"')
        return None
    
    data['command'] = 'SELECT'
    # в ином случае command = select
    columns = []
    # список для столбцов

    for i in tokens[1:]:
        # пропускаем SELECT из цикла
        if i != 'FROM':
            # цикл будет работать пока не встретит FROM
            if i == ',': continue
            # пропускаем ','
            columns.append(i)
        else:
            break

    data['columns'] = columns
    # присваиваем ключу значение списка из пред. цикла
    try:
        data['table'] = tokens[tokens.index('FROM')+1]
    except IndexError:
        print('Error - отсутствует название файла')
        return None
    # берем название файла, оно в любом случае будет после FROM


    if 'WHERE' in tokens:
        # если есть условие(логика) в запросе
        where_index = tokens.index('WHERE')
        rest = tokens[where_index + 1:]
        # получаем список после where

        if len(rest) < 3:
            print('Неверный запрос | Отсутствует column/operator/value')
            return None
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
                print('Условие построенно неправильно')
                return None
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
                print('Error - LIMIT должен быть int')
                return None
        else:
            print('Error - неверный запрос | отсутствует значение LIMIT')
    except:
        pass
    
    # проверка на ORDER BY ... ASC/DESC
    if "ORDER" in tokens and "BY" in tokens:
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
                print("Не верный запрос | ORDER BY !!name!! (ASC/DESC)")
        
        else:
            print("Error - неверный ORDER BY")
        

    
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

def execute(parced_query: dict) -> None:
    table = parced_query['table']

    # определяем формат по расширению
    # -- CSV --
    if table.endswith('.csv'):

        with open(parced_query['table'], 'r') as file:
            # открываем файл в режиме чтения, table = users.csv
            reader = csv.DictReader(file)
            # reader теперь объект DictReader

            if parced_query['columns'] == ["*"]:
                print(reader.fieldnames)
                # * - значит вывод всех заголовков
            else:
                for col in parced_query['columns']:
                    print(col, end=' ')
                print()
                # или выводим все заголовки которые указаны в запросе
                # дополнительный print чтобы строки не слипались после end = " "

            where = parced_query.get('where')
            # where = parced_query['where']
            matched_rows = []
            # для сортировки строк с последующим выводом
            
            if where:
                # если условие есть
                conditions = where.get('conditions')
                # conditions = parced_query['where']['conditions']
                logic = where.get('logic')
                # logic = parced_query['where']['logic']
                

                for row in reader:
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


                # ну и вывод с LIMIT
                limit = parced_query.get('limit')
                # нету -> LIMIT = None
                for i, row in enumerate(matched_rows):
                    if limit and i >= limit:
                        break
                    if parced_query['columns'] == ['*']:
                        print(row)
                    else:
                        for col in parced_query['columns']:
                            print(row[col], end=' ')
                        print()

            else:
                # если WHERE отсутствует
                for row in reader:
                    matched_rows.append(row)
                # собираем все строки(без проверки, where нет)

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
                    if parced_query['columns'] == ['*']:
                        print(row)
                    else:
                        for col in parced_query['columns']:
                            print(row[col], end=' ')
                        print()

    
    # -- JSON --
    elif table.endswith('.json'):
        with open(table, 'r') as file:
            data = json.load(file)
            # [{}]

            # все отличие json от csv здесь - заголовки
            # ну и то, что json читается весь сразу, а не построчно
            if len(data) > 0:
                headers = list(data[0].keys())
                if parced_query['columns'] == ['*']:
                    print(headers)
                else:
                    for col in parced_query['columns']:
                        print(col, end=" ")
                    print()

                where = parced_query.get('where')
                matched_rows = []
                # если LIMIT нету в запросе = None | счетчик для limit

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
                        if parced_query['columns'] == ['*']:
                            print(row)
                        else:
                            for col in parced_query['columns']:
                                print(row[col], end=' ')
                            print()

                else:
                    for row in data:
                        matched_rows.append(row)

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
                        if parced_query['columns'] == ['*']:
                            print(row)
                        else:
                            for col in parced_query['columns']:
                                print(row[col], end=' ')
                            print()
            else:
                print('Файл пуст')
    
    else:
        print(f'Неподдерживаемый формат файла - {table}')


# ORDER BY ASC (по умолчанию)
execute(parse(tokenize("SELECT name, age FROM users.csv ORDER BY age")))

# ORDER BY DESC
execute(parse(tokenize("SELECT name, age FROM users.csv ORDER BY age DESC")))

# ORDER BY + WHERE
execute(parse(tokenize("SELECT name, salary FROM users.csv WHERE age > 20 ORDER BY salary DESC")))

# ORDER BY + LIMIT
execute(parse(tokenize("SELECT name, age FROM users.csv ORDER BY age DESC LIMIT 3")))

# ORDER BY для JSON
execute(parse(tokenize("SELECT name, age FROM users.json ORDER BY age")))

# ORDER BY + WHERE + LIMIT
execute(parse(tokenize("SELECT name, age FROM users.csv WHERE age > 20 ORDER BY age ASC LIMIT 2")))
