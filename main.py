"""
World War Economy Simulator - Telegram Bot
Main entry point. Initializes bot, database, and game tick scheduler.
"""

import logging
import os
from datetime import datetime

from telegram.ext import ApplicationBuilder, CommandHandler, CallbackQueryHandler, MessageHandler, filters
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from loguru import logger

from config import config, game_config
from database import init_db, sync_technologies, get_game_state, create_game_state
from game_engine import process_tick
from handlers import register_handlers
from admin import register_admin_handlers
from news import set_bot, send_news


# ───────────────────────── LOGGING ─────────────────────────

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)
logger.info("Starting World War Economy Simulator Bot...")


# ───────────────────────── GAME TICK ─────────────────────────

async def game_tick(context):
    """Run a game tick - called by scheduler."""
    logger.info("Running game tick...")
    try:
        result = process_tick()
        logger.info(f"Tick completed: {result}")
    except Exception as e:
        logger.error(f"Game tick error: {e}")
        import traceback
        traceback.print_exc()


# ───────────────────────── BOT SETUP ─────────────────────────

async def post_init(application):
    """Post-initialization: init DB and start scheduler."""
    # Set bot reference for news system
    set_bot(application.bot)

    logger.info("Initializing database...")
    init_db()
    sync_technologies()
    logger.info("Database initialized and technologies synced.")

    # Create game state if not exists
    state = get_game_state()
    if not state:
        create_game_state()
        logger.info("Game state created.")

    # Setup scheduler for game ticks
    scheduler = AsyncIOScheduler()
    scheduler.add_job(
        game_tick,
        "interval",
        minutes=game_config.TICK_INTERVAL_MINUTES,
        args=[None],
        id="game_tick",
        replace_existing=True
    )
    scheduler.start()
    logger.info(f"Scheduler started. Tick interval: {game_config.TICK_INTERVAL_MINUTES} minutes")


async def post_shutdown(application):
    """Cleanup on shutdown."""
    logger.info("Bot shutting down...")


# ───────────────────────── MAIN ─────────────────────────

def main():
    """Main function to run the bot."""
    if not config.TOKEN:
        logger.error("BOT_TOKEN not set! Please set it in .env file.")
        return

    # Build application
    # Proxy support - set PROXY_URL in .env if Telegram is blocked
    proxy_url = os.getenv("PROXY_URL", "")

    builder = ApplicationBuilder().token(config.TOKEN)
    if proxy_url:
        logger.info(f"Using proxy: {proxy_url}")
        builder.proxy(proxy_url)
        builder.get_updates_proxy(proxy_url)
    app = (
        builder
        .post_init(post_init)
        .post_shutdown(post_shutdown)
        .build()
    )

    # Register all handlers
    register_handlers(app)
    register_admin_handlers(app)

    logger.info("Bot is running!")
    logger.info("Created by Hourmazd")
    print("\n" + "=" * 50)
    print("  World War Economy Simulator Bot")
    print("  Created by Hourmazd")
    print("=" * 50 + "\n")
    app.run_polling(drop_pending_updates=True)


if __name__ == "__main__":
    main()
