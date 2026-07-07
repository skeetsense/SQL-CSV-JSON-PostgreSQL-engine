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

    if 'LIMIT' in tokens:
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

            limit = parced_query.get('limit')
            output_count = 0
            # если LIMIT нету в запросе = None | счетчик для limit
            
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
                        # выводим строку по одной за итерацию
                        if parced_query['columns'] == ["*"]:
                            print(row)
                        else:
                            for col in parced_query['columns']:
                                print(row[col], end=' ')
                                # row здесь dict, col название колонки, выходит row['age']
                            print()
                        output_count += 1
                        if limit and output_count >= limit:
                            break
                    
            else:
                # WHERE отсутствует
                for row in reader:
                    if parced_query['columns'] == ['*']:
                        print(row)
                    else:
                        for col in parced_query['columns']:
                            print(row[col], end=' ')
                        print()
                    output_count += 1
                    if limit and output_count >= limit:
                        break
    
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
                limit = parced_query.get('limit')
                output_count = 0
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
                            if parced_query['columns'] == ["*"]:
                                print(row)
                            else:
                                for col in parced_query['columns']:
                                    print(row[col], end=' ')
                                print()
                            output_count += 1
                            if limit and output_count >= limit:
                                break
                    
                else:
                    for row in data:
                        # тут тоже data
                        if parced_query['columns'] == ['*']:
                            print(row)
                        else:
                            for col in parced_query['columns']:
                                print(row[col], end=' ')
                            print()
                        output_count += 1
                        if limit and output_count >= limit:
                            break
            else:
                print('Файл пуст')
    
    else:
        print(f'Неподдерживаемый формат файла - {table}')


# все колонки
execute(parse(tokenize("SELECT * FROM users.json WHERE salary >= 75000")))

# CSV + LIMIT
execute(parse(tokenize("SELECT * FROM users.csv LIMIT 3")))
execute(parse(tokenize("SELECT name, age FROM users.csv WHERE age > 20 LIMIT 2")))

# JSON + LIMIT
execute(parse(tokenize("SELECT * FROM users.json LIMIT 2")))
execute(parse(tokenize("SELECT name, city FROM users.json WHERE age > 20 LIMIT 1")))
