import logging
from pathlib import Path


def setup_logger() -> logging.Logger:
    """Настраивает и возвращает logger для проекта 'sql_engine'

    создает папку '/logs/' (если ее нет) и настраивает два обработчика:
    - файловый (запись в 'logs/engine.log')
    - консольный (вывод в терминал)
    оба используют уровень DEBUG и формат
    "%(asctime)s - %(name)s - %(levelname)s - %(message)s"

    :return: готовый к использованию объект логгера
    """

    # создаем папку с родителями, если ее нет
    # exist_ok=True - 'не выдывай ошибку если папка существует'
    Path("logs").mkdir(parents=True, exist_ok=True)
    # строим путь к файлу ('logs/engine.log')
    log_file = Path("logs") / "engine.log"

    logger = logging.getLogger("sql_engine")
    # объект логгера, 'sql_engine' - имя, необходимо,
    # чтобы различать логги от разных модулей/частей движка
    formatter = logging.Formatter("%(asctime)s - %(name)s - %(levelname)s - %(message)s")

    file_handler =  logging.FileHandler(log_file)
    # файловый обработчик, он будет записывать логи в файл
    file_handler.setLevel(logging.DEBUG)
    # общий уровень логгирования | debug - принимай от всех уровней
    file_handler.setFormatter(formatter)
    # опредляет как будет выглядеть каждая строка в логе
    logger.addHandler(file_handler)
    # добавляем объект файлового обработчика в логгер

    stream_handler = logging.StreamHandler()
    # консольный обработчик
    stream_handler.setLevel(logging.DEBUG)
    stream_handler.setFormatter(formatter)
    logger.addHandler(stream_handler)
    # выводит логи к консоль, чтобы их было видно при откладке

    return logger


logger = setup_logger()
# просто импортируем в необходимые места