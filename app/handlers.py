import logging
from aiogram import Router, F
from aiogram.filters import Command, CommandStart
from aiogram.types import Message
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from sqlalchemy.ext.asyncio import AsyncSession

from app import crud
from app.email_sender import send_email, format_message_email

logger = logging.getLogger(__name__)

router = Router()


class SMTPConfigStates(StatesGroup):
    waiting_for_email = State()
    waiting_for_host = State()
    waiting_for_port = State()
    waiting_for_login = State()
    waiting_for_password = State()
    waiting_for_from_email = State()


# Start command
@router.message(CommandStart())
async def cmd_start(message: Message):
    """Start command handler"""
    await message.answer(
        "Привет! Я бот для мониторинга групповых чатов.\n\n"
        "Доступные команды:\n"
        "/help - список команд\n"
        "/settings - настроить чат\n"
        "/add_trigger [слово] - добавить триггер\n"
        "/remove_trigger [слово] - удалить триггер\n"
        "/list_triggers - список триггеров\n"
        "/stats - статистика чата\n"
        "/recent - последние отправки\n\n"
        "Чтобы начать работу:\n"
        "1. Добавьте меня в группу\n"
        "2. Настройте SMTP через /settings\n"
        "3. Добавьте триггеры через /add_trigger"
    )


@router.message(Command("help"))
async def cmd_help(message: Message):
    """Help command handler"""
    await message.answer(
        "Команды администратора (в личке с ботом):\n\n"
        "/settings - настроить SMTP для чата\n"
        "/add_trigger [chat_id] [слово] - добавить триггер-слово\n"
        "/remove_trigger [chat_id] [слово] - удалить триггер\n"
        "/list_triggers [chat_id] - список всех триггеров\n"
        "/stats [chat_id] - статистика чата\n"
        "/recent [chat_id] - последние 10 отправок\n\n"
        "Как работает:\n"
        "- Автоматически: если сообщение содержит триггер-слово\n"
        "- Вручную: ответьте на сообщение и упомяните бота (@botname)\n\n"
        "Чтобы управлять чатом, вы должны быть его администратором в боте."
    )


@router.message(Command("settings"))
async def cmd_settings(message: Message, state: FSMContext, session: AsyncSession):
    """Start SMTP configuration process"""
    if message.chat.type != "private":
        await message.answer("Эта команда доступна только в личных сообщениях.")
        return

    # Get user's chats where they are admin
    # For simplicity, we'll ask user to provide chat_id
    await message.answer(
        "Настройка SMTP для чата.\n\n"
        "Введите ID чата (группы), для которого настраиваете бота.\n"
        "Чтобы узнать ID чата, используйте бота @username_to_id_bot или добавьте меня в группу."
    )
    await state.set_state(SMTPConfigStates.waiting_for_email)


@router.message(SMTPConfigStates.waiting_for_email)
async def process_chat_id(message: Message, state: FSMContext, session: AsyncSession):
    """Process chat ID and ask for recipient email"""
    try:
        chat_id = int(message.text.strip())

        # Check if user is admin of this chat
        user_id = message.from_user.id
        is_admin = await crud.is_chat_admin(session, chat_id, user_id)

        if not is_admin:
            await message.answer(
                "Вы не являетесь администратором этого чата.\n"
                "Добавьте бота в группу, чтобы стать администратором."
            )
            await state.clear()
            return

        await state.update_data(chat_id=chat_id)
        await message.answer("Введите email получателя:")
        await state.set_state(SMTPConfigStates.waiting_for_host)

    except ValueError:
        await message.answer("Неверный формат. Введите числовой ID чата:")


@router.message(SMTPConfigStates.waiting_for_host)
async def process_email(message: Message, state: FSMContext):
    """Process recipient email and ask for SMTP host"""
    email = message.text.strip()
    await state.update_data(recipient_email=email)
    await message.answer("Введите SMTP host (например, smtp.gmail.com):")
    await state.set_state(SMTPConfigStates.waiting_for_port)


@router.message(SMTPConfigStates.waiting_for_port)
async def process_host(message: Message, state: FSMContext):
    """Process SMTP host and ask for port"""
    host = message.text.strip()
    await state.update_data(smtp_host=host)
    await message.answer("Введите SMTP port (обычно 587 или 465):")
    await state.set_state(SMTPConfigStates.waiting_for_login)


@router.message(SMTPConfigStates.waiting_for_login)
async def process_port(message: Message, state: FSMContext):
    """Process SMTP port and ask for login"""
    try:
        port = int(message.text.strip())
        await state.update_data(smtp_port=port)
        await message.answer("Введите SMTP login:")
        await state.set_state(SMTPConfigStates.waiting_for_password)
    except ValueError:
        await message.answer("Неверный формат. Введите числовое значение порта:")


@router.message(SMTPConfigStates.waiting_for_password)
async def process_login(message: Message, state: FSMContext):
    """Process SMTP login and ask for password"""
    login = message.text.strip()
    await state.update_data(smtp_login=login)
    await message.answer("Введите SMTP password:")
    await state.set_state(SMTPConfigStates.waiting_for_from_email)


@router.message(SMTPConfigStates.waiting_for_from_email)
async def process_password(message: Message, state: FSMContext):
    """Process SMTP password and ask for from_email"""
    password = message.text.strip()
    await state.update_data(smtp_password=password)
    await message.answer("Введите email отправителя (From):")
    await state.set_state(None)  # Will be handled in next handler


@router.message(F.chat.type == "private", lambda message: message.text and not message.text.startswith('/'))
async def process_from_email(message: Message, state: FSMContext, session: AsyncSession):
    """Process from_email and save settings"""
    current_state = await state.get_state()

    if current_state is None:
        # Check if we have data from previous states
        data = await state.get_data()
        if 'smtp_password' in data and 'from_email' not in data:
            from_email = message.text.strip()
            data['from_email'] = from_email

            # Save settings
            try:
                await crud.set_smtp_settings(
                    session,
                    chat_id=data['chat_id'],
                    recipient_email=data['recipient_email'],
                    smtp_host=data['smtp_host'],
                    smtp_port=data['smtp_port'],
                    smtp_login=data['smtp_login'],
                    smtp_password=data['smtp_password'],
                    from_email=data['from_email']
                )
                await message.answer("✅ SMTP настройки сохранены!")
                await state.clear()
            except Exception as e:
                logger.error(f"Error saving SMTP settings: {e}")
                await message.answer(f"❌ Ошибка сохранения настроек: {e}")
                await state.clear()


@router.message(Command("add_trigger"))
async def cmd_add_trigger(message: Message, session: AsyncSession):
    """Add trigger keyword"""
    if message.chat.type != "private":
        await message.answer("Эта команда доступна только в личных сообщениях.")
        return

    # Parse command
    parts = message.text.split(maxsplit=2)
    if len(parts) < 3:
        await message.answer(
            "Использование: /add_trigger [chat_id] [слово]\n"
            "Пример: /add_trigger -1001234567890 важно"
        )
        return

    try:
        chat_id = int(parts[1])
        keyword = parts[2].strip()

        # Check admin
        user_id = message.from_user.id
        is_admin = await crud.is_chat_admin(session, chat_id, user_id)

        if not is_admin:
            await message.answer("Вы не являетесь администратором этого чата.")
            return

        # Add trigger
        await crud.add_trigger(session, chat_id, keyword)
        await message.answer(f"✅ Триггер '{keyword}' добавлен для чата {chat_id}")

    except ValueError:
        await message.answer("Неверный формат chat_id. Должно быть число.")
    except Exception as e:
        logger.error(f"Error adding trigger: {e}")
        await message.answer(f"❌ Ошибка: {e}")


@router.message(Command("remove_trigger"))
async def cmd_remove_trigger(message: Message, session: AsyncSession):
    """Remove trigger keyword"""
    if message.chat.type != "private":
        await message.answer("Эта команда доступна только в личных сообщениях.")
        return

    parts = message.text.split(maxsplit=2)
    if len(parts) < 3:
        await message.answer(
            "Использование: /remove_trigger [chat_id] [слово]\n"
            "Пример: /remove_trigger -1001234567890 важно"
        )
        return

    try:
        chat_id = int(parts[1])
        keyword = parts[2].strip()

        user_id = message.from_user.id
        is_admin = await crud.is_chat_admin(session, chat_id, user_id)

        if not is_admin:
            await message.answer("Вы не являетесь администратором этого чата.")
            return

        removed = await crud.remove_trigger(session, chat_id, keyword)
        if removed:
            await message.answer(f"✅ Триггер '{keyword}' удален")
        else:
            await message.answer(f"❌ Триггер '{keyword}' не найден")

    except ValueError:
        await message.answer("Неверный формат chat_id.")
    except Exception as e:
        logger.error(f"Error removing trigger: {e}")
        await message.answer(f"❌ Ошибка: {e}")


@router.message(Command("list_triggers"))
async def cmd_list_triggers(message: Message, session: AsyncSession):
    """List all triggers for chat"""
    if message.chat.type != "private":
        await message.answer("Эта команда доступна только в личных сообщениях.")
        return

    parts = message.text.split(maxsplit=1)
    if len(parts) < 2:
        await message.answer(
            "Использование: /list_triggers [chat_id]\n"
            "Пример: /list_triggers -1001234567890"
        )
        return

    try:
        chat_id = int(parts[1])

        user_id = message.from_user.id
        is_admin = await crud.is_chat_admin(session, chat_id, user_id)

        if not is_admin:
            await message.answer("Вы не являетесь администратором этого чата.")
            return

        triggers = await crud.get_triggers(session, chat_id)

        if not triggers:
            await message.answer("Триггеры не настроены.")
            return

        keywords = [t.keyword for t in triggers]
        await message.answer(
            f"Триггеры для чата {chat_id}:\n" +
            "\n".join(f"- {kw}" for kw in keywords)
        )

    except ValueError:
        await message.answer("Неверный формат chat_id.")
    except Exception as e:
        logger.error(f"Error listing triggers: {e}")
        await message.answer(f"❌ Ошибка: {e}")


@router.message(Command("stats"))
async def cmd_stats(message: Message, session: AsyncSession):
    """Show chat statistics"""
    if message.chat.type != "private":
        await message.answer("Эта команда доступна только в личных сообщениях.")
        return

    parts = message.text.split(maxsplit=1)
    if len(parts) < 2:
        await message.answer(
            "Использование: /stats [chat_id]\n"
            "Пример: /stats -1001234567890"
        )
        return

    try:
        chat_id = int(parts[1])

        user_id = message.from_user.id
        is_admin = await crud.is_chat_admin(session, chat_id, user_id)

        if not is_admin:
            await message.answer("Вы не являетесь администратором этого чата.")
            return

        chat_info = await crud.get_chat_info(session, chat_id)

        if not chat_info:
            await message.answer("Чат не найден.")
            return

        stats = chat_info.stats
        if not stats:
            await message.answer("Статистика недоступна.")
            return

        await message.answer(
            f"📊 Статистика чата {chat_info.chat_title or chat_id}:\n\n"
            f"Всего сообщений: {stats.total_messages}\n"
            f"Отправлено email: {stats.total_emails_sent}\n"
            f"Последнее сообщение: {stats.last_message_at.strftime('%Y-%m-%d %H:%M:%S') if stats.last_message_at else 'N/A'}"
        )

    except ValueError:
        await message.answer("Неверный формат chat_id.")
    except Exception as e:
        logger.error(f"Error getting stats: {e}")
        await message.answer(f"❌ Ошибка: {e}")


@router.message(Command("recent"))
async def cmd_recent(message: Message, session: AsyncSession):
    """Show recent email sends"""
    if message.chat.type != "private":
        await message.answer("Эта команда доступна только в личных сообщениях.")
        return

    parts = message.text.split(maxsplit=1)
    if len(parts) < 2:
        await message.answer(
            "Использование: /recent [chat_id]\n"
            "Пример: /recent -1001234567890"
        )
        return

    try:
        chat_id = int(parts[1])

        user_id = message.from_user.id
        is_admin = await crud.is_chat_admin(session, chat_id, user_id)

        if not is_admin:
            await message.answer("Вы не являетесь администратором этого чата.")
            return

        logs = await crud.get_recent_email_logs(session, chat_id, limit=10)

        if not logs:
            await message.answer("Нет отправленных сообщений.")
            return

        text = "📧 Последние отправки:\n\n"
        for log in logs:
            trigger_info = "Ручной триггер" if log.is_manual else f"Триггер: {log.trigger_keyword}"
            text += f"• {log.sent_at.strftime('%Y-%m-%d %H:%M')}\n"
            text += f"  От: @{log.sender_username or 'Unknown'}\n"
            text += f"  {trigger_info}\n\n"

        await message.answer(text)

    except ValueError:
        await message.answer("Неверный формат chat_id.")
    except Exception as e:
        logger.error(f"Error getting recent logs: {e}")
        await message.answer(f"❌ Ошибка: {e}")


# Handler for group messages
@router.message(F.chat.type.in_(["group", "supergroup"]))
async def handle_group_message(message: Message, session: AsyncSession):
    """Handle messages in groups"""
    chat_id = message.chat.id
    logger.info(f"=== NEW MESSAGE ===")
    logger.info(f"Chat ID: {chat_id}")
    logger.info(f"Message ID: {message.message_id}")
    logger.info(f"From user: {message.from_user.username if message.from_user else 'Unknown'} (ID: {message.from_user.id if message.from_user else 'N/A'})")
    logger.info(f"Text: {message.text}")
    logger.info(f"Caption: {message.caption}")
    logger.info(f"Content type: {message.content_type}")
    logger.info(f"Full message model_dump: {message.model_dump(exclude_none=True, exclude_unset=True)}")

    # Create chat if not exists and add admin if this is the first message
    chat = await crud.get_or_create_chat(session, chat_id, message.chat.title)

    # If bot was just added, make the user who added it an admin
    if message.new_chat_members:
        for member in message.new_chat_members:
            if member.is_bot and member.id == message.bot.id:
                await crud.add_chat_admin(
                    session,
                    chat_id,
                    message.from_user.id,
                    message.from_user.username
                )
                await message.answer(
                    f"Спасибо, что добавили меня в группу!\n"
                    f"@{message.from_user.username} теперь администратор этого чата в боте.\n\n"
                    f"Напишите мне в личку /help для настройки."
                )
                return

    # Increment message count
    await crud.increment_message_count(session, chat_id)

    # Check for manual trigger (reply with bot mention)
    if message.reply_to_message and message.text:
        bot_username = (await message.bot.me()).username
        if f"@{bot_username}" in message.text:
            # Manual trigger
            await process_trigger(
                session,
                chat_id,
                message.reply_to_message,
                is_manual=True
            )
            await message.answer("✅ Сообщение отправлено на email")
            return

    # Check for auto triggers
    if message.text:
        triggers = await crud.get_triggers(session, chat_id)
        logger.info(f"Found {len(triggers)} triggers for chat {chat_id}: {[t.keyword for t in triggers]}")
        message_lower = message.text.lower()

        for trigger in triggers:
            if trigger.keyword in message_lower:
                logger.info(f"Trigger '{trigger.keyword}' matched in message: {message.text}")
                await process_trigger(
                    session,
                    chat_id,
                    message,
                    trigger_keyword=trigger.keyword
                )
                break
        else:
            logger.info(f"No triggers matched in message: {message.text}")


async def process_trigger(
    session: AsyncSession,
    chat_id: int,
    message: Message,
    trigger_keyword: str = None,
    is_manual: bool = False
):
    """Process triggered message and send email"""
    logger.info(f"Processing trigger for chat {chat_id}, keyword: {trigger_keyword}, manual: {is_manual}")

    # Get SMTP settings
    smtp = await crud.get_smtp_settings(session, chat_id)

    if not smtp:
        logger.warning(f"No SMTP settings for chat {chat_id}")
        return

    logger.info(f"SMTP settings found for chat {chat_id}, sending to {smtp.recipient_email}")

    # Format email
    subject, body = format_message_email(
        chat_title=message.chat.title or str(chat_id),
        sender_username=message.from_user.username or "Unknown",
        message_text=message.text or "[No text]",
        trigger_keyword=trigger_keyword,
        is_manual=is_manual
    )

    logger.info(f"Sending email with subject: {subject}")

    # Send email
    success = await send_email(
        smtp_host=smtp.smtp_host,
        smtp_port=smtp.smtp_port,
        smtp_login=smtp.smtp_login,
        smtp_password=smtp.smtp_password,
        from_email=smtp.from_email,
        to_email=smtp.recipient_email,
        subject=subject,
        body=body
    )

    logger.info(f"Email send result: {success}")

    if success:
        # Log email
        await crud.log_email(
            session,
            chat_id=chat_id,
            message_id=message.message_id,
            message_text=message.text or "[No text]",
            sender_id=message.from_user.id,
            sender_username=message.from_user.username,
            trigger_keyword=trigger_keyword,
            is_manual=is_manual
        )

        # Increment email count
        await crud.increment_email_count(session, chat_id)


# Debug handler to catch ALL messages
@router.message()
async def debug_all_messages(message: Message):
    """Debug handler to log all messages"""
    logger.info(f"[DEBUG] Caught message from chat {message.chat.id}, type: {message.chat.type}, text: {message.text}, content_type: {message.content_type}")
