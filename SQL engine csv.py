import csv, re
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

    else:
        return data
    
    return data

# query = "SELECT name, age FROM users.csv WHERE age > 25"
# tokens = tokenize(query)
# parsed = parse(tokens)
# print(parsed)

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

    with open(parced_query['table'], 'r') as file:
        # открываем файл в режиме чтения, table = users.csv
        reader = csv.DictReader(file)
        # reader теперь объект DictReader

        if parced_query['columns'] == ["*"]:
            print(reader.fieldnames)
        else:
            for col in parced_query['columns']:
                print(col, end=' ')
            print()

        where = parced_query.get('where')
       
        # теперь condition = parced_query['where']['conditions']

        if where:
            # если условие есть
            conditions = where.get('conditions')
            logic = where.get('logic')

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
                    # выводим строку по одной на итерацию
                    if parced_query['columns'] == ["*"]:
                        print(row)
                    else:
                        for col in parced_query['columns']:
                            print(row[col], end=' ')
                            # row здесь dict, col название колонки, выходит row['age']
                        print()
                
        else:
            # WHERE отсутствует
            for row in reader:
                if parced_query['columns'] == ['*']:
                    print(row)
                else:
                    for col in parced_query['columns']:
                        print(row[col], end=' ')
                    print()   
            

# Тест 1: простое условие
print("=== Тест 1: age > 20 ===")
execute(parse(tokenize("SELECT name, age FROM users.csv WHERE age > 20")))

# Тест 2: AND
print("\n=== Тест 2: age > 20 AND stack = 'Python' ===")
execute(parse(tokenize("SELECT name, stack, age FROM users.csv WHERE age > 20 AND stack = 'Python'")))

# Тест 3: OR
print("\n=== Тест 3: stack = 'Java' OR city = 'SPB' ===")
execute(parse(tokenize("SELECT name, stack, city FROM users.csv WHERE stack = 'Java' OR city = 'SPB'")))

# Тест 4: без WHERE
print("\n=== Тест 4: без WHERE ===")
execute(parse(tokenize("SELECT name, salary FROM users.csv")))

# Тест 5: все колонки с условием
print("\n=== Тест 5: SELECT * WHERE salary >= 75000 ===")
execute(parse(tokenize("SELECT * FROM users.csv WHERE salary >= 75000")))

# Тест 6: три условия через AND
print("\n=== Тест 6: city = 'MSK' AND age < 40 AND salary > 80000 ===")
execute(parse(tokenize("SELECT * FROM users.csv WHERE city = 'MSK' AND age < 40 AND salary > 80000")))
