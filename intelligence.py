"""
Intelligence System for World War Economy Simulator.
Spy networks, military recon, economic espionage, counter-intelligence.
"""

import random
from database import (
    query_all, query_one, execute, create_game_event,
    get_country_by_id, get_country_military, get_country_resources,
    update_diplomatic_relation
)

# ───────────────────── INTELLIGENCE OPERATIONS ─────────────────────

INTEL_OPERATIONS = {
    "recon_military": {
        "name": "Military Reconnaissance",
        "cost": 10_000_000,
        "duration": 3,
        "success_base": 0.7,
        "risk": 0.15,
        "description": "Discover enemy military composition",
    },
    "recon_economy": {
        "name": "Economic Intelligence",
        "cost": 8_000_000,
        "duration": 2,
        "success_base": 0.75,
        "risk": 0.10,
        "description": "Discover enemy economic status",
    },
    "recon_resources": {
        "name": "Resource Intelligence",
        "cost": 5_000_000,
        "duration": 2,
        "success_base": 0.8,
        "risk": 0.10,
        "description": "Discover enemy resource stockpiles",
    },
    "sabotage_infrastructure": {
        "name": "Infrastructure Sabotage",
        "cost": 25_000_000,
        "duration": 5,
        "success_base": 0.4,
        "risk": 0.3,
        "description": "Damage enemy infrastructure",
    },
    "sabotage_production": {
        "name": "Production Sabotage",
        "cost": 20_000_000,
        "duration": 4,
        "success_base": 0.45,
        "risk": 0.25,
        "description": "Reduce enemy production output",
    },
    "steal_tech": {
        "name": "Technology Theft",
        "cost": 30_000_000,
        "duration": 6,
        "success_base": 0.3,
        "risk": 0.35,
        "description": "Steal technology research progress",
    },
    "disrupt_trade": {
        "name": "Trade Disruption",
        "cost": 15_000_000,
        "duration": 3,
        "success_base": 0.5,
        "risk": 0.2,
        "description": "Disrupt enemy trade agreements",
    },
    "propaganda": {
        "name": "Propaganda Campaign",
        "cost": 10_000_000,
        "duration": 4,
        "success_base": 0.6,
        "risk": 0.1,
        "description": "Reduce enemy population happiness",
    },
}


def launch_intel_operation(spy_country_id: int, target_country_id: int,
                           operation_type: str, turn: int) -> dict:
    """Launch an intelligence operation against a target country."""
    operation = INTEL_OPERATIONS.get(operation_type)
    if not operation:
        return {"success": False, "reason": "unknown_operation"}

    spy = get_country_by_id(spy_country_id)
    target = get_country_by_id(target_country_id)
    if not spy or not target:
        return {"success": False, "reason": "country_not_found"}

    # Check cost
    if spy["money"] < operation["cost"]:
        return {"success": False, "reason": "insufficient_funds",
                "needed": operation["cost"]}

    # Deduct cost
    execute("UPDATE countries SET money = money - ? WHERE id = ?",
            (operation["cost"], spy_country_id))

    # Calculate success chance
    success_chance = operation["success_base"]

    # Tech bonus
    spy_tech = query_one("""
        SELECT is_researched FROM country_technologies
        WHERE country_id = ? AND tech_name = 'espionage_tech'
    """, (spy_country_id,))
    if spy_tech and spy_tech["is_researched"]:
        success_chance += 0.15

    cyber_tech = query_one("""
        SELECT is_researched FROM country_technologies
        WHERE country_id = ? AND tech_name = 'cyber_warfare'
    """, (spy_country_id,))
    if cyber_tech and cyber_tech["is_researched"]:
        success_chance += 0.1

    # Target counter-intelligence (higher happiness = better detection)
    counter_intel = target["happiness"] / 200  # 0 to 0.5
    success_chance -= counter_intel

    success_chance = max(0.1, min(0.9, success_chance))

    # Determine outcome
    roll = random.random()
    caught = roll > (1 - operation["risk"])
    success = roll < success_chance

    result = {"operation": operation["name"], "target": target["name"]}

    if caught:
        # Operation failed - spies caught
        create_game_event(spy_country_id, "intel_caught", "Intelligence Operation Failed",
                          f"Your {operation['name']} operation in {target['name']} was discovered!", turn)
        # Diplomatic penalty
        rel = query_one("""
            SELECT relation_score FROM diplomatic_relations
            WHERE (country1_id = ? AND country2_id = ?) OR (country1_id = ? AND country2_id = ?)
        """, (spy_country_id, target_country_id, target_country_id, spy_country_id))
        if rel:
            update_diplomatic_relation(spy_country_id, target_country_id,
                                      rel["relation_score"] - 30, turn)
        else:
            update_diplomatic_relation(spy_country_id, target_country_id, -30, turn)

        result["success"] = False
        result["caught"] = True
        result["message"] = f"Operation failed! Spies caught in {target['name']}!"

    elif success:
        # Operation succeeded
        intel_data = execute_intel_operation(spy_country_id, target_country_id,
                                             operation_type, turn)
        result["success"] = True
        result["data"] = intel_data
        result["message"] = f"Operation successful! Intelligence gathered on {target['name']}."

    else:
        # Operation failed but not caught
        result["success"] = False
        result["caught"] = False
        result["message"] = f"Operation failed. No useful intelligence gathered."

    return result


def execute_intel_operation(spy_id: int, target_id: int, op_type: str, turn: int) -> dict:
    """Execute a successful intelligence operation and return results."""
    target = get_country_by_id(target_id)
    intel = {}

    if op_type == "recon_military":
        units = get_country_military(target_id)
        intel = {
            "military_power": target["military_power"],
            "units": {u["unit_type"]: u["count"] for u in units if u["count"] > 0}
        }
        create_game_event(spy_id, "intel_military",
            "Military Intelligence",
            f"Discovered {target['name']}'s military composition: {intel}", turn)

    elif op_type == "recon_economy":
        intel = {
            "gdp": target["gdp"],
            "money": target["money"],
            "debt": target["debt"],
            "inflation": target["inflation"],
            "happiness": target["happiness"],
            "employment": target["employment_rate"],
        }
        create_game_event(spy_id, "intel_economy",
            "Economic Intelligence",
            f"Discovered {target['name']}'s economic status: GDP=${target['gdp']:,.0f}", turn)

    elif op_type == "recon_resources":
        resources = get_country_resources(target_id)
        intel = {r["resource_type"]: r["amount"] for r in resources}
        create_game_event(spy_id, "intel_resources",
            "Resource Intelligence",
            f"Discovered {target['name']}'s resource stockpiles", turn)

    elif op_type == "sabotage_infrastructure":
        # Damage infrastructure
        infra_fields = ["railway_level", "port_level", "airport_level",
                       "power_grid_level", "internet_infrastructure"]
        field = random.choice(infra_fields)
        current = target.get(field, 1)
        if current > 1:
            execute(f"UPDATE countries SET {field} = {field} - 1 WHERE id = ?", (target_id,))
            create_game_event(spy_id, "sabotage",
                "Sabotage Success",
                f"Successfully sabotaged {target['name']}'s {field.replace('_',' ')}!", turn)
            intel["damaged"] = field

    elif op_type == "sabotage_production":
        # Reduce production for random resource
        resources = get_country_resources(target_id)
        if resources:
            res = random.choice(resources)
            new_prod = max(0, res["production_per_tick"] * 0.7)
            execute("UPDATE country_resources SET production_per_tick = ? WHERE id = ?",
                    (new_prod, res["id"]))
            create_game_event(spy_id, "sabotage",
                "Production Sabotage",
                f"Successfully sabotaged {target['name']}'s {res['resource_type']} production!", turn)
            intel["sabotaged"] = res["resource_type"]

    elif op_type == "steal_tech":
        # Steal research progress
        target_techs = query_one("""
            SELECT tech_name, research_progress FROM country_technologies
            WHERE country_id = ? AND is_researched = 0 AND research_progress > 0
            ORDER BY research_progress DESC LIMIT 1
        """, (target_id,))
        if target_techs:
            # Give progress to spy
            execute("""
                UPDATE country_technologies SET research_progress = research_progress + ?
                WHERE country_id = ? AND tech_name = ?
            """, (target_techs["research_progress"] * 0.3, spy_id, target_techs["tech_name"]))
            create_game_event(spy_id, "tech_theft",
                "Technology Theft",
                f"Stole research progress on {target_techs['tech_name'].replace('_',' ')} from {target['name']}!", turn)
            intel["stolen_tech"] = target_techs["tech_name"]

    elif op_type == "disrupt_trade":
        # Cancel a random trade agreement
        trade = query_one("""
            SELECT id FROM trade_agreements
            WHERE (country1_id = ? OR country2_id = ?) AND is_active = 1
            ORDER BY RANDOM() LIMIT 1
        """, (target_id, target_id))
        if trade:
            execute("UPDATE trade_agreements SET is_active = 0 WHERE id = ?", (trade["id"],))
            create_game_event(spy_id, "trade_disruption",
                "Trade Disruption",
                f"Disrupted a trade agreement of {target['name']}!", turn)
            intel["disrupted_trade"] = trade["id"]

    elif op_type == "propaganda":
        # Reduce enemy happiness
        happiness_loss = random.randint(5, 15)
        execute("UPDATE countries SET happiness = MAX(0, happiness - ?) WHERE id = ?",
                (happiness_loss, target_id))
        create_game_event(spy_id, "propaganda",
            "Propaganda Campaign",
            f"Successfully reduced {target['name']}'s happiness by {happiness_loss}!", turn)
        intel["happiness_lost"] = happiness_loss

    return intel


# ───────────────────── COUNTER-INTELLIGENCE ─────────────────────

def counter_intel_check(country_id: int, turn: int):
    """Check for incoming espionage operations."""
    # 10% chance per turn to detect an operation
    if random.random() < 0.10:
        # Find a spy country (simplified)
        countries = query_all("SELECT id, name FROM countries WHERE id != ?", (country_id,))
        if countries:
            spy = random.choice(countries)
            create_game_event(country_id, "counter_intel",
                "Espionage Detected",
                f"Detected espionage activity from {spy['name']}!", turn)
            # Increase counter-intelligence
            execute("UPDATE countries SET happiness = MAX(0, happiness - 2) WHERE id = ?",
                    (country_id,))


# ───────────────────── INTEL SUMMARY ─────────────────────

def get_intel_summary(country_id: int) -> dict:
    """Get intelligence summary for a country."""
    # Count operations launched
    ops = query_one("""
        SELECT COUNT(*) as cnt FROM game_events
        WHERE country_id = ? AND event_type LIKE 'intel_%'
    """, (country_id,))

    return {
        "total_operations": ops["cnt"] if ops else 0,
        "available_operations": list(INTEL_OPERATIONS.keys()),
    }
