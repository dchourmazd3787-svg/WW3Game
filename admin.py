"""
Admin handlers for World War Economy Simulator.
Uses SQLite3 database.
"""

from telegram import Update
from telegram.ext import ContextTypes, CommandHandler

from database import (
    get_or_create_player, get_country_by_player, get_country_by_id,
    get_all_countries, get_game_state, execute, query_one, query_all,
    create_game_event
)
from config import config
from game_engine import process_tick


def is_admin(telegram_id: int) -> bool:
    return telegram_id in config.ADMIN_IDS


async def cmd_admin_help(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        await update.message.reply_text("❌ Admin only.")
        return
    await update.message.reply_text(
        "🔧 Admin Commands\n\n"
        "/admin_help - Show this\n"
        "/pause_game - Pause\n"
        "/resume_game - Resume\n"
        "/force_tick - Force tick\n"
        "/game_status - Game state\n"
        "/list_players - List players\n"
        "/give_money <name> <amount> - Give money\n"
        "/trigger_event <name> <msg> - Send event\n"
    )


async def cmd_pause_game(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        return
    execute("UPDATE game_state SET is_paused = 1 WHERE id = 1")
    await update.message.reply_text("⏸️ Game paused.")


async def cmd_resume_game(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        return
    execute("UPDATE game_state SET is_paused = 0 WHERE id = 1")
    await update.message.reply_text("▶️ Game resumed.")


async def cmd_force_tick(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        return
    await update.message.reply_text("⏳ Running tick...")
    try:
        result = process_tick()
        await update.message.reply_text(f"✅ Done: {result}")
    except Exception as e:
        await update.message.reply_text(f"❌ Error: {e}")


async def cmd_game_status(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        return
    state = get_game_state()
    countries = get_all_countries()
    if state:
        text = (
            f"📊 Game Status\n{'='*30}\n\n"
            f"Turn: {state['current_turn']}\n"
            f"Paused: {'Yes' if state['is_paused'] else 'No'}\n"
            f"Countries: {len(countries)}\n"
            f"Global Inflation: {state['global_inflation']*100:.1f}%\n"
            f"Oil Price: ${state['global_oil_price']:,.0f}\n"
        )
        await update.message.reply_text(text)
    else:
        await update.message.reply_text("No game state found.")


async def cmd_list_players(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        return
    countries = query_all("SELECT * FROM countries WHERE is_alive = 1 ORDER BY gdp DESC LIMIT 20")
    text = f"👥 Players ({len(countries)})\n{'='*30}\n\n"
    for i, c in enumerate(countries[:20], 1):
        text += f"{i}. {c['name']} | GDP: ${c['gdp']:,.0f} | Mil: {c['military_power']:,.0f}\n"
    await update.message.reply_text(text)


async def cmd_give_money(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        return
    args = context.args
    if len(args) < 2:
        await update.message.reply_text("Usage: /give_money <country_name> <amount>")
        return
    name = args[0]
    try:
        amount = float(args[1])
    except ValueError:
        await update.message.reply_text("Invalid amount.")
        return
    country = query_one("SELECT * FROM countries WHERE name = ?", (name,))
    if country:
        execute("UPDATE countries SET money = money + ? WHERE id = ?", (amount, country["id"]))
        await update.message.reply_text(f"✅ Gave ${amount:,.0f} to {name}")
    else:
        await update.message.reply_text(f"Country '{name}' not found.")


async def cmd_trigger_event(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        return
    args = context.args
    if len(args) < 2:
        await update.message.reply_text("Usage: /trigger_event <country_name> <message>")
        return
    name = args[0]
    message = " ".join(args[1:])
    country = query_one("SELECT * FROM countries WHERE name = ?", (name,))
    if country:
        turn = query_one("SELECT current_turn FROM game_state WHERE id = 1")["current_turn"]
        create_game_event(country["id"], "admin_event", "📢 Admin Announcement", message, turn)
        await update.message.reply_text(f"✅ Event sent to {name}")
    else:
        await update.message.reply_text(f"Country '{name}' not found.")


def register_admin_handlers(app):
    app.add_handler(CommandHandler("admin_help", cmd_admin_help))
    app.add_handler(CommandHandler("pause_game", cmd_pause_game))
    app.add_handler(CommandHandler("resume_game", cmd_resume_game))
    app.add_handler(CommandHandler("force_tick", cmd_force_tick))
    app.add_handler(CommandHandler("game_status", cmd_game_status))
    app.add_handler(CommandHandler("list_players", cmd_list_players))
    app.add_handler(CommandHandler("give_money", cmd_give_money))
    app.add_handler(CommandHandler("trigger_event", cmd_trigger_event))
