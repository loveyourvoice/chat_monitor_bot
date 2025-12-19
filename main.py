import asyncio
import logging
import os
from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
from dotenv import load_dotenv

from app.database import init_db, async_session_maker
from app.handlers import router

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


async def main():
    """Main function to start the bot"""
    # Get bot token from environment
    bot_token = os.getenv("BOT_TOKEN")
    if not bot_token:
        raise ValueError("BOT_TOKEN not found in environment variables")

    # Initialize database
    logger.info("Initializing database...")
    await init_db()
    logger.info("Database initialized")

    # Create bot and dispatcher
    bot = Bot(token=bot_token)
    dp = Dispatcher(storage=MemoryStorage())

    # Middleware to inject database session
    @dp.message.middleware()
    async def db_session_middleware(handler, event, data):
        logger.info(f"[MIDDLEWARE] Processing message from chat {event.chat.id}, type: {event.chat.type}, text: {event.text[:50] if event.text else 'No text'}")
        try:
            async with async_session_maker() as session:
                data["session"] = session
                result = await handler(event, data)
                logger.info(f"[MIDDLEWARE] Handler completed successfully")
                return result
        except Exception as e:
            logger.error(f"[MIDDLEWARE] Error: {e}", exc_info=True)
            raise

    # Register router
    dp.include_router(router)

    # Start polling
    logger.info("Starting bot...")
    try:
        await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
    finally:
        await bot.session.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Bot stopped by user")
    except Exception as e:
        logger.error(f"Bot stopped with error: {e}")
