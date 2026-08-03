import psycopg2
from psycopg2 import extras

def fetch_all_from_postgres(table_pg: dict, table_name: str) -> list[dict]:
    """Адаптер для подключения к БД и возвращает все строки из указанной таблицы

    Использует параметры подключения из 'source_dict', который
    должен содержать ключи: 'dbname', 'user', 'password', 'host'.
    Выполняет запрос 'SELECT * FROM {table_name}' и возвращает результат

    :param table_pg: словарь с параметрами подключения к БД
    :param table_name: имя таблицы в БД для запроса
    :return: list[dict] с данными из таблицы для дальнейшей обработки
    """

    con = psycopg2.connect(
        # подключаемся к таблице
        dbname=table_pg['dbname'],
        user=table_pg['user'],
        password=table_pg['password'],
        host=table_pg['host'],
        # явно указываем именованные параметры
    )
    cur = con.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    # создали курсор
    # параметр говорит возвращать строки в виде словарей

    cur.execute(f'SELECT * FROM {table_name}')
    rows = cur.fetchall()
    # используется для извлечения всех оставшихся строк из результата SQL-запроса
    cur.close()
    con.close()
    return rows