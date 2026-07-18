import psycopg2


def test_db():
    try:
        conn = psycopg2.connect(dbname="sk33t_db", user="sk33t", password="", host="localhost")
        cur = conn.cursor()
        cur.execute("SELECT 1 as test;")
        print(cur.fetchone())  # Ожидаем (1,)
        cur.close()
        conn.close()
        print("Подключение успешно!")
    except Exception as e:
        print(f"Ошибка: {e}")


def connect_table():
    conn = psycopg2.connect(dbname="sk33t_db", user="sk33t", password="", host="localhost")
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            name TEXT,
            age INT,
            stack TEXT,
            salary INT,
            city TEXT
        );
    """)

    cur.execute("""
        INSERT INTO users VALUES 
        ('John', 26, 'Java', 80000, 'NY'),
        ('Vlad', 18, 'Python', 60000, 'SPB'),
        ('Diana', 17, 'Rust', 75000, 'NY'),
        ('Mike', 30, 'Java', 90000, 'MSK'),
        ('Anna', 22, 'Python', 65000, 'SPB'),
        ('Tom', 35, 'Go', 120000, 'MSK'),
        ('Kate', 19, 'Java', 55000, 'NY');
    """)

    conn.commit()
    cur.close()
    conn.close()
    print("Таблица создана и данные добавлены!")


connect_table()
