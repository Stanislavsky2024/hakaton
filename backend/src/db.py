'''
Асинхронная реализация пула соединений. В файле __init__ нужно будет обернуть запуск сервиса в
with DatabasePool() as db:
    run_service(db)

Передаем в run_service объект класса DatabasePool для корректной работы взаимодействия с бд
Также в каждый метод обращения к бд передаем объект пула(db)
'''

from flask import current_app, g
from psycopg.conninfo import make_conninfo
from psycopg_pool import ConnectionPool
import dotenv
import os
import redis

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


'''
Аналогично DatabasePool - сделать один экземпляр пула через with as на уровне приложения
'''

class RedisPool:
    def __init__(self, n: int = 3):
        host = os.getenv('REDIS_HOST', 'localhost')
        port = int(os.getenv('REDIS_PORT', 6379))
        password = os.getenv('REDIS_PASSWORD')

        if not password:
            raise ValueError("Не задана обязательная переменная окружения: REDIS_PASSWORD")

        self.pools = [redis.ConnectionPool(
            host = host,
            port = port,
            password = password,
            db = i,
            max_connections = 30,
            socket_connect_timeout = 5,
            socket_timeout = 5,
            health_check_interval = 30,
            decode_responses = True
        ) for i in range(n)]

    def pool_stop(self):
        for pool in self.pools:
            pool.disconnect()

    def __getitem__(self, index: int) -> redis.ConnectionPool:
        return self.pools[index]

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.pool_stop()

    def get_client(self, db_index: int = 0) -> redis.Redis:
        return redis.Redis(connection_pool = self.pools[db_index])

def get_redis() -> RedisPool:
    if "redis" not in g:
        g.redis = current_app.extensions["redis"]
    return g.redis

def get_db() -> DatabasePool:
    if "db" not in g:
        g.db = current_app.extensions["db"]
    return g.db