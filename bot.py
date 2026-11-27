
import os
import logging
import asyncio
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI
from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters,
)
from google import genai
from google.genai import types

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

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
Ты — AI-администратор демонстрационного салона BeautyKZ.
Отвечай дружелюбно и профессионально.
Поддерживай русский и казахский языки.
Используй только указанные цены:
Маникюр — 5000 тенге.
Педикюр — 7000 тенге.
Укладка волос — 8000 тенге.
Окрашивание — от 15000 тенге.
Не выдумывай адрес, телефон или свободное время.
Помогай клиентам разобраться с услугами и записью.
"""

telegram_app = Application.builder().token(BOT_TOKEN).build()


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Здравствуйте! 💎\n"
        "Я AI-администратор BeautyKZ.\n"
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
            "BeautyKZ — демонстрационный салон.\n"
            "Контактная информация уточняется."
        )
        return

    if message == "📅 Записаться":
        context.user_data["booking"] = True
        await update.message.reply_text(
            "Напишите ваше имя, услугу и желаемую дату."
        )
        return

    if context.user_data.get("booking"):
        context.user_data["booking"] = False
        context.user_data["request"] = message
        await update.message.reply_text(
            "Спасибо! Ваша заявка принята "
            "в демонстрационном режиме."
        )
        return

    if message == "🤖 Задать вопрос":
        await update.message.reply_text(
            "Напишите свой вопрос, и я помогу вам!"
        )
        return

    try:
        response = await asyncio.to_thread(
            client.models.generate_content,
            model="gemini-2.5-flash",
            contents=message,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_PROMPT
            ),
        )

        answer = response.text or "Попробуйте задать вопрос иначе."
        await update.message.reply_text(answer)

    except Exception:
        logger.exception("Gemini API error")
        await update.message.reply_text(
            "Сейчас я не могу ответить. Попробуйте позже."
        )


telegram_app.add_handler(CommandHandler("start", start))
telegram_app.add_handler(
    MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message)
)


@asynccontextmanager
async def lifespan(api: FastAPI):
    await telegram_app.initialize()
    await telegram_app.start()
    await telegram_app.updater.start_polling()
    logger.info("BeautyKZ bot started")

    yield

    await telegram_app.updater.stop()
    await telegram_app.stop()
    await telegram_app.shutdown()


api = FastAPI(lifespan=lifespan)


@api.get("/")
async def health():
    return {"status": "online", "bot": "BeautyKZ AI"}


if __name__ == "__main__":
    uvicorn.run(
        api,
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 10000))
    )
    
          
