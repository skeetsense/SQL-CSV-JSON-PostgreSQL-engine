from telegram import Update
# класс Update это объект который приходит при каждом событии(текст, id chat, кто отправил)

from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
# application - главный класс, управляет ботом - подключается к апи, принимает сообщения вызывает функции движка
# commandhandler - обрабатывает команды (которые начинаются с /)
# messagehandler - обрабатывает текстовые сообщения(не команды)
# filters - различает типы сообщений
# contexttypes - класс для типизации context, чтобы ide подсказывал методы

from SQLEngine import execute
from parser import tokenize, parse
import os
from dotenv import load_dotenv


load_dotenv()
TOKEN = os.getenv("BOT_TOKEN")

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Обрабатывает команду /start

    Отправляет приветствие и краткую инструкцию пользователю

    """

    # async - асинхронная функция, позволяет обрабатывать много пользователей не зависая
    # пока ждет ответа от апи может обрабатывать другие запросы, крайне важно
    # update - объект с информацией о событии
    # context - сохраняет данные между сообщениями и тд
    
    await update.message.reply_text(
        "Привет! Отправь свой SQL-запрос:\n"
        "Например: SELECT name, age FROM users.csv WHERE age > 20"
    )
    # await - поставь выполнение на паузу пока сообщение не отправится и займись другими задачами
    # update.message - сообщение которое отправил пользователь (в нашем случае - /start)
    # .reply_text() - метод который отправляет ответное сообщение в тот же чат

async def handle_query(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Обрабатывает текстовые сообщения, интерпритируя их как SQL-запросы

    Отправляет запрос движку, форматирует результат и возвращает
    его пользователю в читаемом виде. В случае ошибки выводит
    понятное сообщение.

    """

    query = update.message.text
    # берем текст который написал пользователь

    tokens = tokenize(query)
    parsed = parse(tokens)
    # вызываем лексер и парсер

    if isinstance(parsed, dict) and "error" in parsed:
    # проверяет тип данных(true, false)
        await update.message.reply_text(f"❌ {parsed['error']}")
        return
        # если парсер вернул ошибку - отправляем ошибку пользователю и выходим из функции

    result = execute(parsed)
    if isinstance(result, dict) and "error" in result:
        await update.message.reply_text(f"❌ {result['error']}")
        return
        # абсолютно тоже самое для execute

    if not result:
        await update.message.reply_text("Данные отсутствуют.")
        return
        # если запрос выполнен, но ничего не нашлось - данные отсутствуют

    lines = []
    for row in result:
        lines.append(", ".join(str(i) for i in row.values()))
        # result - list of dicts
        # проходимся по каждому словарю, берем все значения и собираем вместе через запятую
        # ('john, 26' и тд)

    response = "\n".join(lines[:15])
    if len(result) > 15:
        response += f"\n... и еще {len(result) - 15}"
    # склеиваем все строки через перенос строки, показываем ТОЛЬКО первые 15
    # чтобы не было спама в чате

    await update.message.reply_text(response)
    # ну и отправляем ответ пользователю


# ЗАПУСК БОТА
def main():
    app = Application.builder().token(TOKEN).build()
    # создаем объект приложения, передаем токен | build - собирает все настройки
    app.add_handler(CommandHandler('start', start))
    # регистрируем обработчик, когда приходит команда старт - вызываем start()
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_query))
    # обрабатываем, пользователь -> присылает текст(не команда) -> вызываем handle_query
    print("Бот запущен...")
    app.run_polling(drop_pending_updates=True)
    # Запускаем бесконечный цикл, который постоянно проверяет на наличие новых сообщений
    # print - просто как уведомление


if __name__ == "__main__":
    main()
# если файл запущен напрямую, а не импортирован как модуль - вызываем main()

# export http_proxy=http://happ-socks:BLdjfVcpO2p2@127.0.0.1:10808
# export https_proxy=http://happ-socks:BLdjfVcpO2p2@127.0.0.1:10808
# export ALL_PROXY=socks5://happ-socks:BLdjfVcpO2p2@127.0.0.1:10808
# python bot.py
# unset http_proxy
# unset https_proxy
# unset ALL_PROXY
