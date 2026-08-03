"""
World News System for World War Economy Simulator.
Sends official news messages to the group chat about important events.
"""

import asyncio
from datetime import datetime


# Group chat ID for news broadcasts
NEWS_GROUP_ID = 4412532431

# Store bot reference for sending messages
_bot = None


def set_bot(bot):
    """Set the bot reference for sending messages."""
    global _bot
    _bot = bot


async def send_news(title: str, content: str, priority: str = "normal"):
    """
    Send a news broadcast to the group chat.
    priority: "breaking", "urgent", "normal"
    """
    if not _bot:
        return

    try:
        # Format the message
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M")

        if priority == "breaking":
            header = "🔴 BREAKING NEWS"
            divider = "══════════════════════"
        elif priority == "urgent":
            header = "🟠 URGENT REPORT"
            divider = "────────────────────"
        else:
            header = "📰 OFFICIAL BULLETIN"
            divider = "────────────────────"

        message = (
            f"{header}\n"
            f"{divider}\n"
            f"📡 {title}\n"
            f"{divider}\n\n"
            f"{content}\n\n"
            f"{divider}\n"
            f"🕐 {timestamp} UTC\n"
            f"📡 World News Service"
        )

        await _bot.send_message(chat_id=NEWS_GROUP_ID, text=message)

    except Exception as e:
        print(f"Failed to send news: {e}")


# ───────────────────── NEWS FORMATTERS ─────────────────────

async def news_war_declared(attacker_name: str, defender_name: str):
    """News: War declared between two countries."""
    await send_news(
        "WAR DECLARED",
        f"⚠️ {attacker_name} has officially declared war on {defender_name}.\n\n"
        f"The international community watches with concern as tensions escalate "
        f"between these two nations. Military forces have been mobilized on both sides.\n\n"
        f"📊 {attacker_name} and {defender_name} are now in a state of armed conflict. "
        f"All trade agreements between the two nations have been suspended.",
        priority="breaking"
    )


async def news_war_ended(winner_name: str, loser_name: str, war_name: str):
    """News: War ended."""
    await send_news(
        "WAR ENDED — PEACE RESTORED",
        f"🕊️ The conflict known as '{war_name}' has concluded.\n\n"
        f"🏆 {winner_name} has emerged victorious over {loser_name}.\n\n"
        f"Both nations have agreed to a ceasefire. The international community "
        f"calls for reconstruction and reconciliation. Trade and diplomatic "
        f"relations are expected to gradually normalize.",
        priority="breaking"
    )


async def news_sanction(source: str, target: str, sanction_type: str):
    """News: Sanctions imposed."""
    type_desc = {
        "trade": "trade restrictions",
        "financial": "financial sanctions",
        "full": "comprehensive sanctions"
    }
    desc = type_desc.get(sanction_type, "sanctions")

    await send_news(
        "SANCTIONS IMPOSED",
        f"🚫 {source} has imposed {desc} against {target}.\n\n"
        f"The diplomatic relationship between these nations has deteriorated "
        f"significantly. Economic analysts predict disruptions to regional trade.",
        priority="urgent"
    )


async def news_trade_agreement(country1: str, country2: str, resource: str):
    """News: Trade agreement signed."""
    await send_news(
        "TRADE AGREEMENT SIGNED",
        f"🤝 {country1} and {country2} have signed a bilateral trade agreement.\n\n"
        f"The agreement covers {resource} trade between the two nations. "
        f"Economic experts anticipate positive effects on both economies. "
        f"This marks a strengthening of diplomatic ties.",
        priority="normal"
    )


async def news_nationalization(country: str, company: str):
    """News: Company nationalized."""
    await send_news(
        "COMPANY NATIONALIZED",
        f"🏛️ {country} has nationalized {company}.\n\n"
        f"The government has taken control of the private enterprise as part of "
        f"its economic policy. Market analysts are monitoring the situation for "
        f"potential impacts on foreign investment.",
        priority="normal"
    )


async def news_disaster(country: str, disaster_type: str, description: str):
    """News: Natural disaster."""
    await send_news(
        f"NATURAL DISASTER — {disaster_type.upper()}",
        f"🌍 A {disaster_type} has struck {country}.\n\n"
        f"{description}\n\n"
        f"International aid organizations are monitoring the situation. "
        f"The humanitarian impact is being assessed.",
        priority="urgent"
    )


async def news_economic_crisis(country: str):
    """News: Economic crisis."""
    await send_news(
        "ECONOMIC CRISIS",
        f"📉 {country} is facing a severe economic crisis.\n\n"
        f"The nation's economy is in freefall with rising inflation, soaring debt, "
        f"and declining production. International financial institutions are "
        f"watching closely as the situation develops.",
        priority="urgent"
    )


async def news_world_event(event_name: str, description: str):
    """News: Global event."""
    await send_news(
        f"WORLD EVENT — {event_name.upper()}",
        f"🌐 {description}\n\n"
        f"This global development is affecting nations worldwide. "
        f"Economic and political implications are being analyzed.",
        priority="urgent"
    )


async def news_intelligence_caught(spy_country: str, target_country: str):
    """News: Spy operation discovered."""
    await send_news(
        "INTELLIGENCE BREACH",
        f"🕵️ {spy_country} has been caught conducting espionage operations in {target_country}.\n\n"
        f"Diplomatic tensions rise as {target_country} protests the violation of sovereignty. "
        f"The international community condemns the covert operation.",
        priority="urgent"
    )


async def news_milestone(country: str, milestone: str):
    """News: Country achieves milestone."""
    await send_news(
        "NATIONAL MILESTONE",
        f"🏆 {country} has achieved a significant milestone: {milestone}\n\n"
        f"This accomplishment strengthens {country}'s position in the international "
        f"community and demonstrates its growing capabilities.",
        priority="normal"
    )


async def news_peace_treaty(country1: str, country2: str, winner: str):
    """News: Peace treaty signed."""
    await send_news(
        "PEACE TREATY SIGNED",
        f"🕊️ A peace treaty has been signed between {country1} and {country2}.\n\n"
        f"🏆 {winner} emerged as the prevailing party. Both nations have agreed "
        f"to terms including reparations and trade normalization. "
        f"The international community welcomes the end of hostilities.",
        priority="breaking"
    )


async def news_sanctions_removed(source: str, target: str):
    """News: Sanctions removed."""
    await send_news(
        "SANCTIONS LIFTED",
        f"✅ {source} has lifted sanctions against {target}.\n\n"
        f"This diplomatic breakthrough signals improving relations between the "
        f"two nations. Trade and economic cooperation are expected to resume.",
        priority="normal"
    )
