from datetime import datetime
from typing import List, Optional
from sqlalchemy import select, func, delete
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models import Chat, ChatAdmin, Trigger, SMTPSettings, EmailLog, ChatStats


async def get_or_create_chat(session: AsyncSession, chat_id: int, chat_title: str = None) -> Chat:
    """Get or create chat"""
    result = await session.execute(
        select(Chat).where(Chat.chat_id == chat_id)
    )
    chat = result.scalar_one_or_none()

    if not chat:
        chat = Chat(chat_id=chat_id, chat_title=chat_title)
        session.add(chat)
        await session.commit()
        await session.refresh(chat)

    return chat


async def add_chat_admin(session: AsyncSession, chat_id: int, user_id: int, username: str = None) -> ChatAdmin:
    """Add admin to chat"""
    # Check if already exists
    result = await session.execute(
        select(ChatAdmin).where(
            ChatAdmin.chat_id == chat_id,
            ChatAdmin.user_id == user_id
        )
    )
    existing = result.scalar_one_or_none()

    if existing:
        return existing

    admin = ChatAdmin(chat_id=chat_id, user_id=user_id, username=username)
    session.add(admin)
    await session.commit()
    await session.refresh(admin)
    return admin


async def is_chat_admin(session: AsyncSession, chat_id: int, user_id: int) -> bool:
    """Check if user is admin of chat"""
    result = await session.execute(
        select(ChatAdmin).where(
            ChatAdmin.chat_id == chat_id,
            ChatAdmin.user_id == user_id
        )
    )
    return result.scalar_one_or_none() is not None


async def add_trigger(session: AsyncSession, chat_id: int, keyword: str) -> Trigger:
    """Add trigger keyword to chat"""
    trigger = Trigger(chat_id=chat_id, keyword=keyword.lower())
    session.add(trigger)
    await session.commit()
    await session.refresh(trigger)
    return trigger


async def remove_trigger(session: AsyncSession, chat_id: int, keyword: str) -> bool:
    """Remove trigger keyword from chat"""
    result = await session.execute(
        delete(Trigger).where(
            Trigger.chat_id == chat_id,
            Trigger.keyword == keyword.lower()
        )
    )
    await session.commit()
    return result.rowcount > 0


async def get_triggers(session: AsyncSession, chat_id: int) -> List[Trigger]:
    """Get all triggers for chat"""
    result = await session.execute(
        select(Trigger).where(Trigger.chat_id == chat_id)
    )
    return list(result.scalars().all())


async def set_smtp_settings(
    session: AsyncSession,
    chat_id: int,
    recipient_email: str,
    smtp_host: str,
    smtp_port: int,
    smtp_login: str,
    smtp_password: str,
    from_email: str
) -> SMTPSettings:
    """Set SMTP settings for chat"""
    result = await session.execute(
        select(SMTPSettings).where(SMTPSettings.chat_id == chat_id)
    )
    settings = result.scalar_one_or_none()

    if settings:
        settings.recipient_email = recipient_email
        settings.smtp_host = smtp_host
        settings.smtp_port = smtp_port
        settings.smtp_login = smtp_login
        settings.smtp_password = smtp_password
        settings.from_email = from_email
        settings.updated_at = datetime.now()
    else:
        settings = SMTPSettings(
            chat_id=chat_id,
            recipient_email=recipient_email,
            smtp_host=smtp_host,
            smtp_port=smtp_port,
            smtp_login=smtp_login,
            smtp_password=smtp_password,
            from_email=from_email
        )
        session.add(settings)

    await session.commit()
    await session.refresh(settings)
    return settings


async def get_smtp_settings(session: AsyncSession, chat_id: int) -> Optional[SMTPSettings]:
    """Get SMTP settings for chat"""
    result = await session.execute(
        select(SMTPSettings).where(SMTPSettings.chat_id == chat_id)
    )
    return result.scalar_one_or_none()


async def log_email(
    session: AsyncSession,
    chat_id: int,
    message_id: int,
    message_text: str,
    sender_id: int,
    sender_username: str = None,
    trigger_keyword: str = None,
    is_manual: bool = False
) -> EmailLog:
    """Log sent email"""
    log = EmailLog(
        chat_id=chat_id,
        message_id=message_id,
        message_text=message_text,
        sender_id=sender_id,
        sender_username=sender_username,
        trigger_keyword=trigger_keyword,
        is_manual=is_manual
    )
    session.add(log)
    await session.commit()
    await session.refresh(log)
    return log


async def get_or_create_stats(session: AsyncSession, chat_id: int) -> ChatStats:
    """Get or create chat stats"""
    result = await session.execute(
        select(ChatStats).where(ChatStats.chat_id == chat_id)
    )
    stats = result.scalar_one_or_none()

    if not stats:
        stats = ChatStats(chat_id=chat_id)
        session.add(stats)
        await session.commit()
        await session.refresh(stats)

    return stats


async def increment_message_count(session: AsyncSession, chat_id: int):
    """Increment message count for chat"""
    stats = await get_or_create_stats(session, chat_id)
    stats.total_messages += 1
    stats.last_message_at = datetime.now()
    await session.commit()


async def increment_email_count(session: AsyncSession, chat_id: int):
    """Increment email count for chat"""
    stats = await get_or_create_stats(session, chat_id)
    stats.total_emails_sent += 1
    await session.commit()


async def get_recent_email_logs(session: AsyncSession, chat_id: int, limit: int = 10) -> List[EmailLog]:
    """Get recent email logs for chat"""
    result = await session.execute(
        select(EmailLog)
        .where(EmailLog.chat_id == chat_id)
        .order_by(EmailLog.sent_at.desc())
        .limit(limit)
    )
    return list(result.scalars().all())


async def get_chat_info(session: AsyncSession, chat_id: int) -> Optional[Chat]:
    """Get full chat info with all relationships"""
    result = await session.execute(
        select(Chat)
        .where(Chat.chat_id == chat_id)
        .options(
            selectinload(Chat.triggers),
            selectinload(Chat.smtp_settings),
            selectinload(Chat.stats)
        )
    )
    return result.scalar_one_or_none()
