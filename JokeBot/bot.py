import asyncio
import json
import logging
import random

from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from apscheduler.schedulers.asyncio import AsyncIOScheduler

from config import BOT_TOKEN, TIMEZONE, BASE_DIR
import database as db

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

if not BOT_TOKEN:
    raise ValueError("Не указан BOT_TOKEN в файле .env")

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()
scheduler = AsyncIOScheduler(timezone=TIMEZONE)

with open(BASE_DIR / "jokes_docx.json", encoding="utf-8") as file:
    JOKES = json.load(file)

CATEGORIES = {
    "student": "Студенческие 👨‍🎓",
    "famaly": "Семейные 🧑‍👩‍👧",
    "absurd": "Абсурдные 🙃",
    "black": "Чёрный юмор 🖤",
    "job": "Работа 👷",
}

def category_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=name, callback_data=f"cat:{key}")]
        for key, name in CATEGORIES.items()
    ])

def rating_keyboard(delivery_id):
    return InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text=f"{n} ⭐", callback_data=f"rate:{delivery_id}:{n}")
        for n in range(1, 6)
    ]])

async def send_joke(user_id, category):
    jokes = JOKES.get(category, [])
    if not jokes:
        logger.warning("Нет анекдотов для категории %s", category)
        return
    joke = random.choice(jokes)
    delivery_id = await db.save_delivery(user_id, joke, category)
    await bot.send_message(
        user_id, f"😂 <b>Анекдот дня!</b>\n\n{joke}\n\n⭐ <b>Оцени этот анекдот:</b>",
        parse_mode="HTML", reply_markup=rating_keyboard(delivery_id))

@dp.message(Command("start"))
async def start(message: Message):
    await db.add_user(message.from_user.id)
    await message.answer("👋 Привет! Я JokeBot!\n\nВыбери категорию юмора:",
                         reply_markup=category_keyboard())

@dp.callback_query(F.data.startswith("cat:"))
async def select_category(callback: CallbackQuery):
    category = callback.data.split(":", 1)[1]
    if category not in CATEGORIES:
        await callback.answer("Неизвестная категория", show_alert=True)
        return
    await db.add_user(callback.from_user.id)
    await db.set_category(callback.from_user.id, category)
    await callback.answer("Категория сохранена!")
    await callback.message.edit_text(
        f"✅ Категория сохранена: {CATEGORIES[category]}\n\n"
        "Каждый день в 09:00 ты будешь получать анекдот.\n\n"
        "/joke — получить анекдот сейчас\n/category — изменить категорию\n/stats — статистика")

@dp.message(Command("category"))
async def change_category(message: Message):
    await db.add_user(message.from_user.id)
    await message.answer("Выбери новую категорию:", reply_markup=category_keyboard())

@dp.message(Command("joke"))
async def get_joke(message: Message):
    category = await db.get_category(message.from_user.id)
    if not category:
        await message.answer("Сначала выбери категорию:", reply_markup=category_keyboard())
        return
    await send_joke(message.from_user.id, category)

@dp.callback_query(F.data.startswith("rate:"))
async def rate_joke(callback: CallbackQuery):
    try:
        _, delivery_id, score = callback.data.split(":")
        delivery_id, score = int(delivery_id), int(score)
    except (ValueError, AttributeError):
        await callback.answer("Некорректная оценка", show_alert=True)
        return
    if not 1 <= score <= 5:
        await callback.answer("Некорректная оценка", show_alert=True)
        return
    if not await db.save_rating(delivery_id, callback.from_user.id, score):
        await callback.answer("Анекдот не найден", show_alert=True)
        return
    await callback.answer("Спасибо за оценку!")
    await callback.message.edit_reply_markup(reply_markup=None)
    await callback.message.answer(f"Твоя оценка: {'⭐' * score}\nСпасибо за обратную связь!")

@dp.message(Command("stats"))
async def statistics(message: Message):
    total, rated, average = await db.get_stats(message.from_user.id)
    average_text = f"{average:.2f} ⭐" if average is not None else "Пока нет оценок"
    await message.answer(
        "📊 <b>Твоя статистика:</b>\n\n"
        f"😂 Получено анекдотов: {total}\n⭐ Оценено: {rated}\n"
        f"📈 Средняя оценка: {average_text}", parse_mode="HTML")

async def daily_jokes():
    for user_id, category in await db.get_all_users():
        try:
            await send_joke(user_id, category)
            await asyncio.sleep(0.05)
        except Exception:
            logger.exception("Ошибка отправки пользователю %s", user_id)

async def main():
    await db.init_db()
    scheduler.add_job(daily_jokes, "cron", hour=9, minute=0,
                      id="daily_jokes", replace_existing=True)
    scheduler.start()
    logger.info("JokeBot запущен")
    try:
        await dp.start_polling(bot)
    finally:
        scheduler.shutdown(wait=False)
        await bot.session.close()

if __name__ == "__main__":
    asyncio.run(main())
