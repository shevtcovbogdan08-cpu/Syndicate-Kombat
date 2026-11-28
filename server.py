import asyncio
import html
import logging
import os
import sys

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import CommandStart, CommandObject
from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    MenuButtonWebApp,
    Message,
    WebAppInfo,
)

# Токен и ссылка берутся из переменных окружения хостинга BotHost
BOT_TOKEN = os.getenv("BOT_TOKEN")
WEBAPP_URL = os.getenv("WEBAPP_URL")
CHANNEL_URL = "https://t.me/telegram"  # заглушка, замени на свой канал

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
log = logging.getLogger("syndicate_kombat")

dp = Dispatcher()


def check_env() -> None:
    """Останавливает скрипт с понятной ошибкой, если переменные не заданы."""
    missing = [
        name
        for name, value in (("BOT_TOKEN", BOT_TOKEN), ("WEBAPP_URL", WEBAPP_URL))
        if not value or not value.strip()
    ]
    if missing:
        print(
            "ОШИБКА: не заданы переменные окружения: "
            + ", ".join(missing)
            + ".\nДобавь их в настройках проекта на BotHost и перезапусти бота.",
            file=sys.stderr,
        )
        sys.exit(1)
    if not WEBAPP_URL.strip().startswith("https://"):
        print(
            "ОШИБКА: WEBAPP_URL должен начинаться с https:// "
            "(Telegram не открывает Mini App по другим ссылкам).",
            file=sys.stderr,
        )
        sys.exit(1)


def play_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="🐺 Играть в Syndicate Kombat",
                    web_app=WebAppInfo(url=WEBAPP_URL.strip()),
                )
            ],
            [InlineKeyboardButton(text="📢 Наш канал", url=CHANNEL_URL)],
        ]
    )


def parse_referrer(args: str | None) -> str | None:
    """Достаёт ID пригласившего из хвоста вида ref_12345. Никогда не падает."""
    if not args:
        return None
    args = args.strip()
    if args.startswith("ref_"):
        ref_id = args[4:]
        if ref_id.isdigit():
            return ref_id
    return None


@dp.message(CommandStart())
async def cmd_start(message: Message, command: CommandObject, bot: Bot) -> None:
    user = message.from_user
    name = html.escape(user.first_name) if user and user.first_name else "Босс"

    ref_id = parse_referrer(command.args)
    if ref_id and user and str(user.id) != ref_id:
        log.info("Новый игрок %s пришёл по реферальной ссылке от %s", user.id, ref_id)
        ref_line = "\n🤝 <i>Тебя пригласил свой человек из Синдиката. Он получит свою долю.</i>\n"
    else:
        ref_line = ""
        if command.args:
            log.info("Получен неизвестный start-параметр: %r", command.args)

    text = (
        "🐺 <b>SYNDICATE KOMBAT</b>\n"
        "<i>Ночной мегаполис принадлежит тем, кто не боится крови и крипты.</i>\n\n"
        f"Добро пожаловать, <b>{name}</b>.\n"
        "Ты начинаешь как <b>Одинокий Волк</b>. Твоя цель: стать "
        "<b>Альфа-Императором</b> крипто-мафии.\n"
        f"{ref_line}\n"
        "💰 Тапай монету и копи капитал\n"
        "⛏️ Прокачивай бизнес, команду и крипто-активы\n"
        "🔑 Вскрывай тайные сейфы Синдиката\n"
        "👥 Зови друзей и получай бонусы за их лиги\n\n"
        "Нажми кнопку ниже, Босс. Город ждёт. 🌃"
    )

    await message.answer(text, reply_markup=play_keyboard())

    # Синяя кнопка меню слева от поля ввода именно для этого чата
    try:
        await bot.set_chat_menu_button(
            chat_id=message.chat.id,
            menu_button=MenuButtonWebApp(
                text="🐺 Играть", web_app=WebAppInfo(url=WEBAPP_URL.strip())
            ),
        )
    except Exception as e:  # не роняем бота из-за кнопки меню
        log.warning("Не удалось установить кнопку меню для чата %s: %s", message.chat.id, e)


async def main() -> None:
    check_env()

    bot = Bot(
        token=BOT_TOKEN.strip(),
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )

    # Кнопка меню по умолчанию для всех пользователей бота
    try:
        await bot.set_chat_menu_button(
            menu_button=MenuButtonWebApp(
                text="🐺 Играть", web_app=WebAppInfo(url=WEBAPP_URL.strip())
            )
        )
        log.info("Кнопка меню установлена: %s", WEBAPP_URL.strip())
    except Exception as e:
        log.warning("Не удалось установить кнопку меню по умолчанию: %s", e)

    await bot.delete_webhook(drop_pending_updates=True)
    log.info("Бот запущен")
    try:
        await dp.start_polling(bot)
    finally:
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
