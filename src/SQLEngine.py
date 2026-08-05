from FirstPetProject.src.utils import config_hash
from db_adapter import fetch_all_from_postgres
from utils import read_data, process_rows, hash_join
from errors import ExecutorError, ParserError, LogicError


def execute(parced_query: dict) -> list[dict]:
    """Главный исполнитель. Выполняет SQL-подобный запрос к данным из различных источников

    Определяет источник данных (CSV, JSON, PostgreSQL) через конфиг,
    при необходимости выполняет JOIN, затем передает данные в 'process_rows()'
    для фильтрации, сортировки и группировки

    :param parced_query: структура запроса от парсера
    :return: list[dict]]
    :raises LogicError|ExecutorError|ParserError: ошибка из уровней логики, парсера
             или ошибка при обработке
    """
    try:
        config = config_hash()
        # определяем откуда брать данные(таблица)
        if 'join' in parced_query:
            table = parced_query['join']['main_table']
        else:
            table = parced_query['main_table']

        # проверяем, бд или нет
        if table in config and config[table].get('type') == 'postgresql':
            source = config[table]
            data = fetch_all_from_postgres(source, source['table'])
        else:
            data = read_data(table)

        if data is None:
            raise ExecutorError('Файл пуст или не поддерживается')

        # если есть join
        if 'join' in parced_query:
            join_table = parced_query['join']['join_table']
            left_key = parced_query['join']['left_key'].split('.')[1]
            right_key = parced_query['join']['right_key'].split('.')[1]


            if join_table in config and config[join_table].get("type") == "postgresql":
                join_data = fetch_all_from_postgres(config[table], config[join_table]['table'])
            else:
                join_data = read_data(join_table)

            if join_data is None:
                raise ExecutorError('Файл для JOIN не найден или пуст')

            data = hash_join(data, join_data, left_key, right_key)

        return process_rows(data, parced_query)

    except ExecutorError as e:
        return {'error': str(e)}
    except LogicError as e:
        return {'error': str(e)}
    except ParserError as e:
        return {'error': str(e)}
