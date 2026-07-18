import psycopg2
from psycopg2 import extras

def fetch_all_from_postgres(source_dict):
    con = psycopg2.connect(
        # подключаемся к таблице
        dbname=source_dict['dbname'],
        user=source_dict['user'],
        password=source_dict['password'],
        host=source_dict['host'],
        # явно указываем именованные параметры
    )
    cur = con.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    # создали курсор
    # параметр говорит возвращать строки в виде словарей

    cur.execute(f'SELECT * FROM {source_dict['table']}')
    rows = cur.fetchall()
    cur.close()
    con.close()
    return rows