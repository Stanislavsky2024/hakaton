from src import create_app
from src.db import *

app = create_app()

if __name__ == "__main__":
    try:
        app.run()
    except Exception as e:
        print(str(e))
    finally:
        app.config['db'].pool_stop()
        app.extensions['redis'].pool_stop()


