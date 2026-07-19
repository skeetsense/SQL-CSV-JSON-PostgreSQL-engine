from db_adapter import fetch_all_from_postgres
from db_config import DB_CONFIG
from utils import read_data, process_rows, hash_join


# основная исполняющая функция
def execute(parced_query: dict) -> None:

    if 'error' in parced_query :
        return parced_query
    # если ошибка на уровне лексера/парсера

    # определяем откуда брать данные(таблица)
    if 'join' in parced_query:
        table = parced_query['join']['main_table']
    else:
        table = parced_query['main_table']

    # проверяем, бд или нет
    if table in DB_CONFIG and DB_CONFIG[table].get('type') == 'postgresql':
        source = DB_CONFIG[table]
        data = fetch_all_from_postgres(source, source['table'])
    else:
        data = read_data(table)
        if isinstance(data, dict) and 'error' in data:
            return data

    if data is None:
        return {'error': 'Файл пуст или не поддерживается'}

    # если есть join
    if 'join' in parced_query:
        join_table = parced_query['join']['join_table']
        left_key = parced_query['join']['left_key'].split('.')[1]
        right_key = parced_query['join']['right_key'].split('.')[1]

        join_data = read_data(join_table)
        if join_data is None:
            return {'error': 'Файл для JOIN не найден или пуст'}

        data = hash_join(data, join_data, left_key, right_key)
        if isinstance(data, dict) and 'error' in data:
            return data

    return process_rows(data, parced_query)
