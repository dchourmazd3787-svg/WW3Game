"""
Global Market System for World War Economy Simulator.
Dynamic pricing based on global supply/demand, wars, disasters, events.
"""

import random
from database import (
    query_all, query_one, execute, get_game_state, get_all_countries,
    get_country_resources, update_resource, create_game_event
)

# ───────────────────── MARKET PRICES ─────────────────────

# Base prices and production/consumption tracking
MARKET_RESOURCES = {
    "oil":          {"base_price": 80.0,  "elasticity": 0.15, "volatility": 0.08},
    "natural_gas":  {"base_price": 45.0,  "elasticity": 0.12, "volatility": 0.06},
    "coal":         {"base_price": 35.0,  "elasticity": 0.10, "volatility": 0.05},
    "uranium":      {"base_price": 200.0, "elasticity": 0.05, "volatility": 0.10},
    "iron":         {"base_price": 120.0, "elasticity": 0.12, "volatility": 0.07},
    "gold":         {"base_price": 500.0, "elasticity": 0.08, "volatility": 0.12},
    "rare_minerals":{"base_price": 300.0, "elasticity": 0.06, "volatility": 0.15},
    # New tradeable goods
    "steel":        {"base_price": 600.0, "elasticity": 0.10, "volatility": 0.06},
    "food":         {"base_price": 50.0,  "elasticity": 0.20, "volatility": 0.10},
    "electronics":  {"base_price": 400.0, "elasticity": 0.08, "volatility": 0.09},
    "vehicles":     {"base_price": 800.0, "elasticity": 0.07, "volatility": 0.05},
    "weapons":      {"base_price": 1000.0,"elasticity": 0.05, "volatility": 0.12},
    "luxury_goods": {"base_price": 500.0, "elasticity": 0.04, "volatility": 0.15},
    "machinery":    {"base_price": 700.0, "elasticity": 0.09, "volatility": 0.06},
}

RESOURCE_EMOJIS_MARKET = {
    "oil": "🛢️", "natural_gas": "🔥", "coal": "⚫", "uranium": "☢️",
    "iron": "⚙️", "gold": "🥇", "rare_minerals": "💎",
    "steel": "🔩", "food": "🌾", "electronics": "📱",
    "vehicles": "🚗", "weapons": "🔫", "luxury_goods": "💎", "machinery": "⚙️"
}

RESOURCE_NAMES_MARKET = {
    "oil": "Oil", "natural_gas": "Natural Gas", "coal": "Coal",
    "uranium": "Uranium", "iron": "Iron", "gold": "Gold",
    "rare_minerals": "Rare Minerals", "steel": "Steel", "food": "Food",
    "electronics": "Electronics", "vehicles": "Vehicles", "weapons": "Weapons",
    "luxury_goods": "Luxury Goods", "machinery": "Machinery"
}


def update_global_market(turn: int):
    """
    Update global market prices each tick.
    Prices change based on:
    - Global supply vs demand
    - Active wars (increase military resource prices)
    - Sanctions (disrupt trade, increase prices)
    - Natural disasters (disrupt production)
    - Seasonal effects (food prices vary)
    - Economic crises
    """
    countries = get_all_countries()
    if not countries:
        return

    state = get_game_state()
    active_event = state.get("active_world_event") if state else None

    for res_type, config in MARKET_RESOURCES.items():
        # Calculate global supply and demand
        total_production = 0
        total_consumption = 0
        for c in countries:
            for r in get_country_resources(c["id"]):
                if r["resource_type"] == res_type:
                    total_production += r["production_per_tick"]
                    total_consumption += r["consumption_per_tick"]

        if total_production == 0:
            total_production = 1
        if total_consumption == 0:
            total_consumption = 1

        supply_demand_ratio = total_production / total_consumption

        # Base price adjustment from supply/demand
        price_multiplier = 1.0 / (supply_demand_ratio ** config["elasticity"])

        # War effects - military resources become expensive
        active_wars = query_all("SELECT id FROM wars WHERE is_active = 1")
        war_count = len(active_wars)
        if war_count > 0:
            military_resources = {"iron", "oil", "uranium", "weapons", "steel"}
            if res_type in military_resources:
                price_multiplier *= (1 + war_count * 0.05)
            # Food becomes expensive during wars
            if res_type == "food":
                price_multiplier *= (1 + war_count * 0.03)

        # Sanctions effects - disrupted trade increases prices
        active_sanctions = query_all("SELECT id FROM sanctions WHERE is_active = 1")
        if active_sanctions:
            price_multiplier *= (1 + len(active_sanctions) * 0.02)

        # World event effects
        if active_event == "oil_crisis" and res_type == "oil":
            price_multiplier *= 2.0
        elif active_event == "food_shortage" and res_type == "food":
            price_multiplier *= 1.8
        elif active_event == "tech_boom" and res_type in ("electronics", "machinery"):
            price_multiplier *= 0.7  # Cheaper during tech boom
        elif active_event == "gold_rush" and res_type == "gold":
            price_multiplier *= 2.0
        elif active_event == "mining_disaster" and res_type in ("iron", "rare_minerals"):
            price_multiplier *= 1.5
        elif active_event == "global_recession":
            price_multiplier *= 0.85  # Everything cheaper during recession
        elif active_event == "trade_war":
            price_multiplier *= 1.3  # Trade disruptions increase prices
        elif active_event == "renewable_push":
            if res_type in ("oil", "natural_gas", "coal"):
                price_multiplier *= 0.8
            if res_type == "rare_minerals":
                price_multiplier *= 1.4

        # Seasonal effects on food
        season = state.get("current_season", 0) if state else 0
        if res_type == "food":
            seasonal_mods = [1.1, 0.9, 0.95, 1.3]  # Spring, Summer, Fall, Winter
            price_multiplier *= seasonal_mods[season]

        # Random volatility
        random_change = random.uniform(1 - config["volatility"], 1 + config["volatility"])
        price_multiplier *= random_change

        # Calculate new price
        new_price = config["base_price"] * price_multiplier
        new_price = max(config["base_price"] * 0.3, min(config["base_price"] * 5.0, new_price))

        # Update all countries' resource prices
        for c in countries:
            for r in get_country_resources(c["id"]):
                if r["resource_type"] == res_type:
                    update_resource(c["id"], res_type, price=new_price)


def get_market_price(res_type: str) -> float:
    """Get current global market price for a resource."""
    config = MARKET_RESOURCES.get(res_type)
    if not config:
        return 100.0

    countries = get_all_countries()
    total_production = 0
    total_consumption = 0

    for c in countries:
        for r in get_country_resources(c["id"]):
            if r["resource_type"] == res_type:
                total_production += r["production_per_tick"]
                total_consumption += r["consumption_per_tick"]

    if total_production == 0:
        total_production = 1
    if total_consumption == 0:
        total_consumption = 1

    ratio = total_production / total_consumption
    price = config["base_price"] / (ratio ** config["elasticity"])
    return max(config["base_price"] * 0.3, min(config["base_price"] * 5.0, price))


def get_market_summary() -> dict:
    """Get a summary of the global market."""
    summary = {}
    for res_type, config in MARKET_RESOURCES.items():
        current_price = get_market_price(res_type)
        change = ((current_price - config["base_price"]) / config["base_price"]) * 100
        summary[res_type] = {
            "price": current_price,
            "base_price": config["base_price"],
            "change_pct": change,
            "trend": "📈" if change > 5 else "📉" if change < -5 else "➡️"
        }
    return summary
