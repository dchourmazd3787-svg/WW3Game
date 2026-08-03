"""
Advanced War System for World War Economy Simulator.
Logistics, supply lines, frontlines, battles, intelligence, war economy.
"""

import json
import random
import math
from database import (
    query_all, query_one, execute, get_game_state,
    get_country_by_id, get_country_resources,
    create_game_event, get_country_military, get_country_transport
)
from market import MARKET_RESOURCES
from news import send_news, news_war_ended

# ───────────────────── WAR PREPARATION ─────────────────────

WAR_SUPPLY_COSTS = {
    "soldier":          {"food": 1, "ammo": 0},
    "tank":             {"fuel": 50, "ammo": 10, "spare_parts": 5},
    "armored_vehicle":  {"fuel": 20, "ammo": 5, "spare_parts": 3},
    "apc":              {"fuel": 15, "ammo": 3, "spare_parts": 2},
    "artillery":        {"fuel": 0, "ammo": 30, "spare_parts": 5},
    "fighter":          {"fuel": 200, "ammo": 20, "spare_parts": 15},
    "bomber":           {"fuel": 400, "ammo": 50, "spare_parts": 25},
    "drone":            {"fuel": 10, "ammo": 5, "spare_parts": 2},
    "helicopter":       {"fuel": 60, "ammo": 10, "spare_parts": 5},
    "aircraft_carrier": {"fuel": 500, "ammo": 100, "spare_parts": 50},
    "destroyer":        {"fuel": 150, "ammo": 30, "spare_parts": 15},
    "frigate":          {"fuel": 100, "ammo": 20, "spare_parts": 10},
    "submarine":        {"fuel": 80, "ammo": 15, "spare_parts": 10},
    "warship":          {"fuel": 120, "ammo": 25, "spare_parts": 12},
    "ballistic_missile":{"fuel": 0, "ammo": 1, "spare_parts": 0},
    "cruise_missile":   {"fuel": 0, "ammo": 1, "spare_parts": 0},
    "icbm":             {"fuel": 0, "ammo": 1, "spare_parts": 0},
}

# ───────────────────── SUPPLY SYSTEM ─────────────────────

def calculate_war_supplies(country_id: int) -> dict:
    """Calculate military supply status for a country."""
    resources = {}
    for r in get_country_resources(country_id):
        resources[r["resource_type"]] = r["amount"]

    units = get_country_military(country_id)

    total_food_needed = 0
    total_fuel_needed = 0
    total_ammo_needed = 0
    total_parts_needed = 0

    for unit in units:
        if unit["count"] <= 0:
            continue
        template = WAR_SUPPLY_COSTS.get(unit["unit_type"], {})
        count = unit["count"]
        total_food_needed += template.get("food", 0) * count
        total_fuel_needed += template.get("fuel", 0) * count
        total_ammo_needed += template.get("ammo", 0) * count
        total_parts_needed += template.get("spare_parts", 0) * count

    food_available = resources.get("food", 0) + resources.get("iron", 0) * 0.1
    fuel_available = resources.get("oil", 0) + resources.get("natural_gas", 0) * 0.5
    ammo_available = resources.get("iron", 0) * 0.3 + resources.get("rare_minerals", 0) * 0.2
    parts_available = resources.get("iron", 0) * 0.2 + resources.get("rare_minerals", 0) * 0.1

    supply_status = {
        "food": {"needed": total_food_needed, "available": food_available,
                "ratio": food_available / max(1, total_food_needed)},
        "fuel": {"needed": total_fuel_needed, "available": fuel_available,
                "ratio": fuel_available / max(1, total_fuel_needed)},
        "ammo": {"needed": total_ammo_needed, "available": ammo_available,
                "ratio": ammo_available / max(1, total_ammo_needed)},
        "parts": {"needed": total_parts_needed, "available": parts_available,
                 "ratio": parts_available / max(1, total_parts_needed)},
    }

    # Overall supply efficiency (0.0 to 1.0)
    overall = min(1.0, sum(s["ratio"] for s in supply_status.values()) / 4)

    return {"supplies": supply_status, "efficiency": overall}


def consume_war_supplies(country_id: int, attacker: bool = True):
    """Consume war supplies for military operations."""
    resources = {}
    for r in get_country_resources(country_id):
        resources[r["resource_type"]] = r["amount"]

    units = get_country_military(country_id)
    for unit in units:
        if unit["count"] <= 0:
            continue
        template = WAR_SUPPLY_COSTS.get(unit["unit_type"], {})
        count = unit["count"]

        # Consume food
        food = template.get("food", 0) * count
        if "food" in resources:
            resources["food"] = max(0, resources["food"] - food)

        # Consume fuel (from oil and gas)
        fuel = template.get("fuel", 0) * count
        if "oil" in resources:
            oil_consumed = min(resources["oil"], fuel * 0.7)
            resources["oil"] -= oil_consumed
            fuel -= oil_consumed
        if "natural_gas" in resources and fuel > 0:
            gas_consumed = min(resources["natural_gas"], fuel * 0.5)
            resources["natural_gas"] -= gas_consumed

        # Consume ammo (from iron and rare minerals)
        ammo = template.get("ammo", 0) * count
        if "iron" in resources:
            iron_used = min(resources["iron"], ammo * 0.5)
            resources["iron"] -= iron_used

        # Consume spare parts
        parts = template.get("spare_parts", 0) * count
        if "iron" in resources:
            resources["iron"] = max(0, resources["iron"] - parts * 0.3)
        if "rare_minerals" in resources:
            resources["rare_minerals"] = max(0, resources["rare_minerals"] - parts * 0.1)

    # Update resources
    for res_type, amount in resources.items():
        execute("UPDATE country_resources SET amount = ? WHERE country_id = ? AND resource_type = ?",
                (max(0, amount), country_id, res_type))


# ───────────────────── BATTLE SYSTEM ─────────────────────

def calculate_combat_strength(country_id: int, supply_efficiency: float, defense: bool = False) -> float:
    """Calculate effective combat strength considering all factors."""
    country = get_country_by_id(country_id)
    if not country:
        return 0

    units = get_country_military(country_id)
    tech_level = country["technology_level"]
    stability = country["stability"]
    gdp = country["gdp"]

    # Base military power
    base_power = 0
    for unit in units:
        if unit["count"] <= 0:
            continue
        template = MILITARY_UNITS.get(unit["unit_type"], {}) if 'MILITARY_UNITS' in dir() else {}
        strength = template.get("strength", 1) if template else 1
        morale = unit.get("morale", 0.8)
        age_penalty = max(0.5, 1.0 - (unit.get("equipment_age", 0) * 0.01))
        base_power += strength * unit["count"] * morale * age_penalty

    # Technology bonus (up to +50%)
    tech_bonus = 1.0 + min(0.5, tech_level * 0.05)

    # Economy bonus (up to +30%)
    economy_bonus = 1.0 + min(0.3, gdp / 1e12)

    # Supply efficiency (0.5 to 1.0)
    supply_bonus = 0.5 + (supply_efficiency * 0.5)

    # Stability effect
    stability_bonus = 0.7 + (stability * 0.3)

    # Defense bonus (+20%)
    defense_bonus = 1.2 if defense else 1.0

    # Intelligence bonus (if we have intel on enemy)
    intel_bonus = 1.0

    total = base_power * tech_bonus * economy_bonus * supply_bonus * stability_bonus * defense_bonus * intel_bonus
    return total


def process_battle(war: dict, turn: int) -> dict:
    """Process a single battle with advanced mechanics."""
    attacker_id = war["attacker_id"]
    defender_id = war["defender_id"]

    # Calculate supply efficiency for both sides
    atk_supply = calculate_war_supplies(attacker_id)
    def_supply = calculate_war_supplies(defender_id)

    # Consume supplies
    consume_war_supplies(attacker_id, attacker=True)
    consume_war_supplies(defender_id, attacker=False)

    # Calculate combat strength
    atk_strength = calculate_combat_strength(attacker_id, atk_supply["efficiency"], defense=False)
    def_strength = calculate_combat_strength(defender_id, def_supply["efficiency"], defense=True)

    # Random factors (±20%)
    atk_strength *= random.uniform(0.8, 1.2)
    def_strength *= random.uniform(0.8, 1.2)

    # Battle outcome
    total = atk_strength + def_strength
    if total == 0:
        result = "stalemate"
    elif atk_strength > def_strength * 1.3:
        result = "attacker_win"
    elif def_strength > atk_strength * 1.3:
        result = "defender_win"
    else:
        result = random.choice(["attacker_win", "defender_win", "stalemate"])

    # Calculate losses (proportional to enemy strength)
    atk_losses = int(random.uniform(500, 8000) * (def_strength / max(1, atk_strength)))
    def_losses = int(random.uniform(500, 8000) * (atk_strength / max(1, def_strength)))

    # Economic costs
    atk_economic_cost = atk_strength * 300
    def_economic_cost = def_strength * 300

    # Update war statistics
    execute("""
        UPDATE wars SET
            casualties_attacker = casualties_attacker + ?,
            casualties_defender = casualties_defender + ?,
            cost_attacker = cost_attacker + ?,
            cost_defender = cost_defender + ?
        WHERE id = ?
    """, (atk_losses, def_losses, atk_economic_cost, def_economic_cost, war["id"]))

    # Apply economic damage
    execute("UPDATE countries SET money = MAX(0, money - ?) WHERE id = ?",
            (atk_economic_cost, attacker_id))
    execute("UPDATE countries SET money = MAX(0, money - ?) WHERE id = ?",
            (def_economic_cost, defender_id))

    # Population losses
    execute("UPDATE countries SET population = MAX(1000000, population - ?) WHERE id = ?",
            (atk_losses, attacker_id))
    execute("UPDATE countries SET population = MAX(1000000, population - ?) WHERE id = ?",
            (def_losses, defender_id))

    # Happiness effects
    execute("UPDATE countries SET happiness = MAX(0, happiness - ?) WHERE id = ?",
            (min(10, atk_losses // 1000), attacker_id))
    execute("UPDATE countries SET happiness = MAX(0, happiness - ?) WHERE id = ?",
            (min(10, def_losses // 1000), defender_id))

    # War economy effects - increased military spending
    execute("UPDATE countries SET inflation = MIN(1.0, inflation + ?) WHERE id = ?",
            (0.005, attacker_id))
    execute("UPDATE countries SET inflation = MIN(1.0, inflation + ?) WHERE id = ?",
            (0.005, defender_id))

    # Check for war end conditions
    end_result = check_war_end(war, attacker_id, defender_id, turn)

    return {
        "result": result,
        "attacker_losses": atk_losses,
        "defender_losses": def_losses,
        "attacker_cost": atk_economic_cost,
        "defender_cost": def_economic_cost,
        "attacker_supply": atk_supply["efficiency"],
        "defender_supply": def_supply["efficiency"],
        "war_ended": end_result.get("ended", False),
        "winner": end_result.get("winner"),
    }


def check_war_end(war: dict, attacker_id: int, defender_id: int, turn: int) -> dict:
    """Check if war should end based on various conditions."""
    attacker = get_country_by_id(attacker_id)
    defender = get_country_by_id(defender_id)

    if not attacker or not defender:
        return {"ended": False}

    # Check if either side is unable to continue
    atk_mil = get_country_military(attacker_id)
    def_mil = get_country_military(defender_id)

    atk_total_units = sum(u["count"] for u in atk_mil)
    def_total_units = sum(u["count"] for u in def_mil)

    # War ends if:
    # 1. One side has no military units left
    # 2. One side is bankrupt for 5+ consecutive turns
    # 3. One side's population drops below 2 million

    if atk_total_units <= 0 or attacker["money"] <= 0 or attacker["population"] < 2_000_000:
        execute("UPDATE wars SET is_active = 0, winner_id = ?, end_turn = ? WHERE id = ?",
                (defender_id, turn, war["id"]))
        execute("UPDATE countries SET at_war_with = NULL, war_cooldown = 48 WHERE id IN (?, ?)",
                (attacker_id, defender_id))
        create_game_event(attacker_id, "war_end", "War Lost!",
                          f"{defender['name']} has won the war!", turn)
        create_game_event(defender_id, "war_end", "War Won!",
                          f"Victory against {attacker['name']}!", turn)
        # Send news
        try:
            import asyncio
            asyncio.create_task(news_war_ended(
                defender["name"], attacker["name"], war.get("war_name", "Unknown War")))
        except Exception:
            pass
        return {"ended": True, "winner": defender_id}

    if def_total_units <= 0 or defender["money"] <= 0 or defender["population"] < 2_000_000:
        execute("UPDATE wars SET is_active = 0, winner_id = ?, end_turn = ? WHERE id = ?",
                (attacker_id, turn, war["id"]))
        execute("UPDATE countries SET at_war_with = NULL, war_cooldown = 48 WHERE id IN (?, ?)",
                (attacker_id, defender_id))
        create_game_event(attacker_id, "war_end", "War Won!",
                          f"Victory against {defender['name']}!", turn)
        create_game_event(defender_id, "war_end", "War Lost!",
                          f"{attacker['name']} has won the war!", turn)
        # Send news
        try:
            import asyncio
            asyncio.create_task(news_war_ended(
                attacker["name"], defender["name"], war.get("war_name", "Unknown War")))
        except Exception:
            pass
        return {"ended": True, "winner": attacker_id}

    return {"ended": False}


# ───────────────────── WAR ECONOMY ─────────────────────

def apply_war_economy_effects(country_id: int, turn: int):
    """Apply economic effects of being at war."""
    country = get_country_by_id(country_id)
    if not country or not country["at_war_with"]:
        return

    # Increased military spending
    mil_budget = country.get("military_budget", 0)
    execute("UPDATE countries SET money = money - ? WHERE id = ?",
            (mil_budget * 0.5, country_id))

    # Factory conversion - some production goes to military
    # Reduce civilian production efficiency
    execute("UPDATE countries SET gdp_growth = MAX(-0.1, gdp_growth - 0.01) WHERE id = ?",
            (country_id,))

    # War weariness - happiness decreases over time
    turns_at_war = turn - (country.get("turn_number", turn) - 10)  # Approximate
    if turns_at_war > 10:
        execute("UPDATE countries SET happiness = MAX(0, happiness - 1) WHERE id = ?",
                (country_id,))

    # Resource consumption increases
    for r in get_country_resources(country_id):
        if r["resource_type"] in ("oil", "iron", "food"):
            extra_consumption = r["consumption_per_tick"] * 0.3
            execute("""
                UPDATE country_resources SET amount = MAX(0, amount - ?)
                WHERE country_id = ? AND resource_type = ?
            """, (extra_consumption, country_id, r["resource_type"]))


# ───────────────────── PEACE SYSTEM ─────────────────────

def negotiate_peace(war_id: int, proposer_id: int, terms: dict, turn: int) -> dict:
    """
    Negotiate peace terms.
    terms can include:
    - reparations: amount paid by loser
    - territory: resource transfer
    - trade_agreement: forced trade
    - military_restrictions: limit military
    """
    war = query_one("SELECT * FROM wars WHERE id = ? AND is_active = 1", (war_id,))
    if not war:
        return {"success": False, "reason": "war_not_found"}

    attacker_id = war["attacker_id"]
    defender_id = war["defender_id"]

    # AI accepts peace if losing badly
    attacker = get_country_by_id(attacker_id)
    defender = get_country_by_id(defender_id)

    if not attacker or not defender:
        return {"success": False, "reason": "country_not_found"}

    # Check if proposer is winning
    atk_strength = attacker["military_power"]
    def_strength = defender["military_power"]

    if proposer_id == attacker_id:
        proposer_winning = atk_strength > def_strength * 1.5
    else:
        proposer_winning = def_strength > atk_strength * 1.5

    # AI accepts if losing badly or war has gone on long enough
    war_turns = turn - war["start_turn"]
    ai_accepts = proposer_winning or war_turns > 50 or random.random() < 0.3

    if not ai_accepts:
        return {"success": False, "reason": "offer_rejected"}

    # Execute peace terms
    execute("UPDATE wars SET is_active = 0, end_turn = ? WHERE id = ?", (turn, war_id))
    execute("UPDATE countries SET at_war_with = NULL, war_cooldown = 24 WHERE id IN (?, ?)",
            (attacker_id, defender_id))

    # Apply reparations
    if "reparations" in terms:
        loser_id = terms.get("loser_id", defender_id)
        amount = terms["reparations"]
        execute("UPDATE countries SET money = MAX(0, money - ?) WHERE id = ?", (amount, loser_id))
        winner_id = attacker_id if loser_id == defender_id else defender_id
        execute("UPDATE countries SET money = money + ? WHERE id = ?", (amount, winner_id))

    # Apply trade agreement
    if "trade_agreement" in terms:
        from trade import create_trade_agreement
        create_trade_agreement(
            attacker_id, defender_id,
            terms["trade_agreement"].get("resource", "oil"),
            terms["trade_agreement"].get("quantity", 100),
            terms["trade_agreement"].get("price", 80),
            terms["trade_agreement"].get("duration", 12),
            turn=turn
        )

    # Set winner
    winner = attacker_id if atk_strength > def_strength else defender_id
    execute("UPDATE wars SET winner_id = ? WHERE id = ?", (winner, war_id))

    winner_name = attacker["name"] if winner == attacker_id else defender["name"]
    loser_name = defender["name"] if winner == attacker_id else attacker["name"]

    create_game_event(attacker_id, "peace", "Peace Treaty Signed",
                      f"Peace with {defender['name']}. Winner: {winner_name}", turn)
    create_game_event(defender_id, "peace", "Peace Treaty Signed",
                      f"Peace with {attacker['name']}. Winner: {winner_name}", turn)

    return {"success": True, "winner": winner_name, "terms": terms}


# ───────────────────── INTELLIGENCE ─────────────────────

def gather_intelligence(spy_country_id: int, target_country_id: int, turn: int) -> dict:
    """Gather intelligence on another country."""
    target = get_country_by_id(target_country_id)
    if not target:
        return {"success": False}

    # Success chance based on espionage tech and target's counter-intelligence
    success_chance = 0.6

    # Check if spy country has espionage tech
    spy_tech = query_one("""
        SELECT is_researched FROM country_technologies
        WHERE country_id = ? AND tech_name = 'espionage_tech'
    """, (spy_country_id,))
    if spy_tech and spy_tech["is_researched"]:
        success_chance += 0.2

    if random.random() > success_chance:
        # Spy caught!
        create_game_event(spy_country_id, "spy_caught", "Spy Caught!",
                          f"Your spies were caught in {target['name']}!", turn)
        execute("UPDATE countries SET happiness = MAX(0, happiness - 5) WHERE id = ?",
                (spy_country_id,))
        return {"success": False, "caught": True}

    # Gather intelligence
    intel = {
        "military_power": target["military_power"],
        "money": target["money"],
        "population": target["population"],
        "happiness": target["happiness"],
        "inflation": target["inflation"],
        "technology_level": target["technology_level"],
    }

    # Try to get more detailed info
    if random.random() < 0.5:
        units = get_country_military(target_country_id)
        intel["military_units"] = {u["unit_type"]: u["count"] for u in units if u["count"] > 0}

    if random.random() < 0.3:
        resources = get_country_resources(target_country_id)
        intel["resources"] = {r["resource_type"]: r["amount"] for r in resources}

    create_game_event(spy_country_id, "intel_gathered", "Intelligence Gathered",
                      f"Successfully gathered intelligence on {target['name']}!", turn)

    return {"success": True, "intelligence": intel}
