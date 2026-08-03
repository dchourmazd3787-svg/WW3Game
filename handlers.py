"""
Telegram bot handlers for World War Economy Simulator.
All handlers use SQLite3 database module.
"""

import json
import random
import asyncio
from telegram import (
    Update, InlineKeyboardButton, InlineKeyboardMarkup,
    ReplyKeyboardMarkup, KeyboardButton
)
from telegram.ext import (
    ContextTypes, CommandHandler, CallbackQueryHandler,
    MessageHandler, filters
)

from database import (
    get_or_create_player, get_player_language, set_player_language,
    get_country_by_player, get_country_by_id, get_all_countries,
    create_country, get_country_resources, get_resource,
    check_resources, deduct_resources,
    get_country_companies, get_country_military, get_country_transport,
    get_country_technologies, get_active_wars, get_game_state, get_country_events,
    get_top_countries_by_gdp, get_top_countries_by_military,
    create_game_event, execute, query_one, query_all,
    create_company, update_military_unit, update_transport_unit,
    update_resource, create_war, get_active_espionage,
    create_espionage_mission, get_country_achievements,
    get_black_market_count, add_black_market_transaction,
    get_diplomatic_relation, update_diplomatic_relation,
    get_country_sanctions, get_country_trades,
    get_active_projects, create_construction_project, complete_project
)
from config import (
    game_config, MILITARY_UNITS, TECHNOLOGIES, COMPANY_TYPES,
    GOVERNMENT_TYPES, TRANSPORT_UNITS, INFRASTRUCTURE_COSTS,
    COUNTRY_NAMES, ESPIONAGE_MISSIONS, BLACK_MARKET_ITEMS,
    ACHIEVEMENTS, SEASONS, NATURAL_DISASTERS, config,
    BUILD_RESOURCE_COSTS
)
from translations import t, LANGUAGES, TRANSLATIONS
from news import (send_news, news_war_declared, news_war_ended, news_sanction,
                  news_trade_agreement, news_nationalization, news_disaster,
                  news_economic_crisis, news_world_event, news_intelligence_caught,
                  news_milestone, news_peace_treaty)


# ───────────────────────── HELPERS ─────────────────────────

def get_lang(telegram_id: int) -> str:
    """Get player's language."""
    return get_player_language(telegram_id)


def tr(key: str, telegram_id: int, **kwargs) -> str:
    """Translate using player's language."""
    return t(key, lang=get_lang(telegram_id), **kwargs)


def main_menu_keyboard(lang: str = "en"):
    """Main menu keyboard."""
    keyboard = [
        [KeyboardButton(t("menu_government", lang)), KeyboardButton(t("menu_economy", lang))],
        [KeyboardButton(t("menu_companies", lang)), KeyboardButton(t("menu_resources", lang))],
        [KeyboardButton(t("menu_military", lang)), KeyboardButton(t("menu_transport", lang))],
        [KeyboardButton(t("menu_technology", lang)), KeyboardButton(t("menu_diplomacy", lang))],
        [KeyboardButton(t("menu_war", lang)), KeyboardButton(t("menu_statistics", lang))],
        [KeyboardButton(t("menu_stock", lang)), KeyboardButton(t("menu_construction", lang))],
        [KeyboardButton(t("menu_country_status", lang)), KeyboardButton(t("menu_events", lang))],
        [KeyboardButton("📋 Tasks / وظایف"), KeyboardButton("🌐 Language / زبان")],
    ]
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True)


def ensure_player(update):
    """Ensure player exists and return them."""
    user = update.effective_user
    return get_or_create_player(user.id, user.username, user.first_name)


# ───────────────────────── START ─────────────────────────

async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    player = ensure_player(update)
    lang = player["language"]
    country = get_country_by_player(player["telegram_id"])

    if country:
        await update.message.reply_text(
            tr("welcome_back", player["telegram_id"], name=country["name"]),
            reply_markup=main_menu_keyboard(lang)
        )
    else:
        await update.message.reply_text(
            tr("welcome", player["telegram_id"]),
            reply_markup=main_menu_keyboard(lang)
        )


# ───────────────────────── LANGUAGE ─────────────────────────

async def cmd_language(update: Update, context: ContextTypes.DEFAULT_TYPE):
    player = ensure_player(update)
    keyboard = [
        [InlineKeyboardButton("English", callback_data="set_lang_en")],
        [InlineKeyboardButton("فارسی", callback_data="set_lang_fa")],
    ]
    await update.message.reply_text(
        tr("language_select", player["telegram_id"]),
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


async def callback_set_language(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    lang = query.data.replace("set_lang_", "")
    set_player_language(query.from_user.id, lang)
    key = f"language_set_{lang}"
    await query.edit_message_text(t(key, lang))
    await query.message.reply_text(
        t("main_menu", lang),
        reply_markup=main_menu_keyboard(lang)
    )


# ───────────────────────── CREATE COUNTRY ─────────────────────────

async def cmd_create_country(update: Update, context: ContextTypes.DEFAULT_TYPE):
    player = ensure_player(update)
    lang = player["language"]
    existing = get_country_by_player(player["telegram_id"])
    if existing:
        await update.message.reply_text(tr("already_have_country", player["telegram_id"], name=existing["name"]))
        return

    keyboard = []
    for gov_type in GOVERNMENT_TYPES.keys():
        keyboard.append([InlineKeyboardButton(
            gov_type.replace("_", " ").title(),
            callback_data=f"gov_{gov_type}"
        )])
    await update.message.reply_text(
        tr("choose_gov", player["telegram_id"]),
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


async def callback_gov_type(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    context.user_data["selected_gov"] = query.data.replace("gov_", "")
    context.user_data["country_page"] = 0
    await _show_country_page(query, context, 0)


async def _show_country_page(query, context, page: int):
    ITEMS_PER_PAGE = 10
    used_names = [r["name"] for r in query_all("SELECT name FROM countries")]
    available = [n for n in COUNTRY_NAMES if n not in used_names]
    total_pages = max(1, (len(available) + ITEMS_PER_PAGE - 1) // ITEMS_PER_PAGE)
    page = max(0, min(page, total_pages - 1))
    context.user_data["country_page"] = page
    start_idx = page * ITEMS_PER_PAGE
    page_items = available[start_idx:start_idx + ITEMS_PER_PAGE]

    keyboard = []
    for name in page_items:
        keyboard.append([InlineKeyboardButton(name.replace("_", " "), callback_data=f"country_{name}")])

    nav_row = []
    if page > 0:
        nav_row.append(InlineKeyboardButton("◀️", callback_data="country_page_prev"))
    nav_row.append(InlineKeyboardButton(f"{page+1}/{total_pages}", callback_data="noop"))
    if page < total_pages - 1:
        nav_row.append(InlineKeyboardButton("▶️", callback_data="country_page_next"))
    keyboard.append(nav_row)

    gov = context.user_data.get("selected_gov", "democracy")
    await query.edit_message_text(
        f"Government: {gov.replace('_', ' ').title()}\n\n"
        f"{t('choose_country_name', 'en', page=page+1, total=total_pages)}",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


async def callback_country_page(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    current = context.user_data.get("country_page", 0)
    new_page = current + 1 if query.data == "country_page_next" else current - 1
    await _show_country_page(query, context, new_page)


async def callback_country_name(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    name = query.data.replace("country_", "")
    gov_type = context.user_data.get("selected_gov", "democracy")

    player = get_or_create_player(query.from_user.id)
    country = create_country(player["id"], name, gov_type)
    lang = player["language"]

    await query.edit_message_text(
        t("country_founded", lang, name=name, gov=gov_type.replace('_', ' ').title(),
          money=game_config.STARTING_MONEY, pop=game_config.STARTING_POPULATION)
    )
    await query.message.reply_text(t("main_menu", lang), reply_markup=main_menu_keyboard(lang))


# ───────────────────────── COUNTRY STATUS ─────────────────────────

async def cmd_country_status(update: Update, context: ContextTypes.DEFAULT_TYPE):
    player = ensure_player(update)
    tid = player["telegram_id"]
    lang = player["language"]
    country = get_country_by_player(tid)
    if not country:
        await update.message.reply_text(tr("no_country_yet", tid))
        return

    companies_count = len([c for c in get_country_companies(country["id"]) if not c["is_bankrupt"]])
    text = t("country_status", lang,
             name=country["name"], gov=country["government_type"].replace('_', ' ').title(),
             turn=country["turn_number"], money=country["money"], gdp=country["gdp"],
             growth=country["gdp_growth"]*100, inflation=country["inflation"]*100,
             currency=country["currency_value"], pop=country["population"],
             happiness=country["happiness"], employment=country["employment_rate"]*100,
             companies=companies_count, military=country["military_power"],
             tech=country["technology_level"])

    if country["at_war_with"]:
        text += t("at_war_with", lang, name=country["at_war_with"])
    if country["debt"] > 0:
        text += t("has_debt", lang, debt=country["debt"])

    # Extra info
    season = SEASONS.get(country["season"], {}).get("name", "Spring")
    text += f"\n🌍 Season: {season}"
    text += f"\n🔒 Stability: {country['stability']*100:.0f}%"
    text += f"\n🎭 Corruption: {country['corruption']*100:.1f}%"

    await update.message.reply_text(text, reply_markup=main_menu_keyboard(lang))


# ───────────────────────── ECONOMY ─────────────────────────

async def cmd_economy(update: Update, context: ContextTypes.DEFAULT_TYPE):
    player = ensure_player(update)
    tid = player["telegram_id"]
    country = get_country_by_player(tid)
    if not country:
        await update.message.reply_text(tr("no_country_yet", tid))
        return

    text = (
        f"💰 Economy of {country['name']}\n{'='*40}\n\n"
        f"💵 Money: ${country['money']:,.0f}\n"
        f"📊 GDP: ${country['gdp']:,.0f}\n"
        f"📈 Growth: {country['gdp_growth']*100:.1f}%\n\n"
        f"💸 Tax Rate: {country['tax_rate']*100:.0f}%\n"
        f"💵 Tax Income: ${country['tax_income']:,.0f}\n"
        f"🏦 Interest Rate: {country['central_bank_rate']*100:.1f}%\n\n"
        f"📉 Inflation: {country['inflation']*100:.1f}%\n"
        f"💱 Currency: {country['currency_value']:.4f}\n"
        f"💳 Debt: ${country['debt']:,.0f}\n"
        f"🖨️ Printed: ${country['printed_money_total']:,.0f}\n"
        f"🎭 Corruption: {country['corruption']*100:.1f}%\n"
        f"🛢️ Oil Reserve: {country['strategic_oil_reserve']:,.0f}\n"
        f"🌾 Food Reserve: {country['strategic_food_reserve']:,.0f}"
    )

    keyboard = [
        [InlineKeyboardButton("🖨️ Print Money", callback_data="eco_print"),
         InlineKeyboardButton("📊 Set Tax", callback_data="eco_tax")],
        [InlineKeyboardButton("🏦 Set Interest", callback_data="eco_interest"),
         InlineKeyboardButton("💳 Take Loan", callback_data="eco_loan")],
        [InlineKeyboardButton("🛢️ Buy Oil Reserve", callback_data="eco_oil_reserve"),
         InlineKeyboardButton("🌾 Buy Food Reserve", callback_data="eco_food_reserve")],
    ]
    await update.message.reply_text(text, reply_markup=InlineKeyboardMarkup(keyboard))


async def callback_print_money(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    country = get_country_by_player(query.from_user.id)
    if not country:
        return
    amount = country["money"] * 0.1
    execute("UPDATE countries SET money = money + ?, printed_money_total = printed_money_total + ?, inflation = inflation + ? WHERE id = ?",
            (amount, amount, game_config.INFLATION_RATE_PER_PRINT, country["id"]))
    country = get_country_by_id(country["id"])
    await query.edit_message_text(
        t("money_printed", get_lang(query.from_user.id), amount=amount,
          total=country["money"], inflation=country["inflation"]*100)
    )


async def callback_set_tax(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    keyboard = []
    for rate in [0.05, 0.10, 0.15, 0.20, 0.25, 0.30, 0.35, 0.40]:
        keyboard.append([InlineKeyboardButton(f"{rate*100:.0f}%", callback_data=f"tax_set_{rate}")])
    await query.edit_message_text(t("select_tax_rate", get_lang(query.from_user.id)),
                                  reply_markup=InlineKeyboardMarkup(keyboard))


async def callback_tax_set(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    rate = float(query.data.replace("tax_set_", ""))
    execute("UPDATE countries SET tax_rate = ? WHERE player_id = (SELECT id FROM players WHERE telegram_id = ?)",
            (rate, query.from_user.id))
    await query.edit_message_text(t("tax_rate_set", get_lang(query.from_user.id), rate=int(rate*100)))


async def callback_set_interest(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    keyboard = []
    for rate in [0.01, 0.02, 0.03, 0.05, 0.07, 0.10, 0.15]:
        keyboard.append([InlineKeyboardButton(f"{rate*100:.1f}%", callback_data=f"int_set_{rate}")])
    await query.edit_message_text(t("set_interest_rate", get_lang(query.from_user.id)), reply_markup=InlineKeyboardMarkup(keyboard))


async def callback_interest_set(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    rate = float(query.data.replace("int_set_", ""))
    execute("UPDATE countries SET central_bank_rate = ? WHERE player_id = (SELECT id FROM players WHERE telegram_id = ?)",
            (rate, query.from_user.id))
    await query.edit_message_text(t("interest_rate_set", get_lang(query.from_user.id), rate=int(rate*100)))


async def callback_loan(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    country = get_country_by_player(query.from_user.id)
    if not country:
        return
    lang = get_lang(query.from_user.id)
    max_loan = country["gdp"] * game_config.MAX_DEBT_RATIO
    available = max_loan - country["debt"]
    keyboard = []
    for amt in [100_000_000, 500_000_000, 1_000_000_000, 5_000_000_000]:
        if amt <= available:
            keyboard.append([InlineKeyboardButton(f"💳 ${amt/1e6:.0f}M", callback_data=f"loan_take_{amt}")])
    if not keyboard:
        await query.edit_message_text(t("no_loans", get_lang(query.from_user.id)))
        return
    await query.edit_message_text(t("loan_title", lang, debt=country["debt"], max=max_loan,
                                    available=available, rate=country["central_bank_rate"]*100),
                                  reply_markup=InlineKeyboardMarkup(keyboard))


async def callback_loan_take(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    amount = float(query.data.replace("loan_take_", ""))
    country = get_country_by_player(query.from_user.id)
    if not country:
        return
    max_loan = country["gdp"] * game_config.MAX_DEBT_RATIO
    if country["debt"] + amount > max_loan:
        await query.edit_message_text(t("loan_exceeds", get_lang(query.from_user.id)))
        return
    execute("UPDATE countries SET money = money + ?, debt = debt + ? WHERE id = ?",
            (amount, amount, country["id"]))
    country = get_country_by_id(country["id"])
    lang = get_lang(query.from_user.id)
    await query.edit_message_text(t("loan_approved", lang, amount=amount, debt=country["debt"],
                                    money=country["money"], rate=country["central_bank_rate"]*100))


async def callback_oil_reserve(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    country = get_country_by_player(query.from_user.id)
    if not country:
        return
    cost = 50_000_000
    if country["money"] < cost:
        await query.edit_message_text(t("insufficient_funds", get_lang(query.from_user.id), need=cost, have=country["money"]))
        return
    execute("UPDATE countries SET money = money - ?, strategic_oil_reserve = strategic_oil_reserve + 1000 WHERE id = ?",
            (cost, country["id"]))
    await query.edit_message_text(t("oil_reserve_bought", get_lang(query.from_user.id)))


async def callback_food_reserve(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    country = get_country_by_player(query.from_user.id)
    if not country:
        return
    cost = 30_000_000
    if country["money"] < cost:
        await query.edit_message_text(t("insufficient_funds", get_lang(query.from_user.id), need=cost, have=country["money"]))
        return
    execute("UPDATE countries SET money = money - ?, strategic_food_reserve = strategic_food_reserve + 1000 WHERE id = ?",
            (cost, country["id"]))
    await query.edit_message_text(t("food_reserve_bought", get_lang(query.from_user.id)))


# ───────────────────────── RESOURCES ─────────────────────────

RESOURCE_EMOJIS = {"oil": "🛢️", "natural_gas": "🔥", "coal": "⚫", "uranium": "☢️",
                   "iron": "⚙️", "gold": "🥇", "rare_minerals": "💎"}
RESOURCE_NAMES = {"oil": "Oil", "natural_gas": "Natural Gas", "coal": "Coal",
                  "uranium": "Uranium", "iron": "Iron", "gold": "Gold",
                  "rare_minerals": "Rare Minerals"}


async def cmd_resources(update: Update, context: ContextTypes.DEFAULT_TYPE):
    player = ensure_player(update)
    tid = player["telegram_id"]
    country = get_country_by_player(tid)
    if not country:
        await update.message.reply_text(tr("no_country_yet", tid))
        return

    resources = get_country_resources(country["id"])
    text = f"📦 Resources of {country['name']}\n{'='*40}\n\n"
    keyboard = []
    for res in resources:
        emoji = RESOURCE_EMOJIS.get(res["resource_type"], "📦")
        net = res["production_per_tick"] - res["consumption_per_tick"]
        net_str = f"+{net:.0f}" if net >= 0 else f"{net:.0f}"
        text += f"{emoji} {RESOURCE_NAMES.get(res['resource_type'], res['resource_type'].replace('_',' ').title())}\n"
        text += f"   Stock: {res['amount']:,.0f} | Prod: {res['production_per_tick']:.0f}/tick\n"
        text += f"   Cons: {res['consumption_per_tick']:.0f}/tick | Net: {net_str}\n"
        text += f"   Price: ${res['price']:,.0f}\n\n"
        keyboard.append([InlineKeyboardButton(
            f"🛒 Trade {RESOURCE_NAMES.get(res['resource_type'], res['resource_type'])}",
            callback_data=f"res_trade_{res['resource_type']}"
        )])
    keyboard.append([InlineKeyboardButton("🔄 Refresh", callback_data="res_refresh")])
    await update.message.reply_text(text, reply_markup=InlineKeyboardMarkup(keyboard))


async def callback_res_trade(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show buy/sell options for a resource."""
    query = update.callback_query
    await query.answer()
    res_type = query.data.replace("res_trade_", "")
    lang = get_lang(query.from_user.id)
    country = get_country_by_player(query.from_user.id)
    if not country:
        return

    res = query_one("SELECT * FROM country_resources WHERE country_id = ? AND resource_type = ?",
                    (country["id"], res_type))
    if not res:
        return

    name = RESOURCE_NAMES.get(res_type, res_type.replace('_', ' ').title())
    text = (f"{RESOURCE_EMOJIS.get(res_type, '📦')} {name}\n{'='*40}\n\n"
           f"Stock: {res['amount']:,.0f}\n"
           f"Market Price: ${res['price']:,.0f}/unit\n\n"
           f"NET income: {res['production_per_tick'] - res['consumption_per_tick']:.0f}/tick")

    keyboard = [
        [InlineKeyboardButton("🛒 Buy 100 units", callback_data=f"res_buy_100_{res_type}")],
        [InlineKeyboardButton("🛒 Buy 1000 units", callback_data=f"res_buy_1000_{res_type}")],
        [InlineKeyboardButton("🛒 Buy 10000 units", callback_data=f"res_buy_10000_{res_type}")],
        [InlineKeyboardButton("💵 Sell 100 units", callback_data=f"res_sell_100_{res_type}")],
        [InlineKeyboardButton("💵 Sell 1000 units", callback_data=f"res_sell_1000_{res_type}")],
        [InlineKeyboardButton("💵 Sell 10000 units", callback_data=f"res_sell_10000_{res_type}")],
    ]
    await query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(keyboard))


async def callback_res_buy(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Buy resources."""
    query = update.callback_query
    await query.answer()
    parts = query.data.split("_")
    amount = float(parts[2])
    res_type = parts[3]
    lang = get_lang(query.from_user.id)
    country = get_country_by_player(query.from_user.id)
    if not country:
        return

    res = query_one("SELECT * FROM country_resources WHERE country_id = ? AND resource_type = ?",
                    (country["id"], res_type))
    if not res:
        return

    total_cost = amount * res["price"]
    if country["money"] < total_cost:
        await query.edit_message_text(t("insufficient_funds", lang, need=total_cost, have=country["money"]))
        return

    # Market price moves up on large buys
    price_change = 1.0 + min(0.2, amount / 10000 * 0.05)
    execute("UPDATE countries SET money = money - ? WHERE id = ?", (total_cost, country["id"]))
    execute("UPDATE country_resources SET amount = amount + ? WHERE country_id = ? AND resource_type = ?",
            (amount, country["id"], res_type))

    name = RESOURCE_NAMES.get(res_type, res_type)
    await query.edit_message_text(
        f"✅ Bought {amount:,.0f} {name} for ${total_cost:,.0f}\n\n"
        f"New stock: {res['amount'] + amount:,.0f}\n"
        f"Money: ${country['money'] - total_cost:,.0f}"
    )


async def callback_res_sell(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Sell resources."""
    query = update.callback_query
    await query.answer()
    parts = query.data.split("_")
    amount = float(parts[2])
    res_type = parts[3]
    lang = get_lang(query.from_user.id)
    country = get_country_by_player(query.from_user.id)
    if not country:
        return

    res = query_one("SELECT * FROM country_resources WHERE country_id = ? AND resource_type = ?",
                    (country["id"], res_type))
    if not res:
        return

    if res["amount"] < amount:
        await query.edit_message_text(f"❌ Not enough {res_type}! You have {res['amount']:,.0f}.")
        return

    total_gain = amount * res["price"]
    execute("UPDATE countries SET money = money + ? WHERE id = ?", (total_gain, country["id"]))
    execute("UPDATE country_resources SET amount = amount - ? WHERE country_id = ? AND resource_type = ?",
            (amount, country["id"], res_type))

    name = RESOURCE_NAMES.get(res_type, res_type.replace('_', ' ').title())
    await query.edit_message_text(
        f"✅ Sold {amount:,.0f} {name} for ${total_gain:,.0f}\n\n"
        f"New balance: ${country['money'] + total_gain:,.0f}"
    )


async def callback_res_refresh(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Refresh resources view."""
    query = update.callback_query
    await query.answer()
    lang = get_lang(query.from_user.id)
    country = get_country_by_player(query.from_user.id)
    if not country:
        return

    resources = get_country_resources(country["id"])
    text = f"📦 Resources of {country['name']}\n{'='*40}\n\n"
    keyboard = []
    for res in resources:
        emoji = RESOURCE_EMOJIS.get(res["resource_type"], "📦")
        net = res["production_per_tick"] - res["consumption_per_tick"]
        net_str = f"+{net:.0f}" if net >= 0 else f"{net:.0f}"
        text += f"{emoji} {RESOURCE_NAMES.get(res['resource_type'], res['resource_type'].replace('_',' ').title())}\n"
        text += f"   Stock: {res['amount']:,.0f} | Prod: {res['production_per_tick']:.0f}/tick\n"
        text += f"   Cons: {res['consumption_per_tick']:.0f}/tick | Net: {net_str}\n"
        text += f"   Price: ${res['price']:,.0f}\n\n"
        keyboard.append([InlineKeyboardButton(
            f"🛒 Trade {RESOURCE_NAMES.get(res['resource_type'], res['resource_type'])}",
            callback_data=f"res_trade_{res['resource_type']}"
        )])
    keyboard.append([InlineKeyboardButton("🔄 Refresh", callback_data="res_refresh")])
    await query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(keyboard))


# ───────────────────────── COMPANIES ─────────────────────────


# ───────────────────────── COMPANIES ─────────────────────────

async def cmd_companies(update: Update, context: ContextTypes.DEFAULT_TYPE):
    player = ensure_player(update)
    tid = player["telegram_id"]
    country = get_country_by_player(tid)
    if not country:
        await update.message.reply_text(tr("no_country_yet", tid))
        return

    companies = get_country_companies(country["id"])
    text = f"🏭 Companies in {country['name']}\n{'='*40}\n\n"
    keyboard = []

    if not companies:
        text += tr("no_companies", tid)
    else:
        for comp in companies:
            status = "❌ BANKRUPT" if comp["is_bankrupt"] else "✅"
            spec = f" [{comp['specialization']}]" if comp['specialization'] != 'none' else ""
            text += (f"{status} {comp['name']}{spec}\n"
                    f"   Type: {comp['company_type'].replace('_', ' ').title()}\n"
                    f"   Value: ${comp['value']:,.0f} | Stock: ${comp['stock_price']:,.2f}\n"
                    f"   Employees: {comp['employees']:,} | Factories: {comp['factories']}\n"
                    f"   Income: ${comp['income']:,.0f} | Profit: ${comp['profit']:,.0f}\n"
                    f"   Capacity: {comp['production_capacity']:,.0f} | Research: Lv{comp['research_level']}\n\n")
            if not comp["is_bankrupt"]:
                keyboard.append([InlineKeyboardButton(
                    f"⚙️ Manage {comp['name']}",
                    callback_data=f"company_manage_{comp['id']}"
                )])

    keyboard.append([InlineKeyboardButton("🏭 Create New Company", callback_data="create_company_menu")])
    await update.message.reply_text(text, reply_markup=InlineKeyboardMarkup(keyboard) if keyboard else None)


async def callback_create_company_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show company creation menu from companies list."""
    query = update.callback_query
    await query.answer()
    lang = get_lang(query.from_user.id)

    keyboard = []
    categories = {"energy": "⚡ Energy", "industrial": "🏭 Industrial",
                  "technology": "💻 Technology", "military": "🎖️ Military", "financial": "🏦 Financial"}
    for cat, label in categories.items():
        types = [(k, v) for k, v in COMPANY_TYPES.items() if v["category"] == cat]
        for comp_type, data in types[:3]:
            keyboard.append([InlineKeyboardButton(
                f"{label} - {comp_type.replace('_', ' ').title()} (${data['base_cost']/1e6:.0f}M)",
                callback_data=f"build_company_{comp_type}"
            )])
    await query.edit_message_text(t("create_company", lang), reply_markup=InlineKeyboardMarkup(keyboard))


async def cmd_create_company(update: Update, context: ContextTypes.DEFAULT_TYPE):
    player = ensure_player(update)
    tid = player["telegram_id"]
    country = get_country_by_player(tid)
    if not country:
        await update.message.reply_text(tr("no_country_yet", tid))
        return

    keyboard = []
    categories = {"energy": "⚡ Energy", "industrial": "🏭 Industrial",
                  "technology": "💻 Technology", "military": "🎖️ Military", "financial": "🏦 Financial"}
    for cat, label in categories.items():
        types = [(k, v) for k, v in COMPANY_TYPES.items() if v["category"] == cat]
        for comp_type, data in types[:3]:
            keyboard.append([InlineKeyboardButton(
                f"{label} - {comp_type.replace('_', ' ').title()} (${data['base_cost']/1e6:.0f}M)",
                callback_data=f"build_company_{comp_type}"
            )])
    await update.message.reply_text(t("create_company", tid), reply_markup=InlineKeyboardMarkup(keyboard))


async def callback_build_company(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    comp_type = query.data.replace("build_company_", "")
    template = COMPANY_TYPES.get(comp_type)
    if not template:
        return
    country = get_country_by_player(query.from_user.id)
    if not country:
        return
    lang = get_lang(query.from_user.id)

    # Check resource requirements
    req = BUILD_RESOURCE_COSTS.get(comp_type, {})
    has_res, missing = check_resources(country["id"], req)
    if not has_res:
        missing_text = ", ".join(f"{k}: {v:,.0f}" for k, v in missing.items())
        await query.edit_message_text(f"❌ Not enough resources!\n\nMissing: {missing_text}\n\n"
                                     f"Use the Resources menu to buy what you need.")
        return

    if country["money"] < template["base_cost"]:
        await query.edit_message_text(t("insufficient_funds", lang,
                                        need=template["base_cost"], have=country["money"]))
        return

    # Deduct resources
    deduct_resources(country["id"], req)
    create_construction_project(country["id"], "company", f"{comp_type.replace('_', ' ').title()} Co.",
                               template["base_cost"], 5, json.dumps({
                                   "company_type": comp_type, "category": template["category"],
                                   "value": template["base_cost"], "employees": template["base_employees"], "factories": 1
                               }))
    execute("UPDATE countries SET money = money - ? WHERE id = ?", (template["base_cost"], country["id"]))
    await query.edit_message_text(f"🏗️ Construction started! {comp_type.replace('_', ' ').title()} - 5 turns")


# ───────────────────────── COMPANY MANAGEMENT ─────────────────────────

async def callback_company_manage(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show company management menu."""
    query = update.callback_query
    await query.answer()
    company_id = int(query.data.replace("company_manage_", ""))
    lang = get_lang(query.from_user.id)

    from database import get_company
    company = get_company(company_id)
    if not company:
        return

    country = get_country_by_player(query.from_user.id)
    if not country or company["country_id"] != country["id"]:
        await query.edit_message_text("❌ Not your company!")
        return

    text = (f"🏭 {company['name']}\n{'='*40}\n\n"
           f"Type: {company['company_type'].replace('_', ' ').title()}\n"
           f"Value: ${company['value']:,.0f}\n"
           f"Factories: {company['factories']}\n"
           f"Capacity: {company['production_capacity']:,.0f}\n"
           f"Employees: {company['employees']:,}\n"
           f"Specialization: {company['specialization']}\n"
           f"Research Level: {company['research_level']}\n"
           f"Quality: {company['quality_level']:.1f}\n"
           f"Export Focus: {company['export_focus']:.1f}x\n")

    keyboard = [
        [InlineKeyboardButton("🏗️ Upgrade Factory ($5M)", callback_data=f"company_upgrade_factory_{company_id}")],
        [InlineKeyboardButton("📈 Increase Capacity ($3M)", callback_data=f"company_upgrade_capacity_{company_id}")],
        [InlineKeyboardButton("💰 Invest Capital", callback_data=f"company_invest_{company_id}")],
        [InlineKeyboardButton("👥 Hire Workers ($1M/100)", callback_data=f"company_hire_{company_id}")],
        [InlineKeyboardButton("👤 Fire Workers", callback_data=f"company_fire_{company_id}")],
        [InlineKeyboardButton("🔬 Research Division ($10M)", callback_data=f"company_research_{company_id}")],
        [InlineKeyboardButton("⚙️ Specialize", callback_data=f"company_spec_menu_{company_id}")],
        [InlineKeyboardButton("💲 Set Prices", callback_data=f"company_price_{company_id}")],
        [InlineKeyboardButton("📊 Export Focus", callback_data=f"company_export_{company_id}")],
        [InlineKeyboardButton("💵 Sell Company (70%)", callback_data=f"company_sell_{company_id}")],
    ]
    if not company["is_government_owned"]:
        keyboard.append([InlineKeyboardButton("🏛️ Nationalize ($50M)", callback_data=f"company_nationalize_{company_id}")])
    else:
        keyboard.append([InlineKeyboardButton("💰 Government Subsidy ($20M)", callback_data=f"company_subsidy_{company_id}")])

    await query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(keyboard))


async def callback_upgrade_factory(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Upgrade company factory."""
    query = update.callback_query
    await query.answer()
    company_id = int(query.data.split("_")[-1])
    lang = get_lang(query.from_user.id)
    country = get_country_by_player(query.from_user.id)

    from database import get_company, upgrade_company_factories
    company = get_company(company_id)
    if not company or company["country_id"] != country["id"]:
        return

    cost = 5_000_000
    if country["money"] < cost:
        await query.edit_message_text(t("insufficient_funds", lang, need=cost, have=country["money"]))
        return

    execute("UPDATE countries SET money = money - ? WHERE id = ?", (cost, country["id"]))
    upgrade_company_factories(company_id, cost)
    await query.edit_message_text(f"✅ Factory added! Now: {company['factories'] + 1} factories")


async def callback_upgrade_capacity(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Upgrade company production capacity."""
    query = update.callback_query
    await query.answer()
    company_id = int(query.data.split("_")[-1])
    lang = get_lang(query.from_user.id)
    country = get_country_by_player(query.from_user.id)

    from database import get_company, upgrade_company_capacity
    company = get_company(company_id)
    if not company or company["country_id"] != country["id"]:
        return

    cost = 3_000_000
    if country["money"] < cost:
        await query.edit_message_text(t("insufficient_funds", lang, need=cost, have=country["money"]))
        return

    execute("UPDATE countries SET money = money - ? WHERE id = ?", (cost, country["id"]))
    upgrade_company_capacity(company_id, cost)
    await query.edit_message_text(f"✅ Capacity increased to {company['production_capacity'] * 1.25:,.0f}")


async def callback_company_invest(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show investment options."""
    query = update.callback_query
    await query.answer()
    company_id = int(query.data.split("_")[-1])
    lang = get_lang(query.from_user.id)

    keyboard = [
        [InlineKeyboardButton("$10M", callback_data=f"company_invest_10_{company_id}")],
        [InlineKeyboardButton("$50M", callback_data=f"company_invest_50_{company_id}")],
        [InlineKeyboardButton("$100M", callback_data=f"company_invest_100_{company_id}")],
        [InlineKeyboardButton("$500M", callback_data=f"company_invest_500_{company_id}")],
    ]
    await query.edit_message_text("💰 Select investment amount:", reply_markup=InlineKeyboardMarkup(keyboard))


async def callback_company_invest_amount(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Process investment."""
    query = update.callback_query
    await query.answer()
    parts = query.data.split("_")
    amount = float(parts[2]) * 1_000_000
    company_id = int(parts[3])
    lang = get_lang(query.from_user.id)
    country = get_country_by_player(query.from_user.id)

    from database import invest_in_company
    if country["money"] < amount:
        await query.edit_message_text(t("insufficient_funds", lang, need=amount, have=country["money"]))
        return

    execute("UPDATE countries SET money = money - ? WHERE id = ?", (amount, country["id"]))
    invest_in_company(company_id, amount)
    await query.edit_message_text(f"✅ Invested ${amount:,.0f} in company!")


async def callback_company_hire(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Hire 100 workers for $1M."""
    query = update.callback_query
    await query.answer()
    company_id = int(query.data.split("_")[-1])
    lang = get_lang(query.from_user.id)
    country = get_country_by_player(query.from_user.id)

    from database import hire_employees
    cost = 1_000_000
    if country["money"] < cost:
        await query.edit_message_text(t("insufficient_funds", lang, need=cost, have=country["money"]))
        return

    execute("UPDATE countries SET money = money - ? WHERE id = ?", (cost, country["id"]))
    hire_employees(company_id, 100)
    await query.edit_message_text("✅ Hired 100 workers!")


async def callback_company_fire(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Fire 100 workers."""
    query = update.callback_query
    await query.answer()
    company_id = int(query.data.split("_")[-1])
    from database import fire_employees
    fire_employees(company_id, 100)
    await query.edit_message_text("✅ Fired 100 workers.")


async def callback_company_research(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Upgrade company research."""
    query = update.callback_query
    await query.answer()
    company_id = int(query.data.split("_")[-1])
    lang = get_lang(query.from_user.id)
    country = get_country_by_player(query.from_user.id)

    from database import get_company, upgrade_company_research
    company = get_company(company_id)
    if not company or company["country_id"] != country["id"]:
        return

    cost = 10_000_000
    if country["money"] < cost:
        await query.edit_message_text(t("insufficient_funds", lang, need=cost, have=country["money"]))
        return

    execute("UPDATE countries SET money = money - ? WHERE id = ?", (cost, country["id"]))
    upgrade_company_research(company_id, cost)
    await query.edit_message_text(f"✅ Research level upgraded to {company['research_level'] + 1}!")


async def callback_company_spec_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show specialization menu."""
    query = update.callback_query
    await query.answer()
    company_id = int(query.data.split("_")[-1])

    keyboard = [
        [InlineKeyboardButton("🏆 Quality (1.5x value)", callback_data=f"company_spec_quality_{company_id}")],
        [InlineKeyboardButton("🌍 Export (2x income)", callback_data=f"company_spec_export_{company_id}")],
        [InlineKeyboardButton("📦 Volume (1.3x capacity)", callback_data=f"company_spec_volume_{company_id}")],
        [InlineKeyboardButton("🔬 Tech (1.2x all)", callback_data=f"company_spec_tech_{company_id}")],
    ]
    await query.edit_message_text("⚙️ Select specialization:", reply_markup=InlineKeyboardMarkup(keyboard))


async def callback_company_spec(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Apply specialization."""
    query = update.callback_query
    await query.answer()
    parts = query.data.split("_")
    spec_type = parts[2]
    company_id = int(parts[3])
    lang = get_lang(query.from_user.id)
    country = get_country_by_player(query.from_user.id)

    from database import specialize_company
    cost = 20_000_000
    if country["money"] < cost:
        await query.edit_message_text(t("insufficient_funds", lang, need=cost, have=country["money"]))
        return

    execute("UPDATE countries SET money = money - ? WHERE id = ?", (cost, country["id"]))
    specialize_company(company_id, spec_type)
    await query.edit_message_text(f"✅ Company specialized: {spec_type}")


async def callback_company_price(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Set company price."""
    query = update.callback_query
    await query.answer()
    company_id = int(query.data.split("_")[-1])

    keyboard = [
        [InlineKeyboardButton("0.5x (Cheap)", callback_data=f"company_price_set_0.5_{company_id}")],
        [InlineKeyboardButton("0.75x", callback_data=f"company_price_set_0.75_{company_id}")],
        [InlineKeyboardButton("1.0x (Normal)", callback_data=f"company_price_set_1.0_{company_id}")],
        [InlineKeyboardButton("1.25x", callback_data=f"company_price_set_1.25_{company_id}")],
        [InlineKeyboardButton("1.5x", callback_data=f"company_price_set_1.5_{company_id}")],
        [InlineKeyboardButton("2.0x (Expensive)", callback_data=f"company_price_set_2.0_{company_id}")],
    ]
    await query.edit_message_text("💲 Select price multiplier:", reply_markup=InlineKeyboardMarkup(keyboard))


async def callback_company_price_set(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Set price multiplier."""
    query = update.callback_query
    await query.answer()
    parts = query.data.split("_")
    price = float(parts[3])
    company_id = int(parts[4])

    from database import set_company_price
    set_company_price(company_id, price)
    await query.edit_message_text(f"✅ Price set to {price}x")


async def callback_company_export(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Set export focus."""
    query = update.callback_query
    await query.answer()
    company_id = int(query.data.split("_")[-1])
    lang = get_lang(query.from_user.id)
    country = get_country_by_player(query.from_user.id)

    from database import update_company
    cost = 15_000_000
    if country["money"] < cost:
        await query.edit_message_text(t("insufficient_funds", lang, need=cost, have=country["money"]))
        return

    execute("UPDATE countries SET money = money - ? WHERE id = ?", (cost, country["id"]))
    update_company(company_id, export_focus=2.0)
    await query.edit_message_text("✅ Export focus activated! 2x income from exports")


async def callback_company_sell(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Sell company."""
    query = update.callback_query
    await query.answer()
    company_id = int(query.data.split("_")[-1])
    lang = get_lang(query.from_user.id)
    country = get_country_by_player(query.from_user.id)

    from database import get_company, sell_company
    company = get_company(company_id)
    if not company or company["country_id"] != country["id"]:
        return

    sale_price = sell_company(country["id"], company_id)
    if sale_price:
        execute("UPDATE countries SET money = money + ? WHERE id = ?", (sale_price, country["id"]))
        await query.edit_message_text(f"✅ Company sold for ${sale_price:,.0f}!")
    else:
        await query.edit_message_text("❌ Could not sell company!")


async def callback_company_nationalize(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Nationalize a company."""
    query = update.callback_query
    await query.answer()
    company_id = int(query.data.split("_")[-1])
    lang = get_lang(query.from_user.id)
    country = get_country_by_player(query.from_user.id)

    from database import nationalize_company
    cost = 50_000_000
    if country["money"] < cost:
        await query.edit_message_text(t("insufficient_funds", lang, need=cost, have=country["money"]))
        return

    execute("UPDATE countries SET money = money - ? WHERE id = ?", (cost, country["id"]))
    nationalize_company(company_id)
    await query.edit_message_text("✅ Company nationalized! Government-owned.")


async def callback_company_subsidy(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Government subsidy."""
    query = update.callback_query
    await query.answer()
    company_id = int(query.data.split("_")[-1])
    lang = get_lang(query.from_user.id)
    country = get_country_by_player(query.from_user.id)

    from database import subsidy_company
    cost = 20_000_000
    if country["money"] < cost:
        await query.edit_message_text(t("insufficient_funds", lang, need=cost, have=country["money"]))
        return

    execute("UPDATE countries SET money = money - ? WHERE id = ?", (cost, country["id"]))
    subsidy_company(company_id, cost)
    await query.edit_message_text("✅ Government subsidy provided!")


# ───────────────────────── MILITARY ─────────────────────────

async def cmd_military(update: Update, context: ContextTypes.DEFAULT_TYPE):
    player = ensure_player(update)
    tid = player["telegram_id"]
    country = get_country_by_player(tid)
    if not country:
        await update.message.reply_text(tr("no_country_yet", tid))
        return

    units = get_country_military(country["id"])
    text = (f"🎖️ Military of {country['name']}\n{'='*40}\n\n"
           f"💪 Power: {country['military_power']:,.0f}\n"
           f"💵 Budget: ${country['military_budget']:,.0f}/tick\n"
           f"🔬 Tech: {country['technology_level']:.1f}\n\n")

    categories = {"land": "🏰 LAND", "air": "✈️ AIR", "sea": "🚢 SEA", "missile": "🚀 MISSILES"}
    for cat, label in categories.items():
        cat_units = [u for u in units if u["category"] == cat]
        if cat_units:
            text += f"{label}\n"
            for u in cat_units:
                text += f"  {u['unit_type'].replace('_', ' ').title()}: {u['count']:,}\n"
            text += "\n"

    keyboard = [
        [InlineKeyboardButton("🛒 Buy Units", callback_data="mil_buy")],
    ]
    await update.message.reply_text(text, reply_markup=InlineKeyboardMarkup(keyboard))


async def callback_buy_units(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    keyboard = []
    categories = {"land": "🏰 Land", "air": "✈️ Air", "sea": "🚢 Sea", "missile": "🚀 Missiles"}
    for cat, label in categories.items():
        units = [(k, v) for k, v in MILITARY_UNITS.items() if v["category"] == cat]
        for unit_type, data in units[:4]:
            keyboard.append([InlineKeyboardButton(
                f"{label} - {unit_type.replace('_', ' ').title()} (${data['cost']/1e6:.1f}M)",
                callback_data=f"buy_unit_{unit_type}"
            )])
    await query.edit_message_text(t("select_unit_buy", get_lang(query.from_user.id)),
                                  reply_markup=InlineKeyboardMarkup(keyboard))


async def callback_buy_unit(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    unit_type = query.data.replace("buy_unit_", "")
    template = MILITARY_UNITS.get(unit_type)
    if not template:
        return
    country = get_country_by_player(query.from_user.id)
    if not country:
        return
    lang = get_lang(query.from_user.id)
    if country["technology_level"] * 10 < template.get("tech", 0):
        await query.edit_message_text(f"❌ Tech too low! Need {template['tech']/10:.1f}")
        return

    # Check resource requirements
    req = BUILD_RESOURCE_COSTS.get(unit_type, {})
    has_res, missing = check_resources(country["id"], req)
    if not has_res:
        missing_text = ", ".join(f"{k}: {v:,.0f}" for k, v in missing.items())
        await query.edit_message_text(f"❌ Not enough resources!\n\nMissing: {missing_text}\n\n"
                                     f"Use the Resources menu to buy what you need.")
        return

    if country["money"] < template["cost"]:
        await query.edit_message_text(t("insufficient_funds", lang,
                                        need=template["cost"], have=country["money"]))
        return

    # Deduct resources
    deduct_resources(country["id"], req)

    unit = query_one("SELECT * FROM military_units WHERE country_id = ? AND unit_type = ?",
                     (country["id"], unit_type))
    if unit:
        execute("UPDATE military_units SET count = count + 1 WHERE country_id = ? AND unit_type = ?",
                (country["id"], unit_type))
    else:
        execute("INSERT INTO military_units (country_id, unit_type, category, count) VALUES (?, ?, ?, 1)",
                (country["id"], unit_type, template["category"]))

    execute("UPDATE countries SET money = money - ? WHERE id = ?", (template["cost"], country["id"]))
    await query.edit_message_text(t("unit_purchased", lang,
                                    qty=1, unit=unit_type.replace('_', ' ').title(),
                                    cost=template["cost"],
                                    money=country["money"] - template["cost"]))


# ───────────────────────── TRANSPORT ─────────────────────────

async def cmd_transport(update: Update, context: ContextTypes.DEFAULT_TYPE):
    player = ensure_player(update)
    country = get_country_by_player(player["telegram_id"])
    if not country:
        await update.message.reply_text(tr("no_country_yet", player["telegram_id"]))
        return

    units = get_country_transport(country["id"])
    text = f"🚚 Transport - {country['name']}\n{'='*40}\n\n"
    for u in units:
        text += (f"{u['unit_type'].replace('_', ' ').title()}\n"
                f"   Count: {u['count']} | Capacity: {u['total_capacity']:,.0f}\n"
                f"   Maintenance: ${u['total_maintenance']:,.0f}/tick\n\n")

    keyboard = [[InlineKeyboardButton("🛒 Buy Transport", callback_data="transport_buy")]]
    await update.message.reply_text(text, reply_markup=InlineKeyboardMarkup(keyboard))


async def callback_transport_buy(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    keyboard = []
    for utype, data in TRANSPORT_UNITS.items():
        keyboard.append([InlineKeyboardButton(
            f"{utype.replace('_', ' ').title()} - ${data['cost']/1e6:.0f}M (Cap: {data['capacity']})",
            callback_data=f"buy_transport_{utype}"
        )])
    await query.edit_message_text(t("select_transport", get_lang(query.from_user.id)), reply_markup=InlineKeyboardMarkup(keyboard))


async def callback_buy_transport(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    unit_type = query.data.replace("buy_transport_", "")
    template = TRANSPORT_UNITS.get(unit_type)
    if not template:
        return
    country = get_country_by_player(query.from_user.id)
    if not country:
        return
    lang = get_lang(query.from_user.id)

    # Check resource requirements
    req = BUILD_RESOURCE_COSTS.get(unit_type, {})
    has_res, missing = check_resources(country["id"], req)
    if not has_res:
        missing_text = ", ".join(f"{k}: {v:,.0f}" for k, v in missing.items())
        await query.edit_message_text(f"❌ Not enough resources!\n\nMissing: {missing_text}\n\n"
                                     f"Use the Resources menu to buy what you need.")
        return

    if country["money"] < template["cost"]:
        await query.edit_message_text(t("insufficient_funds", lang, need=template["cost"], have=country["money"]))
        return

    # Deduct resources
    deduct_resources(country["id"], req)

    unit = query_one("SELECT * FROM transport_units WHERE country_id = ? AND unit_type = ?",
                     (country["id"], unit_type))
    if unit:
        execute("UPDATE transport_units SET count = count + 1 WHERE country_id = ? AND unit_type = ?",
                (country["id"], unit_type))
    else:
        execute("INSERT INTO transport_units (country_id, unit_type, category, count) VALUES (?, ?, ?, 1)",
                (country["id"], unit_type, template["category"]))

    execute("UPDATE countries SET money = money - ? WHERE id = ?", (template["cost"], country["id"]))
    await query.edit_message_text(t("transport_purchased", lang, unit=unit_type.replace('_', ' ').title()))


# ───────────────────────── TECHNOLOGY ─────────────────────────

async def cmd_technology(update: Update, context: ContextTypes.DEFAULT_TYPE):
    player = ensure_player(update)
    tid = player["telegram_id"]
    country = get_country_by_player(tid)
    if not country:
        await update.message.reply_text(tr("no_country_yet", tid))
        return

    techs = get_country_technologies(country["id"])
    text = f"🔬 Technology of {country['name']}\n{'='*40}\nLevel: {country['technology_level']:.1f}\n\n"

    researched = [t for t in techs if t["is_researched"]]
    researching = [t for t in techs if not t["is_researched"] and t["research_progress"] > 0]

    # Available = not researched AND no progress yet
    raw_available = [t for t in techs if not t["is_researched"] and t["research_progress"] == 0]

    if researched:
        text += "✅ Researched:\n"
        for t in researched:
            text += f"  • {t['tech_name'].replace('_', ' ').title()}\n"
        text += "\n"

    if researching:
        text += "🔄 Researching:\n"
        for t in researching:
            progress = (t["research_progress"] / t["research_required"]) * 100
            text += f"  • {t['tech_name'].replace('_', ' ').title()}: {progress:.0f}%\n"
        text += "\n"

    # Build keyboard
    keyboard = []

    # 1. Show researching techs (click to view progress)
    for t in researching:
        keyboard.append([InlineKeyboardButton(
            f"🔄 {t['tech_name'].replace('_', ' ').title()} ({t['research_progress']/t['research_required']*100:.0f}%)",
            callback_data=f"tech_view_{t['tech_name']}"
        )])

    # 2. Filter available by prerequisites FIRST, then limit
    startable = []
    for t in raw_available:
        prereqs = TECHNOLOGIES.get(t["tech_name"], {}).get("prereqs", [])
        if not prereqs:
            startable.append(t)
        else:
            prereqs_met = all(
                any(rt["tech_name"] == p and rt["is_researched"] for rt in techs)
                for p in prereqs
            )
            if prereqs_met:
                startable.append(t)

    for t in startable[:5]:
        keyboard.append([InlineKeyboardButton(
            f"🔬 Start: {t['tech_name'].replace('_', ' ').title()}",
            callback_data=f"tech_start_{t['tech_name']}"
        )])

    # 3. Show helpful message if no buttons
    if not keyboard:
        text += "📋 Available to research:\n"
        for t in startable[:10]:
            prereqs = TECHNOLOGIES.get(t["tech_name"], {}).get("prereqs", [])
            cost = TECHNOLOGIES.get(t["tech_name"], {}).get("cost", 0)
            text += f"  • {t['tech_name'].replace('_', ' ').title()} - ${cost/1e6:.0f}M"
            if prereqs:
                text += f" (needs: {', '.join(p.replace('_',' ').title() for p in prereqs)})"
            text += "\n"
        if not startable:
            text += "  No techs available. Research prerequisite technologies first!"

    await update.message.reply_text(text, reply_markup=InlineKeyboardMarkup(keyboard) if keyboard else None)


async def callback_start_research(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    tech_name = query.data.replace("tech_start_", "")
    template = TECHNOLOGIES.get(tech_name)
    if not template:
        return
    country = get_country_by_player(query.from_user.id)
    if not country:
        return
    lang = get_lang(query.from_user.id)

    # Check resource requirements
    req = BUILD_RESOURCE_COSTS.get(tech_name, {})
    has_res, missing = check_resources(country["id"], req)
    if not has_res:
        missing_text = ", ".join(f"{k}: {v:,.0f}" for k, v in missing.items())
        await query.edit_message_text(f"❌ Not enough resources!\n\nMissing: {missing_text}\n\n"
                                     f"Use the Resources menu to buy what you need.")
        return

    if country["money"] < template["cost"]:
        await query.edit_message_text(t("insufficient_funds", lang,
                                        need=template["cost"], have=country["money"]))
        return

    # Deduct resources
    deduct_resources(country["id"], req)

    execute("UPDATE countries SET money = money - ? WHERE id = ?", (template["cost"], country["id"]))
    execute("UPDATE country_technologies SET research_per_turn = ? WHERE country_id = ? AND tech_name = ?",
            (country["education"] * 0.1, country["id"], tech_name))
    await query.edit_message_text(t("research_started", lang,
                                    name=tech_name.replace('_', ' ').title(),
                                    cost=template["cost"], turns=template["turns"],
                                    money=country["money"] - template["cost"]))


async def callback_tech_view(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show details about a technology being researched."""
    query = update.callback_query
    await query.answer()
    tech_name = query.data.replace("tech_view_", "")
    template = TECHNOLOGIES.get(tech_name)
    if not template:
        return

    lang = get_lang(query.from_user.id)
    prereqs = template.get("prereqs", [])
    effects = template.get("effects", {})

    text = f"🔬 {tech_name.replace('_', ' ').title()}\n\n"
    text += f"Cost: ${template['cost']:,.0f}\n"
    text += f"Turns: {template['turns']}\n"
    if prereqs:
        text += f"Prerequisites: {', '.join(prereqs)}\n"
    text += "\nEffects:\n"
    for effect, value in effects.items():
        text += f"  • {effect.replace('_', ' ').title()}: +{value*100:.0f}%\n"

    await query.edit_message_text(text)


# ───────────────────────── DIPLOMACY ─────────────────────────

async def cmd_diplomacy(update: Update, context: ContextTypes.DEFAULT_TYPE):
    player = ensure_player(update)
    tid = player["telegram_id"]
    country = get_country_by_player(tid)
    if not country:
        await update.message.reply_text(tr("no_country_yet", tid))
        return

    others = query_all("SELECT id, name, gdp, military_power FROM countries WHERE id != ? AND is_alive = 1", (country["id"],))
    text = f"🤝 Diplomacy of {country['name']}\n{'='*40}\n\n"

    sanctions = get_country_sanctions(country["id"])
    if sanctions:
        text += "🚫 Sanctions Against You:\n"
        for s in sanctions:
            text += f"  • {s['source_name']} ({s['sanction_type']})\n"
        text += "\n"

    keyboard = []
    for other in others[:10]:
        keyboard.append([InlineKeyboardButton(f"🌍 {other['name']}", callback_data=f"diplo_view_{other['id']}")])

    await update.message.reply_text(text + t("select_country", player["telegram_id"]), reply_markup=InlineKeyboardMarkup(keyboard))


async def callback_diplo_view(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    target_id = int(query.data.replace("diplo_view_", ""))
    target = get_country_by_id(target_id)
    if not target:
        return

    keyboard = [
        [InlineKeyboardButton("🚫 Sanction Trade", callback_data=f"sanction_trade_{target_id}")],
        [InlineKeyboardButton("🚫 Sanction Financial", callback_data=f"sanction_fin_{target_id}")],
        [InlineKeyboardButton("⛔ Full Sanction", callback_data=f"sanction_full_{target_id}")],
        [InlineKeyboardButton("🤝 Propose Trade", callback_data=f"propose_trade_{target_id}")],
        [InlineKeyboardButton("⚔️ Declare War", callback_data=f"war_confirm_{target_id}")],
    ]
    await query.edit_message_text(
        f"🌍 {target['name']}\nGDP: ${target['gdp']:,.0f}\nMilitary: {target['military_power']:,.0f}\nGov: {target['government_type'].replace('_',' ').title()}",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


async def callback_sanction(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = query.data
    target_id = int(data.split("_")[-1])
    sanction_type = "trade" if "trade" in data else "financial" if "fin" in data else "full"

    source = get_country_by_player(query.from_user.id)
    if not source:
        return

    execute("INSERT INTO sanctions (source_country_id, target_country_id, sanction_type, created_turn) VALUES (?, ?, ?, ?)",
            (source["id"], target_id, sanction_type, source["turn_number"]))

    target = get_country_by_id(target_id)
    await query.edit_message_text(t("sanction_placed", get_lang(query.from_user.id),
                                    type=sanction_type.title(), target=target['name']))

    # Send news to group
    try:
        await news_sanction(source["name"], target['name'], sanction_type)
    except Exception:
        pass


async def callback_propose_trade(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Propose trade agreement with another country."""
    query = update.callback_query
    await query.answer()
    target_id = int(query.data.replace("propose_trade_", ""))
    lang = get_lang(query.from_user.id)
    source = get_country_by_player(query.from_user.id)
    if not source:
        return

    target = get_country_by_id(target_id)
    if not target:
        return

    # Check if trade agreement already exists
    existing = query_one("""
        SELECT id FROM trade_agreements
        WHERE ((country1_id = ? AND country2_id = ?) OR (country1_id = ? AND country2_id = ?))
        AND is_active = 1
    """, (source["id"], target_id, target_id, source["id"]))

    if existing:
        await query.edit_message_text(f"❌ Trade agreement with {target['name']} already exists!")
        return

    # Auto-accept trade (simplified: trade oil at market price)
    oil_price = 100.0
    oil_res = query_one("SELECT price FROM country_resources WHERE country_id = ? AND resource_type = 'oil'",
                       (source["id"],))
    if oil_res:
        oil_price = oil_res["price"]

    execute("""
        INSERT INTO trade_agreements (country1_id, country2_id, resource_type, price_per_unit, amount_per_tick, created_turn)
        VALUES (?, ?, 'oil', ?, 100, ?)
    """, (source["id"], target_id, oil_price, source["turn_number"]))

    # Update diplomatic relations
    existing_rel = get_diplomatic_relation(source["id"], target_id)
    if existing_rel:
        new_score = min(100, existing_rel["relation_score"] + 20)
        update_diplomatic_relation(source["id"], target_id, new_score, source["turn_number"])
    else:
        update_diplomatic_relation(source["id"], target_id, 20, source["turn_number"])

    await query.edit_message_text(
        f"🤝 Trade agreement proposed with {target['name']}!\n\n"
        f"Resource: Oil\n"
        f"Price: ${oil_price:,.0f}/unit\n"
        f"Amount: 100 units/tick\n"
        f"Relations improved!"
    )

    # Send news to group
    try:
        await news_trade_agreement(source["name"], target["name"], "Oil")
    except Exception:
        pass


# ───────────────────────── WAR ─────────────────────────

async def cmd_war(update: Update, context: ContextTypes.DEFAULT_TYPE):
    player = ensure_player(update)
    tid = player["telegram_id"]
    lang = player["language"]
    country = get_country_by_player(tid)
    if not country:
        await update.message.reply_text(tr("no_country_yet", tid))
        return

    text = f"⚔️ War Status - {country['name']}\n{'='*40}\n\n"
    if country["at_war_with"]:
        text += t("at_war_with", lang, name=country["at_war_with"]) + "\n\n"

    wars = get_active_wars(country["id"])
    if wars:
        text += t("active_wars", lang) + "\n" if "active_wars" in TRANSLATIONS else "Active Wars:\n"
        for w in wars:
            other = w["defender_name"] if w["attacker_id"] == country["id"] else w["attacker_name"]
            your_losses = w["casualties_attacker"] if w["attacker_id"] == country["id"] else w["casualties_defender"]
            enemy_losses = w["casualties_defender"] if w["attacker_id"] == country["id"] else w["casualties_attacker"]
            text += f"\n⚔️ {w['war_name']}\n  vs {other}\n  Your losses: {your_losses:,}\n  Enemy losses: {enemy_losses:,}\n"
    else:
        text += t("no_active_wars", lang) + "\n"

    if country["war_cooldown"] > 0:
        text += f"\n⏳ {t('war_cooldown', lang, turns=country['war_cooldown'])}"

    keyboard = [
        [InlineKeyboardButton("⚔️ Declare War", callback_data="war_declare")],
    ]
    await update.message.reply_text(text, reply_markup=InlineKeyboardMarkup(keyboard))


async def callback_declare_war(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    lang = get_lang(query.from_user.id)
    country = get_country_by_player(query.from_user.id)
    if not country:
        return
    if country["war_cooldown"] > 0:
        await query.edit_message_text(t("war_cooldown", lang, turns=country["war_cooldown"]))
        return
    if country["at_war_with"]:
        await query.edit_message_text(t("already_at_war", lang))
        return

    targets = query_all("SELECT id, name, military_power FROM countries WHERE id != ? AND is_alive = 1 AND at_war_with IS NULL",
                       (country["id"],))
    keyboard = []
    for tgt in targets[:10]:
        keyboard.append([InlineKeyboardButton(f"⚔️ {tgt['name']} (Mil: {tgt['military_power']:,.0f})",
                                             callback_data=f"war_confirm_{tgt['id']}")])
    await query.edit_message_text(t("select_target", lang), reply_markup=InlineKeyboardMarkup(keyboard))


async def callback_war_confirm(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    target_id = int(query.data.replace("war_confirm_", ""))
    attacker = get_country_by_player(query.from_user.id)
    defender = get_country_by_id(target_id)
    if not attacker or not defender:
        return

    create_war(attacker["id"], target_id, f"{attacker['name']} vs {defender['name']}", attacker["turn_number"])
    execute("UPDATE countries SET at_war_with = ? WHERE id = ?", (defender["name"], attacker["id"]))
    execute("UPDATE countries SET at_war_with = ? WHERE id = ?", (attacker["name"], target_id))

    lang = get_lang(query.from_user.id)
    await query.edit_message_text(t("war_declared", lang, name=attacker["name"], target=defender["name"]))

    # Send news to group
    try:
        await news_war_declared(attacker["name"], defender["name"])
    except Exception:
        pass


# ───────────────────────── STOCK MARKET ─────────────────────────

async def cmd_stock(update: Update, context: ContextTypes.DEFAULT_TYPE):
    player = ensure_player(update)
    country = get_country_by_player(player["telegram_id"])
    if not country:
        await update.message.reply_text(tr("no_country_yet", player["telegram_id"]))
        return

    companies = get_country_companies(country["id"])
    text = f"📈 Stock Market - {country['name']}\n{'='*40}\n\n"
    if not companies:
        text += "No companies to trade."
    else:
        for comp in companies:
            if comp["is_bankrupt"]:
                continue
            change = ((comp["stock_price"] - 10) / 10) * 100
            emoji = "📈" if change >= 0 else "📉"
            text += f"{emoji} {comp['name']}\n   Price: ${comp['stock_price']:,.2f} ({change:+.1f}%)\n   Shares: {comp['shares_available']:,}\n   Value: ${comp['value']:,.0f}\n\n"
    await update.message.reply_text(text)


# ───────────────────────── CONSTRUCTION ─────────────────────────

async def cmd_construction(update: Update, context: ContextTypes.DEFAULT_TYPE):
    player = ensure_player(update)
    country = get_country_by_player(player["telegram_id"])
    if not country:
        await update.message.reply_text(tr("no_country_yet", player["telegram_id"]))
        return

    projects = get_active_projects(country["id"])
    text = f"🏗️ Construction - {country['name']}\n{'='*40}\n\n"
    if projects:
        for p in projects:
            text += f"• {p['project_name']}\n  {p['turns_remaining']} turns | ${p['paid_so_far']:,.0f}/${p['total_cost']:,.0f}\n\n"
    else:
        text += "No active construction.\n"

    keyboard = [
        [InlineKeyboardButton("🛤️ Railway", callback_data="build_railway"),
         InlineKeyboardButton("⚓ Port", callback_data="build_port")],
        [InlineKeyboardButton("✈️ Airport", callback_data="build_airport"),
         InlineKeyboardButton("🛣️ Roads", callback_data="build_road")],
        [InlineKeyboardButton("⚡ Power Grid", callback_data="build_power_grid"),
         InlineKeyboardButton("🌐 Internet", callback_data="build_internet_net")],
        [InlineKeyboardButton("🏭 Build Factory", callback_data="build_factory_menu")],
    ]
    await update.message.reply_text(text, reply_markup=InlineKeyboardMarkup(keyboard))


async def callback_build_infra(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    infra_type = query.data.replace("build_", "")
    template = INFRASTRUCTURE_COSTS.get(infra_type)
    if not template:
        return

    attr_map = {"railway": "railway_level", "port": "port_level", "airport": "airport_level",
                "road": "road_level", "power_grid": "power_grid_level", "internet_net": "internet_infrastructure"}
    attr_name = attr_map.get(infra_type, f"{infra_type}_level")

    country = get_country_by_player(query.from_user.id)
    if not country:
        return
    lang = get_lang(query.from_user.id)

    # Check resource requirements
    req = BUILD_RESOURCE_COSTS.get(infra_type, {})
    has_res, missing = check_resources(country["id"], req)
    if not has_res:
        missing_text = ", ".join(f"{k}: {v:,.0f}" for k, v in missing.items())
        await query.edit_message_text(f"❌ Not enough resources!\n\nMissing: {missing_text}\n\n"
                                     f"Use the Resources menu to buy what you need.")
        return

    if country["money"] < template["base_cost"]:
        await query.edit_message_text(t("insufficient_funds", lang, need=template["base_cost"], have=country["money"]))
        return

    # Deduct resources
    deduct_resources(country["id"], req)

    current = country.get(attr_name, 1)
    create_construction_project(country["id"], "infrastructure",
                               f"{infra_type.replace('_', ' ').title()} Level {current + 1}",
                               template["base_cost"], template["build_turns"], attr_name)
    execute("UPDATE countries SET money = money - ? WHERE id = ?", (template["base_cost"], country["id"]))
    await query.edit_message_text(f"🏗️ {infra_type.replace('_', ' ').title()} - {template['build_turns']} turns")


async def callback_build_factory(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    keyboard = [
        [InlineKeyboardButton("Basic Factory - $20M", callback_data="factory_build_basic_factory")],
        [InlineKeyboardButton("Advanced Factory - $50M", callback_data="factory_build_advanced_factory")],
        [InlineKeyboardButton("Heavy Factory - $100M", callback_data="factory_build_heavy_factory")],
    ]
    await query.edit_message_text("🏭 Select factory:", reply_markup=InlineKeyboardMarkup(keyboard))


async def callback_factory_build(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    factory_type = query.data.replace("factory_build_", "")
    templates = {"basic_factory": {"cost": 20_000_000, "emp": 2000, "res": {"iron": 300, "coal": 150}},
                 "advanced_factory": {"cost": 50_000_000, "emp": 5000, "res": {"iron": 800, "coal": 400}},
                 "heavy_factory": {"cost": 100_000_000, "emp": 10000, "res": {"iron": 1500, "coal": 800, "rare_minerals": 100}}}
    t = templates.get(factory_type)
    if not t:
        return
    country = get_country_by_player(query.from_user.id)
    if not country:
        return
    lang = get_lang(query.from_user.id)

    # Check resource requirements
    has_res, missing = check_resources(country["id"], t["res"])
    if not has_res:
        missing_text = ", ".join(f"{k}: {v:,.0f}" for k, v in missing.items())
        await query.edit_message_text(f"❌ Not enough resources!\n\nMissing: {missing_text}\n\n"
                                     f"Use the Resources menu to buy what you need.")
        return

    if country["money"] < t["cost"]:
        await query.edit_message_text(t("insufficient_funds", lang, need=t["cost"], have=country["money"]))
        return

    # Deduct resources
    deduct_resources(country["id"], t["res"])

    create_construction_project(country["id"], "company", factory_type.replace('_', ' ').title(),
                               t["cost"], 8, json.dumps({"company_type": "manufacturing", "category": "industrial",
                                                         "value": t["cost"], "employees": t["emp"], "factories": 3}))
    execute("UPDATE countries SET money = money - ? WHERE id = ?", (t["cost"], country["id"]))
    await query.edit_message_text(f"🏭 Factory construction started - 8 turns")


# ───────────────────────── ESPIONAGE ─────────────────────────

async def cmd_espionage(update: Update, context: ContextTypes.DEFAULT_TYPE):
    player = ensure_player(update)
    tid = player["telegram_id"]
    country = get_country_by_player(tid)
    if not country:
        await update.message.reply_text(tr("no_country_yet", tid))
        return

    # Check if player has espionage tech
    has_espionage = query_one("SELECT is_researched FROM country_technologies WHERE country_id = ? AND tech_name = 'espionage_tech'",
                             (country["id"],))
    if not has_espionage or not has_espionage["is_researched"]:
        await update.message.reply_text(t("no_espionage_tech", player["telegram_id"]))
        return

    active = get_active_espionage(country["id"])
    text = t("espionage_title", player["telegram_id"], name=country["name"]) + "\n\n"

    if active:
        text += "Active Missions:\n"
        for m in active:
            text += f"  • {m['mission_type'].replace('_',' ').title()} vs {m['target_name']} (Turns left: {m['end_turn'] - country['turn_number']})\n"
        text += "\n"

    keyboard = []
    for mtype, data in ESPIONAGE_MISSIONS.items():
        keyboard.append([InlineKeyboardButton(
            f"{mtype.replace('_', ' ').title()} - ${data['cost']/1e6:.0f}M",
            callback_data=f"espionage_select_{mtype}"
        )])
    await update.message.reply_text(text, reply_markup=InlineKeyboardMarkup(keyboard))


async def callback_espionage_select(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    mission_type = query.data.replace("espionage_select_", "")
    context.user_data["espionage_mission"] = mission_type

    country = get_country_by_player(query.from_user.id)
    targets = query_all("SELECT id, name FROM countries WHERE id != ? AND is_alive = 1", (country["id"],))
    keyboard = []
    for t in targets[:10]:
        keyboard.append([InlineKeyboardButton(f"🎯 {t['name']}", callback_data=f"espionage_target_{t['id']}")])
    await query.edit_message_text(t("espionage_select_target", get_lang(query.from_user.id)), reply_markup=InlineKeyboardMarkup(keyboard))


async def callback_espionage_target(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    target_id = int(query.data.replace("espionage_target_", ""))
    mission_type = context.user_data.get("espionage_mission", "gather_intel")
    template = ESPIONAGE_MISSIONS.get(mission_type, {})

    source = get_country_by_player(query.from_user.id)
    if not source:
        return
    if source["money"] < template.get("cost", 0):
        await query.edit_message_text(t("espionage_insufficient", get_lang(query.from_user.id)))
        return

    execute("UPDATE countries SET money = money - ? WHERE id = ?", (template["cost"], source["id"]))
    create_espionage_mission(source["id"], target_id, mission_type,
                           source["turn_number"], source["turn_number"] + template.get("duration", 5))

    target = get_country_by_id(target_id)
    await query.edit_message_text(t("espionage_launched", get_lang(query.from_user.id),
                                    mission=mission_type.replace('_',' ').title(), target=target['name']))


# ───────────────────────── BLACK MARKET ─────────────────────────

async def cmd_black_market(update: Update, context: ContextTypes.DEFAULT_TYPE):
    player = ensure_player(update)
    tid = player["telegram_id"]
    country = get_country_by_player(tid)
    if not country:
        await update.message.reply_text(tr("no_country_yet", tid))
        return

    # Black market requires low corruption awareness
    count = get_black_market_count(country["id"])
    text = t("blackmarket_title", player["telegram_id"]) + f"\n\nTransactions: {count}\n\n"

    keyboard = []
    for item, data in BLACK_MARKET_ITEMS.items():
        keyboard.append([InlineKeyboardButton(
            f"{item.replace('_', ' ').title()} - ${data['buy_price']/1e6:.0f}M",
            callback_data=f"blackmarket_buy_{item}"
        )])
    await update.message.reply_text(text, reply_markup=InlineKeyboardMarkup(keyboard))


async def callback_blackmarket_buy(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    item_type = query.data.replace("blackmarket_buy_", "")
    template = BLACK_MARKET_ITEMS.get(item_type, {})

    country = get_country_by_player(query.from_user.id)
    if not country:
        return
    if country["money"] < template.get("buy_price", 0):
        await query.edit_message_text(t("insufficient_funds", get_lang(query.from_user.id),
                                        need=template["buy_price"], have=country["money"]))
        return

    risk = template.get("risk", 0.1)
    count = get_black_market_count(country["id"])
    # Risk increases with usage
    actual_risk = min(0.5, risk + count * 0.01)
    was_caught = random.random() < actual_risk

    execute("UPDATE countries SET money = money - ? WHERE id = ?",
            (template["buy_price"], country["id"]))
    add_black_market_transaction(country["id"], item_type, template["buy_price"],
                                country["turn_number"], was_caught)

    if was_caught:
        execute("UPDATE countries SET corruption = MIN(0.5, corruption + 0.03), happiness = MAX(0, happiness - 10) WHERE id = ?",
                (country["id"],))
        await query.edit_message_text(t("blackmarket_caught", get_lang(query.from_user.id)))
    else:
        # Apply benefits
        if "military_bonus" in template:
            execute("UPDATE countries SET military_power = military_power * (1 + ?) WHERE id = ?",
                    (template["military_bonus"], country["id"]))
        if "resource_bonus" in template:
            execute("UPDATE country_resources SET amount = amount + ? WHERE country_id = ? AND resource_type = 'oil'",
                    (template["resource_bonus"], country["id"]))
        if "money_bonus" in template:
            execute("UPDATE countries SET money = money + ? WHERE id = ?",
                    (template["money_bonus"], country["id"]))
        if "tech_bonus" in template:
            execute("UPDATE countries SET technology_level = technology_level + ? WHERE id = ?",
                    (template["tech_bonus"], country["id"]))
        if "corruption_increase" in template:
            execute("UPDATE countries SET corruption = MIN(0.5, corruption + ?) WHERE id = ?",
                    (template["corruption_increase"], country["id"]))
        await query.edit_message_text(t("blackmarket_success", get_lang(query.from_user.id),
                                        item=item_type.replace('_',' ').title()))


# ───────────────────────── STATISTICS ─────────────────────────

async def cmd_statistics(update: Update, context: ContextTypes.DEFAULT_TYPE):
    state = get_game_state()
    text = f"📊 Global Statistics\n{'='*40}\n\n"
    if state:
        season = SEASONS.get(state["current_season"], {}).get("name", "Spring")
        text += f"Turn: {state['current_turn']}\nSeason: {season}\n"
        text += f"Global Inflation: {state['global_inflation']*100:.1f}%\n"
        text += f"Oil Price: ${state['global_oil_price']:,.0f}\n"
        if state["active_world_event"]:
            text += f"🌍 Event: {state['active_world_event'].replace('_',' ').title()} ({state['world_event_turns_left']} turns)\n"
        text += "\n"

    gdp_top = get_top_countries_by_gdp(5)
    text += "🏆 Top GDP:\n"
    for i, c in enumerate(gdp_top, 1):
        text += f"{i}. {c['name']}: ${c['gdp']:,.0f}\n"

    mil_top = get_top_countries_by_military(5)
    text += "\n🎖️ Top Military:\n"
    for i, c in enumerate(mil_top, 1):
        text += f"{i}. {c['name']}: {c['military_power']:,.0f}\n"

    await update.message.reply_text(text)


# ───────────────────────── EVENTS ─────────────────────────

async def cmd_events(update: Update, context: ContextTypes.DEFAULT_TYPE):
    player = ensure_player(update)
    country = get_country_by_player(player["telegram_id"])
    if not country:
        await update.message.reply_text(tr("no_country_yet", player["telegram_id"]))
        return

    events = get_country_events(country["id"])
    text = f"📜 Events - {country['name']}\n{'='*40}\n\n"
    if events:
        for e in events:
            text += f"• [{e['turn']}] {e['title']}\n  {e['description']}\n\n"
    else:
        text += t("no_events", player["telegram_id"])
    await update.message.reply_text(text)


# ───────────────────────── ACHIEVEMENTS ─────────────────────────

async def cmd_achievements(update: Update, context: ContextTypes.DEFAULT_TYPE):
    player = ensure_player(update)
    country = get_country_by_player(player["telegram_id"])
    if not country:
        await update.message.reply_text(tr("no_country_yet", player["telegram_id"]))
        return

    earned = get_country_achievements(country["id"])
    earned_keys = {a["achievement_key"] for a in earned}
    text = f"🏆 Achievements - {country['name']}\n{'='*40}\n\n"

    for key, data in ACHIEVEMENTS.items():
        check = "✅" if key in earned_keys else "❌"
        text += f"{check} {data['name']}\n   {data['description']}\n\n"

    await update.message.reply_text(text)


# ───────────────────────── TEXT MESSAGE HANDLER ─────────────────────────

async def cmd_tasks(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show current tasks: construction projects and research progress."""
    player = ensure_player(update)
    tid = player["telegram_id"]
    lang = player["language"]
    country = get_country_by_player(tid)
    if not country:
        await update.message.reply_text(tr("no_country_yet", tid))
        return

    # Get active construction projects
    projects = get_active_projects(country["id"])
    # Get researching technologies
    techs = query_all("""
        SELECT * FROM country_technologies
        WHERE country_id = ? AND is_researched = 0 AND research_progress > 0
    """, (country["id"],))

    text = f"📋 Active Tasks — {country['name']}\n{'='*40}\n\n"

    has_tasks = False

    if projects:
        text += "🏗️ CONSTRUCTION PROJECTS:\n"
        for p in projects:
            progress_pct = ((p["total_cost"] - p["paid_so_far"]) / max(1, p["total_cost"])) * 100
            text += f"  • {p['project_name']}\n"
            text += f"    Turns left: {p['turns_remaining']} | Cost: ${p['total_cost']:,.0f}\n"
            text += f"    Progress: {100 - progress_pct:.0f}%\n\n"
            has_tasks = True

    if techs:
        text += "🔬 RESEARCH IN PROGRESS:\n"
        for t in techs:
            progress = (t["research_progress"] / t["research_required"]) * 100
            remaining_pct = 100 - progress
            text += f"  • {t['tech_name'].replace('_', ' ').title()}\n"
            text += f"    Progress: {progress:.0f}%\n"
            text += f"    Research left: {remaining_pct:.0f}%\n\n"
            has_tasks = True

    if not has_tasks:
        text += "No active tasks.\n\n"
        text += "Start building companies, infrastructure, or research technologies!"

    await update.message.reply_text(text)


async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text

    # Handle language button
    if text in ("🌐 Language / زبان",):
        await cmd_language(update, context)
        return

    # Handle tasks button
    if text in ("📋 Tasks / وظایف",):
        await cmd_tasks(update, context)
        return

    menu_commands = {}
    for lang_code in LANGUAGES.keys():
        menu_commands[t("menu_government", lang_code)] = cmd_government
        menu_commands[t("menu_economy", lang_code)] = cmd_economy
        menu_commands[t("menu_companies", lang_code)] = cmd_companies
        menu_commands[t("menu_resources", lang_code)] = cmd_resources
        menu_commands[t("menu_military", lang_code)] = cmd_military
        menu_commands[t("menu_transport", lang_code)] = cmd_transport
        menu_commands[t("menu_technology", lang_code)] = cmd_technology
        menu_commands[t("menu_diplomacy", lang_code)] = cmd_diplomacy
        menu_commands[t("menu_war", lang_code)] = cmd_war
        menu_commands[t("menu_statistics", lang_code)] = cmd_statistics
        menu_commands[t("menu_stock", lang_code)] = cmd_stock
        menu_commands[t("menu_construction", lang_code)] = cmd_construction
        menu_commands[t("menu_country_status", lang_code)] = cmd_country_status
        menu_commands[t("menu_events", lang_code)] = cmd_events

    handler = menu_commands.get(text)
    if handler:
        await handler(update, context)
    else:
        player = ensure_player(update)
        await update.message.reply_text(tr("unknown_command", player["telegram_id"]))


# ───────────────────────── GOVERNMENT ─────────────────────────

async def cmd_government(update: Update, context: ContextTypes.DEFAULT_TYPE):
    player = ensure_player(update)
    country = get_country_by_player(player["telegram_id"])
    if not country:
        await update.message.reply_text(tr("no_country_yet", player["telegram_id"]))
        return

    gov = GOVERNMENT_TYPES.get(country["government_type"], {})
    text = (
        f"🏛️ Government of {country['name']}\n{'='*40}\n\n"
        f"Type: {country['government_type'].replace('_', ' ').title()}\n"
        f"Stability: {country['stability']*100:.0f}%\n"
        f"Approval: {country['approval_rating']:.0f}%\n"
        f"Corruption: {country['corruption']*100:.1f}%\n\n"
        f"Gov Stats:\n"
        f"  Happiness Bonus: {gov.get('happiness_bonus', 0):+d}\n"
        f"  Tax Efficiency: {gov.get('tax_efficiency', 0)*100:.0f}%\n"
        f"  Mobilization: {gov.get('mobilization_speed', 0)*100:.0f}%\n\n"
        f"Current Policies:\n"
        f"  Tax Rate: {country['tax_rate']*100:.0f}%\n"
        f"  Interest Rate: {country['central_bank_rate']*100:.1f}%\n"
        f"  Election in: {max(0, country['election_turn'] - country['turn_number'])} turns\n"
    )
    await update.message.reply_text(text)


# ───────────────────────── REGISTER HANDLERS ─────────────────────────

async def callback_noop(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.callback_query.answer()


def register_handlers(app):
    """Register all handlers."""
    # Commands
    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("help", cmd_start))
    app.add_handler(CommandHandler("language", cmd_language))
    app.add_handler(CommandHandler("lang", cmd_language))
    app.add_handler(CommandHandler("create_country", cmd_create_country))
    app.add_handler(CommandHandler("country_status", cmd_country_status))
    app.add_handler(CommandHandler("economy", cmd_economy))
    app.add_handler(CommandHandler("resources", cmd_resources))
    app.add_handler(CommandHandler("companies", cmd_companies))
    app.add_handler(CommandHandler("create_company", cmd_create_company))
    app.add_handler(CommandHandler("military", cmd_military))
    app.add_handler(CommandHandler("technology", cmd_technology))
    app.add_handler(CommandHandler("diplomacy", cmd_diplomacy))
    app.add_handler(CommandHandler("war", cmd_war))
    app.add_handler(CommandHandler("stock", cmd_stock))
    app.add_handler(CommandHandler("construction", cmd_construction))
    app.add_handler(CommandHandler("statistics", cmd_statistics))
    app.add_handler(CommandHandler("events", cmd_events))
    app.add_handler(CommandHandler("espionage", cmd_espionage))
    app.add_handler(CommandHandler("black_market", cmd_black_market))
    app.add_handler(CommandHandler("achievements", cmd_achievements))
    app.add_handler(CommandHandler("tasks", cmd_tasks))

    # Callbacks
    app.add_handler(CallbackQueryHandler(callback_set_language, pattern=r"^set_lang_"))
    app.add_handler(CallbackQueryHandler(callback_gov_type, pattern=r"^gov_"))
    app.add_handler(CallbackQueryHandler(callback_country_page, pattern=r"^country_page_(next|prev)$"))
    app.add_handler(CallbackQueryHandler(callback_country_name, pattern=r"^country_"))
    app.add_handler(CallbackQueryHandler(callback_noop, pattern=r"^noop$"))
    app.add_handler(CallbackQueryHandler(callback_print_money, pattern=r"^eco_print$"))
    app.add_handler(CallbackQueryHandler(callback_set_tax, pattern=r"^eco_tax$"))
    app.add_handler(CallbackQueryHandler(callback_tax_set, pattern=r"^tax_set_"))
    app.add_handler(CallbackQueryHandler(callback_set_interest, pattern=r"^eco_interest$"))
    app.add_handler(CallbackQueryHandler(callback_interest_set, pattern=r"^int_set_"))
    app.add_handler(CallbackQueryHandler(callback_loan_take, pattern=r"^loan_take_"))
    app.add_handler(CallbackQueryHandler(callback_loan, pattern=r"^eco_loan$"))
    app.add_handler(CallbackQueryHandler(callback_oil_reserve, pattern=r"^eco_oil_reserve$"))
    app.add_handler(CallbackQueryHandler(callback_food_reserve, pattern=r"^eco_food_reserve$"))
    app.add_handler(CallbackQueryHandler(callback_res_trade, pattern=r"^res_trade_"))
    app.add_handler(CallbackQueryHandler(callback_res_buy, pattern=r"^res_buy_"))
    app.add_handler(CallbackQueryHandler(callback_res_sell, pattern=r"^res_sell_"))
    app.add_handler(CallbackQueryHandler(callback_res_refresh, pattern=r"^res_refresh$"))
    app.add_handler(CallbackQueryHandler(callback_build_company, pattern=r"^build_company_"))
    app.add_handler(CallbackQueryHandler(callback_create_company_menu, pattern=r"^create_company_menu$"))
    app.add_handler(CallbackQueryHandler(callback_company_manage, pattern=r"^company_manage_"))
    app.add_handler(CallbackQueryHandler(callback_upgrade_factory, pattern=r"^company_upgrade_factory_"))
    app.add_handler(CallbackQueryHandler(callback_upgrade_capacity, pattern=r"^company_upgrade_capacity_"))
    app.add_handler(CallbackQueryHandler(callback_company_invest_amount, pattern=r"^company_invest_\d+_"))
    app.add_handler(CallbackQueryHandler(callback_company_invest, pattern=r"^company_invest_"))
    app.add_handler(CallbackQueryHandler(callback_company_hire, pattern=r"^company_hire_"))
    app.add_handler(CallbackQueryHandler(callback_company_fire, pattern=r"^company_fire_"))
    app.add_handler(CallbackQueryHandler(callback_company_research, pattern=r"^company_research_"))
    app.add_handler(CallbackQueryHandler(callback_company_spec_menu, pattern=r"^company_spec_menu_"))
    app.add_handler(CallbackQueryHandler(callback_company_spec, pattern=r"^company_spec_"))
    app.add_handler(CallbackQueryHandler(callback_company_price, pattern=r"^company_price_"))
    app.add_handler(CallbackQueryHandler(callback_company_price_set, pattern=r"^company_price_set_"))
    app.add_handler(CallbackQueryHandler(callback_company_export, pattern=r"^company_export_"))
    app.add_handler(CallbackQueryHandler(callback_company_sell, pattern=r"^company_sell_"))
    app.add_handler(CallbackQueryHandler(callback_company_nationalize, pattern=r"^company_nationalize_"))
    app.add_handler(CallbackQueryHandler(callback_company_subsidy, pattern=r"^company_subsidy_"))
    app.add_handler(CallbackQueryHandler(callback_buy_units, pattern=r"^mil_buy$"))
    app.add_handler(CallbackQueryHandler(callback_buy_unit, pattern=r"^buy_unit_"))
    app.add_handler(CallbackQueryHandler(callback_start_research, pattern=r"^tech_start_"))
    app.add_handler(CallbackQueryHandler(callback_tech_view, pattern=r"^tech_view_"))
    app.add_handler(CallbackQueryHandler(callback_diplo_view, pattern=r"^diplo_view_"))
    app.add_handler(CallbackQueryHandler(callback_sanction, pattern=r"^sanction_"))
    app.add_handler(CallbackQueryHandler(callback_propose_trade, pattern=r"^propose_trade_"))
    app.add_handler(CallbackQueryHandler(callback_war_confirm, pattern=r"^war_confirm_"))
    app.add_handler(CallbackQueryHandler(callback_declare_war, pattern=r"^war_declare$"))
    app.add_handler(CallbackQueryHandler(callback_buy_transport, pattern=r"^buy_transport_"))
    app.add_handler(CallbackQueryHandler(callback_transport_buy, pattern=r"^transport_buy$"))
    app.add_handler(CallbackQueryHandler(callback_factory_build, pattern=r"^factory_build_"))
    app.add_handler(CallbackQueryHandler(callback_build_factory, pattern=r"^build_factory_menu$"))
    app.add_handler(CallbackQueryHandler(callback_build_infra, pattern=r"^build_(railway|port|airport|road|power_grid|internet_net)$"))
    app.add_handler(CallbackQueryHandler(callback_espionage_select, pattern=r"^espionage_select_"))
    app.add_handler(CallbackQueryHandler(callback_espionage_target, pattern=r"^espionage_target_"))
    app.add_handler(CallbackQueryHandler(callback_blackmarket_buy, pattern=r"^blackmarket_buy_"))

    # Text
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))
