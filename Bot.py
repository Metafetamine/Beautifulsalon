
import os
import logging
from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters,
)
from google import genai

logging.basicConfig(level=logging.INFO)

BOT_TOKEN = os.environ["BOT_TOKEN"]
GEMINI_API_KEY = os.environ["GEMINI_API_KEY"]

client = genai.Client(api_key=GEMINI_API_KEY)

SERVICES = {
    "Маникюр": "5 000 ₸",
    "Педикюр": "7 000 ₸",
    "Укладка волос": "8 000 ₸",
    "Окрашивание": "от 15 000 ₸",
}

MENU = [
    ["💅 Услуги и цены"],
    ["📅 Записаться", "🤖 Задать вопрос"],
    ["📞 Контакты"],
]

SYSTEM_PROMPT = """
Ты — вежливый AI-администратор вымышленного салона BeautyKZ.
Отвечай на русском или казахском языке в зависимости от клиента.
Используй только следующие цены:
Маникюр — 5000 тенге.
Педикюр — 7000 тенге.
Укладка волос — 8000 тенге.
Окрашивание — от 15000 тенге.
Не выдумывай свободное время записи.
Если клиент хочет записаться, помоги собрать его имя,
интересующую услугу и желаемую дату.
"""

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Здравствуйте! Я AI-администратор BeautyKZ 💎\n"
        "Чем могу помочь?",
        reply_markup=ReplyKeyboardMarkup(
            MENU, resize_keyboard=True
        ),
    )

async def handle_message(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    message = update.message.text

    if message == "💅 Услуги и цены":
        text = "\n".join(
            f"{name}: {price}"
            for name, price in SERVICES.items()
        )
        await update.message.reply_text(text)
        return

    if message == "📞 Контакты":
        await update.message.reply_text(
            "BeautyKZ\n"
            "Демонстрационный салон.\n"
            "Адрес и телефон уточняются."
        )
        return

    if message == "📅 Записаться":
        context.user_data["booking"] = True
        await update.message.reply_text(
            "Давайте оформим заявку!\n"
            "Напишите ваше имя и желаемую услугу."
        )
        return

    if context.user_data.get("booking"):
        context.user_data["booking"] = False
        context.user_data["request"] = message
        await update.message.reply_text(
            "Спасибо! Ваша заявка принята в демонстрационном режиме.\n"
            "Администратор сможет связаться с вами после подключения."
        )
        return

    await update.message.reply_text("Думаю над ответом...")

    try:
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=SYSTEM_PROMPT + "\nСообщение клиента: " + message,
        )
        await update.message.reply_text(
            response.text or "Попробуйте задать вопрос иначе."
        )
    except Exception:
        logging.exception("Gemini error")
        await update.message.reply_text(
            "Не удалось получить ответ. Попробуйте позже."
        )

def main():
    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(
        MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message)
    )

    app.run_polling()

if __name__ == "__main__":
    main()
          
