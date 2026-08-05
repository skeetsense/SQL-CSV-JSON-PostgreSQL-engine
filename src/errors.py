from logger import logger

class EngineError(Exception):
    """Базовый код для всех ошибок движка"""

    # EngineError - наследует от класса Exception - конструктора
    def __init__(self, message: str):
        self.message = message
        super().__init__(message)
        # историческая ошибка))
        # магическая кнопочка "сделать исключением"
        # ну и после нее сообственно, сохраняем ошибку в лог
        logger.error(str(self)) # <- запись лога в красивую обертку

    def __str__(self) -> str:
        """Красивое представление ошибки для пользователя"""
        return f'[ERROR] {self.message}'

    def __repr__(self) -> str:
        """Представление для откладки"""
        return f'{self.__class__.__name__}("{self.message}")'


class ParserError(EngineError):
    """Ошибка на уровне парсера запроса"""
    def __str__(self) -> str:
        return f'[ERROR][ПАРСИНГ] {self.message}'


class ExecutorError(EngineError):
    """Ошибка на уровне выполнения запроса"""
    def __str__(self) -> str:
        return f'[ERROR][ИСПОЛНИТЕЛЬ] {self.message}'


class DatabaseError(EngineError):
    """Ошибка на уровне работы с БД"""
    def __str__(self) -> str:
        return f'[ERROR][БД] {self.message}'


class LogicError(EngineError):
    """Ошибка на уровне логики(utils)"""
    def __str__(self) -> str:
        return f'[ERROR][ЛОГИКА] {self.message}'

