from datetime import datetime
from typing import List, Optional
from sqlalchemy import String, BigInteger, DateTime, Text, Integer, func, ForeignKey
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class Chat(Base):
    __tablename__ = "chats"

    id: Mapped[int] = mapped_column(primary_key=True)
    chat_id: Mapped[int] = mapped_column(BigInteger, unique=True, nullable=False)
    chat_title: Mapped[Optional[str]] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    # Relationships
    admins: Mapped[List["ChatAdmin"]] = relationship(
        back_populates="chat",
        cascade="all, delete-orphan",
        foreign_keys="ChatAdmin.chat_id"
    )
    triggers: Mapped[List["Trigger"]] = relationship(
        back_populates="chat",
        cascade="all, delete-orphan",
        foreign_keys="Trigger.chat_id"
    )
    smtp_settings: Mapped[Optional["SMTPSettings"]] = relationship(
        back_populates="chat",
        cascade="all, delete-orphan",
        foreign_keys="SMTPSettings.chat_id"
    )
    email_logs: Mapped[List["EmailLog"]] = relationship(
        back_populates="chat",
        cascade="all, delete-orphan",
        foreign_keys="EmailLog.chat_id"
    )
    stats: Mapped[Optional["ChatStats"]] = relationship(
        back_populates="chat",
        cascade="all, delete-orphan",
        foreign_keys="ChatStats.chat_id"
    )


class ChatAdmin(Base):
    __tablename__ = "chat_admins"

    id: Mapped[int] = mapped_column(primary_key=True)
    chat_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("chats.chat_id"), nullable=False)
    user_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    username: Mapped[Optional[str]] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    # Relationship
    chat: Mapped["Chat"] = relationship(back_populates="admins")


class Trigger(Base):
    __tablename__ = "triggers"

    id: Mapped[int] = mapped_column(primary_key=True)
    chat_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("chats.chat_id"), nullable=False)
    keyword: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    # Relationship
    chat: Mapped["Chat"] = relationship(back_populates="triggers")


class SMTPSettings(Base):
    __tablename__ = "smtp_settings"

    id: Mapped[int] = mapped_column(primary_key=True)
    chat_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("chats.chat_id"), unique=True, nullable=False)
    recipient_email: Mapped[str] = mapped_column(String(255), nullable=False)
    smtp_host: Mapped[str] = mapped_column(String(255), nullable=False)
    smtp_port: Mapped[int] = mapped_column(Integer, nullable=False)
    smtp_login: Mapped[str] = mapped_column(String(255), nullable=False)
    smtp_password: Mapped[str] = mapped_column(String(255), nullable=False)
    from_email: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())

    # Relationship
    chat: Mapped["Chat"] = relationship(back_populates="smtp_settings")


class EmailLog(Base):
    __tablename__ = "email_logs"

    id: Mapped[int] = mapped_column(primary_key=True)
    chat_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("chats.chat_id"), nullable=False)
    message_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    message_text: Mapped[str] = mapped_column(Text, nullable=False)
    sender_username: Mapped[Optional[str]] = mapped_column(String(255))
    sender_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    trigger_keyword: Mapped[Optional[str]] = mapped_column(String(255))
    is_manual: Mapped[bool] = mapped_column(default=False)
    sent_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    # Relationship
    chat: Mapped["Chat"] = relationship(back_populates="email_logs")


class ChatStats(Base):
    __tablename__ = "chat_stats"

    id: Mapped[int] = mapped_column(primary_key=True)
    chat_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("chats.chat_id"), unique=True, nullable=False)
    total_messages: Mapped[int] = mapped_column(Integer, default=0)
    total_emails_sent: Mapped[int] = mapped_column(Integer, default=0)
    last_message_at: Mapped[Optional[datetime]] = mapped_column(DateTime)

    # Relationship
    chat: Mapped["Chat"] = relationship(back_populates="stats")
