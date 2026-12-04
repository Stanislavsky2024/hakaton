'''
Асинхронная реализация пула соединений. В файле __init__ нужно будет обернуть запуск сервиса в
async with DatabasePool() as db:
    await run_service(db)

Передаем в run_service объект класса DatabasePool для корректной работы взаимодействия с бд
Также в каждый метод обращения к бд передаем объект пула(db)
'''

from psycopg.conninfo import make_conninfo
from psycopg_pool import ConnectionPool
import dotenv
import os

dotenv.load_dotenv()

class DatabasePool:
    def __init__(self):
        dbname = os.getenv('DB_NAME')
        user = os.getenv('DB_USER')
        password = os.getenv('DB_PASSWORD')
        host = os.getenv('DB_HOST', 'localhost')

        if not all([dbname, user, password]):
            raise ValueError("Не заданы обязательные переменные окружения: DB_NAME, DB_USER, DB_PASSWORD")

        conninfo = make_conninfo(
            dbname = dbname,
            user = user,
            password = password,
            host = host,
        )

        self.pool = ConnectionPool(
            conninfo = conninfo,
            min_size = 8,
            max_size = 16,
            max_idle = 300,
            open = False,
        )

    # Позволяет писать `db.connection()` вместо `db.pool.connection()`
    def connection(self):
        return self.pool.connection()

    def pool_start(self):
        self.pool.open()
        self.pool.wait()

    def pool_stop(self):
        self.pool.close()

    def __enter__(self):
        self.pool_start()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.pool_stop()