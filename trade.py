"""
International Trading System for World War Economy Simulator.
Trade agreements, negotiations, contracts, tariffs, logistics.
"""

import json
import random
from database import (
    query_all, query_one, execute, get_game_state,
    get_country_by_id, get_country_resources, update_resource,
    create_game_event, get_diplomatic_relation, update_diplomatic_relation
)
from market import MARKET_RESOURCES, RESOURCE_NAMES_MARKET


# ───────────────────── TRADE AGREEMENTS ─────────────────────

def create_trade_agreement(seller_id: int, buyer_id: int, resource: str,
                           quantity: float, price_per_unit: float,
                           duration: int, payment_type: str = "monthly",
                           turn: int = 0) -> int:
    """Create a new trade agreement."""
    with __import__("database").get_db() as conn:
        cursor = conn.execute("""
            INSERT INTO trade_agreements
            (country1_id, country2_id, resource_type, price_per_unit, amount_per_tick,
             is_active, created_turn)
            VALUES (?, ?, ?, ?, ?, 1, ?)
        """, (seller_id, buyer_id, resource, price_per_unit, quantity, turn))
        return cursor.lastrowid


def execute_trade(agreement_id: int, turn: int) -> dict:
    """
    Execute a single trade tick for an agreement.
    Returns dict with results.
    """
    agreement = query_one("SELECT * FROM trade_agreements WHERE id = ?", (agreement_id,))
    if not agreement or not agreement["is_active"]:
        return {"success": False, "reason": "agreement_inactive"}

    seller = get_country_by_id(agreement["country1_id"])
    buyer = get_country_by_id(agreement["country2_id"])

    if not seller or not buyer:
        return {"success": False, "reason": "country_not_found"}

    resource = agreement["resource_type"]
    quantity = agreement["amount_per_tick"]
    price = agreement["price_per_unit"]
    total_cost = quantity * price

    # Check if seller has enough resources
    seller_res = query_one(
        "SELECT amount FROM country_resources WHERE country_id = ? AND resource_type = ?",
        (seller["id"], resource)
    )
    if not seller_res or seller_res["amount"] < quantity:
        return {"success": False, "reason": "insufficient_supply",
                "seller": seller["name"], "resource": resource}

    # Check if buyer has enough money
    if buyer["money"] < total_cost:
        return {"success": False, "reason": "insufficient_funds",
                "buyer": buyer["name"], "cost": total_cost}

    # Check sanctions - if either party is sanctioned by the other, trade blocked
    sanction = query_one("""
        SELECT id FROM sanctions
        WHERE ((source_country_id = ? AND target_country_id = ?) OR
               (source_country_id = ? AND target_country_id = ?))
        AND is_active = 1
    """, (seller["id"], buyer["id"], buyer["id"], seller["id"]))
    if sanction:
        return {"success": False, "reason": "sanctioned",
                "seller": seller["name"], "buyer": buyer["name"]}

    # Check for war between parties
    war = query_one("""
        SELECT id FROM wars
        WHERE ((attacker_id = ? AND defender_id = ?) OR
               (attacker_id = ? AND defender_id = ?))
        AND is_active = 1
    """, (seller["id"], buyer["id"], buyer["id"], seller["id"]))
    if war:
        return {"success": False, "reason": "at_war",
                "seller": seller["name"], "buyer": buyer["name"]}

    # Calculate tariffs (5% base)
    tariff = total_cost * 0.05
    seller_receives = total_cost - tariff

    # Execute trade
    execute("UPDATE countries SET money = money + ? WHERE id = ?", (seller_receives, seller["id"]))
    execute("UPDATE countries SET money = money - ? WHERE id = ?", (total_cost, buyer["id"]))
    execute("UPDATE country_resources SET amount = amount - ? WHERE country_id = ? AND resource_type = ?",
            (quantity, seller["id"], resource))
    execute("UPDATE country_resources SET amount = amount + ? WHERE country_id = ? AND resource_type = ?",
            (quantity, buyer["id"], resource))

    # Improve diplomatic relations
    rel = query_one("""
        SELECT relation_score FROM diplomatic_relations
        WHERE (country1_id = ? AND country2_id = ?) OR (country1_id = ? AND country2_id = ?)
    """, (seller["id"], buyer["id"], buyer["id"], seller["id"]))
    if rel:
        new_score = min(100, rel["relation_score"] + 2)
        update_diplomatic_relation(seller["id"], buyer["id"], new_score, turn)
    else:
        update_diplomatic_relation(seller["id"], buyer["id"], 10, turn)

    return {"success": True, "seller": seller["name"], "buyer": buyer["name"],
            "resource": resource, "quantity": quantity, "total": total_cost,
            "tariff": tariff}


def process_all_trades(turn: int):
    """Process all active trade agreements for this turn."""
    agreements = query_all("SELECT id FROM trade_agreements WHERE is_active = 1")
    results = []

    for agr in agreements:
        result = execute_trade(agr["id"], turn)
        if not result["success"]:
            # Create event for failed trade
            reason = result.get("reason", "unknown")
            if reason == "sanctioned":
                create_game_event(0, "trade_blocked",
                    "Trade Blocked by Sanctions",
                    f"Trade between {result.get('seller')} and {result.get('buyer')} blocked by sanctions.",
                    turn)
            elif reason == "at_war":
                create_game_event(0, "trade_blocked",
                    "Trade Blocked by War",
                    f"Trade between {result.get('seller')} and {result.get('buyer')} blocked - countries at war.",
                    turn)
        results.append(result)

    return results


# ───────────────────── TRADE NEGOTIATIONS ─────────────────────

def create_trade_offer(sender_id: int, receiver_id: int, offer_data: dict, turn: int) -> int:
    """Create a trade offer (pending acceptance)."""
    with __import__("database").get_db() as conn:
        cursor = conn.execute("""
            INSERT INTO trade_agreements
            (country1_id, country2_id, resource_type, price_per_unit, amount_per_tick,
             is_active, created_turn)
            VALUES (?, ?, ?, ?, ?, 0, ?)
        """, (sender_id, receiver_id, offer_data["resource"],
              offer_data["price"], offer_data["quantity"], turn))
        return cursor.lastrowid


def accept_trade_offer(offer_id: int, turn: int) -> bool:
    """Accept a trade offer, making it active."""
    offer = query_one("SELECT * FROM trade_agreements WHERE id = ? AND is_active = 0", (offer_id,))
    if not offer:
        return False
    execute("UPDATE trade_agreements SET is_active = 1 WHERE id = ?", (offer_id,))

    create_game_event(offer["country1_id"], "trade_accepted",
        "Trade Agreement Accepted",
        f"Trade agreement accepted with country #{offer['country2_id']}", turn)
    create_game_event(offer["country2_id"], "trade_accepted",
        "Trade Agreement Accepted",
        f"Trade agreement accepted with country #{offer['country1_id']}", turn)
    return True


def reject_trade_offer(offer_id: int):
    """Reject and delete a trade offer."""
    execute("DELETE FROM trade_agreements WHERE id = ? AND is_active = 0", (offer_id,))


def cancel_trade_agreement(agreement_id: int, turn: int) -> bool:
    """Cancel an active trade agreement."""
    agr = query_one("SELECT * FROM trade_agreements WHERE id = ? AND is_active = 1", (agreement_id,))
    if not agr:
        return False
    execute("UPDATE trade_agreements SET is_active = 0 WHERE id = ?", (agreement_id,))

    create_game_event(agr["country1_id"], "trade_cancelled",
        "Trade Agreement Cancelled",
        f"Trade agreement cancelled with country #{agr['country2_id']}", turn)
    return True


# ───────────────────── TRADE RISKS ─────────────────────

def check_trade_risks(turn: int):
    """Check for trade risks each tick: piracy, blockades, etc."""
    active_trades = query_all("""
        SELECT t.*, c1.name as seller_name, c2.name as buyer_name
        FROM trade_agreements t
        JOIN countries c1 ON t.country1_id = c1.id
        JOIN countries c2 ON t.country2_id = c2.id
        WHERE t.is_active = 1
    """)

    for trade in active_trades:
        # Pirate attack chance (2% per trade route)
        if random.random() < 0.02:
            lost_quantity = trade["amount_per_tick"] * random.uniform(0.1, 0.5)
            execute("""
                UPDATE trade_agreements SET amount_per_tick = MAX(1, amount_per_tick - ?)
                WHERE id = ?
            """, (lost_quantity, trade["id"]))
            create_game_event(trade["country1_id"], "piracy",
                "Pirate Attack!",
                f"Pirates attacked trade route from {trade['seller_name']} to {trade['buyer_name']}! "
                f"Lost {lost_quantity:,.0f} units.", turn)

        # Contract violation chance (1%)
        if random.random() < 0.01:
            execute("UPDATE trade_agreements SET is_active = 0 WHERE id = ?", (trade["id"],))
            create_game_event(trade["country1_id"], "contract_violation",
                "Contract Violation",
                f"Trade contract with {trade['buyer_name']} was violated and terminated.", turn)


# ───────────────────── TARIFFS ─────────────────────

def calculate_tariff(seller_id: int, buyer_id: int) -> float:
    """Calculate tariff rate between two countries."""
    rel = query_one("""
        SELECT relation_score FROM diplomatic_relations
        WHERE (country1_id = ? AND country2_id = ?) OR (country1_id = ? AND country2_id = ?)
    """, (seller_id, buyer_id, buyer_id, seller_id))

    base_tariff = 0.05  # 5% base
    if rel:
        # Better relations = lower tariffs
        if rel["relation_score"] > 50:
            base_tariff *= 0.5  # 2.5%
        elif rel["relation_score"] > 0:
            base_tariff *= 0.8  # 4%
        elif rel["relation_score"] < -50:
            base_tariff *= 3.0  # 15% - hostile tariffs

    return base_tariff


# ───────────────────── TRADE STATS ─────────────────────

def get_country_trade_balance(country_id: int) -> dict:
    """Get trade balance for a country."""
    imports_cost = 0
    exports_income = 0

    # As seller (exports)
    seller_trades = query_all("""
        SELECT SUM(amount_per_tick * price_per_unit) as total
        FROM trade_agreements WHERE country1_id = ? AND is_active = 1
    """, (country_id,))
    if seller_trades and seller_trades[0]["total"]:
        exports_income = seller_trades[0]["total"]

    # As buyer (imports)
    buyer_trades = query_all("""
        SELECT SUM(amount_per_tick * price_per_unit) as total
        FROM trade_agreements WHERE country2_id = ? AND is_active = 1
    """, (country_id,))
    if buyer_trades and buyer_trades[0]["total"]:
        imports_cost = buyer_trades[0]["total"]

    return {
        "exports": exports_income,
        "imports": imports_cost,
        "balance": exports_income - imports_cost,
        "trade_volume": exports_income + imports_cost
    }
