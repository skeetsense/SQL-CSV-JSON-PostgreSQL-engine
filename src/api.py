from fastapi import FastAPI, HTTPException, Query
# FastAPI - класс для создания приложения
# HTTPException - для возвращения ошибок с правильными http-codes
# query - описать параметр запроса в URL (то что после ?q=)
from parser import tokenize, parse
from SQLEngine import execute
# ну и импортируем с нашего файла 3 главные функции 


app = FastAPI(
    title="SQK-CSV-JSON Engine API",
    description="API для SQL-подобных запросов к CSV и JSON файлам",
    version="1.0"
)
# информация необязательна, она отобразится в /docs, так красивее чем без этого

@app.get("/")
# обязательный декоратор, "когда придет запрос get на адрес '/'(корневой) вызови эту функцию"
def root():
    """Возвращает статус сервера и ссылку на документацию"""
    return {"message": "SQL Engine API запущено", "docs": "/docs"}


@app.get("/query")
# обрабатывает запросы get на /query
def run_query(q: str = Query(..., description="SQL-запрос: ")):
    """Выполняет переданный SQL-запрос к движку и возвращает результат в JSON"""

    # q - будет строкой, ... значит - query обязателен или fastapi вернет error 422
    # description - описание документации /docs

    tokens = tokenize(q)
    parsed = parse(tokens)
    # вызываем лексер и парсер

    if isinstance(parsed, dict) and "error" in parsed:
        # если в парсере есть ключ error - выкидываем ошибку 400 (Bad request) и текст ошибки
        raise HTTPException(status_code=400, detail=parsed["error"])
    
    try:
        result = execute(parsed)
        if isinstance(result, dict) and "error" in result:
            raise HTTPException(status_code=400, detail=parsed["Error"])
        # тоже самое что и выше, есть ключ error - выкидываем ошибку и ее текст

        return {"query": q, 'count': len(result), "data": result}
        # все хорошо - возвращаем исходный запрос, кол-во найденных строк и сами данные
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail=f"Файл {parsed.get('table', 'unknown')} не найден")
    # если execute не нашел файл - выкидываем ошибку
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    # любая другая ошибка - 500 (internal server error) с ее текстом


