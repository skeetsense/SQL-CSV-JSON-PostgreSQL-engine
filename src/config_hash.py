import json

_CONFIG_CACHE = None

def config_hash():
    """Загружает и кэширует конфигурацию источников данных из JSON.

    При первом вызове читает '../settings.json', преобразует массив объектов
    в словарь (ключ — значение поля 'name') и сохраняет в глобальный кэш
    _CONFIG_CACHE. При последующих вызовах возвращает кэшированную версию
    без повторного чтения файла.

    :return: словарь с настройками источников данных, ключи — алиасы таблиц,
             значения — словари с параметрами подключения
    """

    global _CONFIG_CACHE

    if _CONFIG_CACHE is not None:
        return _CONFIG_CACHE

    with open('../settings.json', 'r') as file:
        array_settings = json.load(file)
        hash_settings = {}

        for i, elem in enumerate(array_settings):
            hash_settings[elem["name"]] = elem
            elem.pop('name', None)

        _CONFIG_CACHE = hash_settings
        return _CONFIG_CACHE