import json
import os

from dotenv import load_dotenv
load_dotenv()
# обязательно! иначе os.environ не будет видеть
# переменные окружения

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

    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    settings_path = os.path.join(base_dir, 'settings.json')

    with open(settings_path, 'r') as file:
        array_settings = json.load(file)
        hash_settings = {}

        for elem in array_settings:
            # если это БД и префикс есть - собираем конфиг из .env
            if elem.get('type') == 'postgresql' and 'env_prefix' in elem:
                prefix = elem['env_prefix'] + "_"  #  'DB_..._'


                pg_config = {}

                # проходим по всем переменным окружения
                for key, value in os.environ.items():
                    if key.startswith(prefix):
                        # убираем префикс + нижний регистр

                        param_name = key[len(prefix):].lower()
                        pg_config[param_name] = value

                # мержим структуру из settings и .env
                print("DEBUG prefix:", prefix)
                print("DEBUG pg_config:", pg_config)

                elem = {**elem, **pg_config}
                print("DEBUG elem after merge:", elem)

            # сохраняем обработанный элемент под его именем
            hash_settings[elem['name']] = elem
            elem.pop('name', None)

        _CONFIG_CACHE = hash_settings
        return _CONFIG_CACHE