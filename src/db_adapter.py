import psycopg2
from psycopg2 import extras

def fetch_all_from_postgres(table_pg, table_name):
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