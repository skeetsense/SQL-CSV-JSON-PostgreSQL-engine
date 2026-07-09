# Базовый образ с Python
FROM python:3.12-slim

# установим рабочую директорию внутри контейнера
WORKDIR /app

# скопируем всё из текущей папки в контейнер
COPY . .

# установим зависимости
RUN pip install --no-cache-dir fastapi uvicorn

# откроем порт 8000
EXPOSE 8000

# команда при запуске контейнера
CMD ["uvicorn", "api:app", "--host", "0.0.0.0", "--port", "8000"]

# docker build -t sql-engine .
# docker run -p 8000:8000 sql-engine