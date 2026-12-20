
import os
import json
import random
import logging
import shutil
import subprocess

from telegram import (
    Update,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    ReplyKeyboardMarkup
)

from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    ConversationHandler,
    ContextTypes,
    filters
)

def load_dotenv(path=".env"):
    try:
        with open(path, encoding="utf-8") as env_file:
            for line in env_file:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, value = line.split("=", 1)
                key = key.strip()
                value = value.strip().strip("\"'")
                if key:
                    os.environ.setdefault(key, value)
    except FileNotFoundError:
        pass


load_dotenv()

# ==========================================
# НАСТРОЙКИ
# ==========================================

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)

# Вставь новый токен через переменную окружения BOT_TOKEN
TOKEN = os.getenv("BOT_TOKEN")


if not TOKEN:
    raise ValueError("Не найден BOT_TOKEN Укажи токен бота.")


# Состояния диалога
WAITING_NAME, WAITING_LANGUAGE = range(2)


# ==========================================
# JSON ХРАНИЛИЩЕ
# ==========================================

# users.json находится рядом с bot.py
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

USERS_FILE = os.path.join(BASE_DIR, "users.json")

# Все профили пользователей
users_data = {}


# Загрузка профилей из JSON
def load_users():

    if not os.path.exists(USERS_FILE):
        print("Файл users.json не найден. Будет создан новый.")
        return {}

    try:
        with open(USERS_FILE, "r", encoding="utf-8") as file:
            data = json.load(file)

        if isinstance(data, dict):
            print(f"Загружено профилей: {len(data)}")
            return data

        print("Ошибка: JSON должен содержать словарь.")
        return {}

    except (json.JSONDecodeError, OSError) as error:
        logging.error(f"Ошибка загрузки JSON: {error}")
        return {}


# Сохранение всех профилей в JSON
def save_users():

    try:
        # Сначала записываем во временный файл
        temp_file = USERS_FILE + ".tmp"

        with open(temp_file, "w", encoding="utf-8") as file:
            json.dump(
                users_data,
                file,
                ensure_ascii=False,
                indent=2
            )

        # Заменяем старый файл новым
        os.replace(temp_file, USERS_FILE)

        print("Профили успешно сохранены в users.json")

    except OSError as error:
        logging.error(f"Ошибка сохранения JSON: {error}")


# Автоматическое открытие JSON в VS Code
def open_json_in_vscode():

    code_path = shutil.which("code")

    if code_path is None:
        print(
            "VS Code не найден через команду code. "
            "Файл сохранён, но автоматически не открыт."
        )
        return

    try:
        if os.name == "nt":
            subprocess.Popen(
                f'"{code_path}" --reuse-window "{USERS_FILE}"',
                shell=True
            )
        else:
            subprocess.Popen(
                [code_path, "--reuse-window", USERS_FILE]
            )

        print("users.json открыт в VS Code!")

    except OSError as error:
        logging.error(f"Не удалось открыть VS Code: {error}")


# ==========================================
# КЛАВИАТУРЫ
# ==========================================

# Постоянное меню
reply_keyboard = ReplyKeyboardMarkup(
    [
        ["😊 Настроение", "💡 Совет дня"],
        ["🧠 Факт дня", "ℹ️ О боте"]
    ],
    resize_keyboard=True
)


# Главное меню профиля
def main_menu_keyboard():

    keyboard = [
        [
            InlineKeyboardButton(
                "💾 Сохранить данные",
                callback_data="remember"
            ),
            InlineKeyboardButton(
                "👤 Мой профиль",
                callback_data="profile"
            )
        ],
        [
            InlineKeyboardButton(
                "❓ Помощь",
                callback_data="help"
            )
        ]
    ]

    return InlineKeyboardMarkup(keyboard)


# Кнопка отмены
cancel_keyboard = InlineKeyboardMarkup([
    [
        InlineKeyboardButton(
            "❌ Отмена",
            callback_data="cancel"
        )
    ]
])


# ==========================================
# СПИСКИ СООБЩЕНИЙ
# ==========================================

TIPS = [
    "🌞 Начни утро со стакана воды и небольшой зарядки.",
    "📵 Не проверяй телефон сразу после пробуждения.",
    "🎯 Составь список из трех главных задач на день.",
    "🚶 Проведи хотя бы 20 минут на свежем воздухе.",
    "💧 Не забывай пить воду и делать перерывы.",
    "🎵 Послушай любимую музыку.",
    "🌷 Найди время для себя.",
    "😴 Старайся ложиться спать вовремя.",
    "💪 Не сравнивай себя с другими.",
    "❤️ Поблагодари себя за сегодняшний день."
]


FACTS = [
    "💡 Если каждый день улучшать навыки на 1%, "
    "через год результат может значительно вырасти.",

    "🚀 Первый известный компьютерный баг был "
    "настоящим мотыльком, найденным в 1947 году.",

    "🧠 Программирование развивает навыки решения задач.",

    "💻 Даже опытные программисты регулярно "
    "обращаются к документации."
]


MOODS = [
    "😊 Улыбнись! Сегодня отличный день!",
    "🌈 Не переживай из-за ошибок. Учись на них!",
    "💪 Ты способен на большее, чем думаешь!"
]


JOKES = [
    "😂 Сколько программистов нужно, чтобы вкрутить лампочку? "
    "Ни одного. Это аппаратная проблема.",

    "😂 Программист ставит два стакана: один с водой, "
    "а второй пустой — на случай, если не захочет пить."
]


# ==========================================
# START
# ==========================================

async def start_command(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

    await update.message.reply_text(
        "Привет! 👋 Я твой помощник в учебе и программировании.\n\n"
        "Выбери нужную кнопку в меню ниже!",
        reply_markup=reply_keyboard
    )

    await update.message.reply_text(
        "Также ты можешь сохранить свои данные "
        "или посмотреть свой профиль:",
        reply_markup=main_menu_keyboard()
    )


# ==========================================
# REPLY-КНОПКИ
# ==========================================

async def handle_any_message(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

    user_message = update.message.text

    if user_message == "😊 Настроение":

        await update.message.reply_text(
            random.choice(MOODS)
        )

    elif user_message == "💡 Совет дня":

        await update.message.reply_text(
            random.choice(TIPS)
        )

    elif user_message == "🧠 Факт дня":

        await update.message.reply_text(
            random.choice(FACTS)
        )

    elif user_message == "ℹ️ О боте":

        await update.message.reply_text(
            "ℹ️ О боте:\n\n"
            "Я твой помощник в изучении программирования! "
            "Я делюсь полезными фактами и советами."
        )

    else:

        await update.message.reply_text(
            "😊 Выбери одну из кнопок меню ниже!",
            reply_markup=reply_keyboard
        )


# ==========================================
# HELP
# ==========================================

async def help_command(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

    await update.message.reply_text(
        "📌 СПРАВКА\n\n"
        "😊 Настроение — получить мотивацию.\n"
        "💡 Совет дня — получить полезный совет.\n"
        "🧠 Факт дня — узнать интересный факт.\n"
        "ℹ️ О боте — информация о боте.\n\n"
        "/start — Главное меню\n"
        "/help — Справка\n"
        "/joke — Случайная шутка",
        reply_markup=main_menu_keyboard()
    )


# ==========================================
# INLINE-КНОПКИ
# ==========================================

async def button_handler(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

    query = update.callback_query
    await query.answer()

    if query.data == "profile":

        user_id = str(query.from_user.id)

        user = users_data.get(user_id)

        if not user:

            await query.message.reply_text(
                "📭 Профиль не найден.\n\n"
                "Нажми «Сохранить данные», чтобы создать профиль.",
                reply_markup=main_menu_keyboard()
            )

        else:

            await query.message.reply_text(
                "👤 ТВОЙ ПРОФИЛЬ\n\n"
                f"Имя: {user.get('name', '-')}\n"
                f"Язык изучения: {user.get('language', '-')}",
                reply_markup=main_menu_keyboard()
            )

    elif query.data == "help":

        await query.message.reply_text(
            "Чтобы сохранить данные, нажми "
            "«Сохранить данные».\n\n"
            "Сначала введи свое имя, затем язык изучения.",
            reply_markup=main_menu_keyboard()
        )


# ==========================================
# СОХРАНЕНИЕ ПРОФИЛЯ
# ==========================================

# Начало диалога
async def remember_start(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

    query = update.callback_query
    await query.answer()

    # Очищаем старые временные данные
    context.user_data.pop("name", None)

    await query.message.reply_text(
        "👤 Шаг 1 из 2\n\n"
        "Напиши свое имя:",
        reply_markup=cancel_keyboard
    )

    return WAITING_NAME


# Получение имени
async def received_name(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

    name = update.message.text.strip()

    if not name:

        await update.message.reply_text(
            "Имя не может быть пустым. Попробуй еще раз:"
        )

        return WAITING_NAME

    # Временно сохраняем имя
    context.user_data["name"] = name

    print(f"Получено имя: {name}")

    await update.message.reply_text(
        f"Отлично, {name}! 😊\n\n"
        "🎨 Шаг 2 из 2\n\n"
        "Теперь напиши свой язык которому обучаешься:",
        reply_markup=cancel_keyboard
    )

    # Переходим к следующему состоянию
    return WAITING_LANGUAGE


# Получение языка и сохранение профиля
async def received_language(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

    language = update.message.text.strip()

    if not language:

        await update.message.reply_text(
            "Язык не может быть пустым. Попробуй еще раз:"
        )

        return WAITING_LANGUAGE

    # Получаем ID пользователя
    user_id = str(update.effective_user.id)

    # Получаем имя из временного хранилища
    name = context.user_data.get("name")

    if not name:

        await update.message.reply_text(
            "Не удалось найти имя. Начни сохранение заново.",
            reply_markup=main_menu_keyboard()
        )

        return ConversationHandler.END

    # Создаем или обновляем профиль
    users_data[user_id] = {
        "name": name,
        "language": language,
    }

    # Сохраняем ВСЕ профили в JSON
    save_users()

    # Открываем JSON в VS Code
    open_json_in_vscode()

    # Отправляем подтверждение
    await update.message.reply_text(
        "✅ Данные успешно сохранены!\n\n"
        f"👤 Имя: {name}\n"
        f"🎨 Язык изучения: {language}\n\n"
        "Твой профиль сохранен в users.json!",
        reply_markup=main_menu_keyboard()
    )

    # Очищаем временные данные
    context.user_data.pop("name", None)

    return ConversationHandler.END


# ==========================================
# ОТМЕНА
# ==========================================

async def cancel(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

    query = update.callback_query
    await query.answer()

    context.user_data.pop("name", None)

    await query.message.reply_text(
        "❌ Сохранение отменено.\n\n"
        "Ты можешь попробовать снова!",
        reply_markup=main_menu_keyboard()
    )

    return ConversationHandler.END


# ==========================================
# JOKE
# ==========================================

async def joke_command(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

    await update.message.reply_text(
        random.choice(JOKES)
    )


# ==========================================
# ЗАПУСК БОТА
# ==========================================

def main():

    global users_data

    # Загружаем профили при запуске
    users_data = load_users()

    print(f"Всего профилей: {len(users_data)}")
    print(f"JSON файл: {USERS_FILE}")

    # Создаем приложение
    application = Application.builder().token(TOKEN).build()

    # Обработчик диалога сохранения
    conv_handler = ConversationHandler(

        entry_points=[
            CallbackQueryHandler(
                remember_start,
                pattern="^remember$"
            )
        ],

        states={

            WAITING_NAME: [
                MessageHandler(
                    filters.TEXT & ~filters.COMMAND,
                    received_name
                ),
                CallbackQueryHandler(
                    cancel,
                    pattern="^cancel$"
                )
            ],

            WAITING_LANGUAGE: [
                MessageHandler(
                    filters.TEXT & ~filters.COMMAND,
                    received_language
                ),
                CallbackQueryHandler(
                    cancel,
                    pattern="^cancel$"
                )
            ]
        },

        fallbacks=[
            CallbackQueryHandler(
                cancel,
                pattern="^cancel$"
            ),
            CommandHandler(
                "start",
                start_command
            )
        ],

        allow_reentry=False
    )

    # ВАЖНО: сначала регистрируем ConversationHandler
    application.add_handler(conv_handler)

    # Остальные обработчики
    application.add_handler(
        CommandHandler("start", start_command)
    )

    application.add_handler(
        CommandHandler("help", help_command)
    )

    application.add_handler(
        CommandHandler("joke", joke_command)
    )

    application.add_handler(
        CallbackQueryHandler(
            button_handler,
            pattern="^(profile|help)$"
        )
    )

    # Обработка остальных сообщений
    application.add_handler(
        MessageHandler(
            filters.TEXT & ~filters.COMMAND,
            handle_any_message
        )
    )

    print("Бот успешно запущен!")

    application.run_polling()


# ==========================================
# MAIN
# ==========================================

if __name__ == "__main__":
    main()
