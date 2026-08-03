"""
Game engine for World War Economy Simulator.
Processes each game tick: economy, population, military, resources, wars,
disasters, elections, corruption, espionage, seasons, world events.
"""

import json
import random
import math
from datetime import datetime

from database import (
    get_all_countries, get_country_by_id, get_country_resources,
    get_country_companies, get_country_military, get_country_transport,
    get_country_technologies, get_active_wars, get_game_state,
    update_game_state, create_game_event, execute, query_one, query_all,
    update_resource, update_military_unit, update_transport_unit,
    update_technology, end_war, create_battle_log, grant_achievement,
    add_black_market_transaction, get_black_market_count, complete_espionage,
    get_active_espionage
)
from config import (
    game_config, STARTING_RESOURCES, MILITARY_UNITS, TECHNOLOGIES,
    COMPANY_TYPES, GOVERNMENT_TYPES, TRANSPORT_UNITS, INFRASTRUCTURE_COSTS,
    NATURAL_DISASTERS, WORLD_EVENTS, ESPIONAGE_MISSIONS, SEASONS, ACHIEVEMENTS
)
from market import update_global_market
from trade import process_all_trades, check_trade_risks
from war import process_battle, apply_war_economy_effects, calculate_war_supplies
from intelligence import counter_intel_check
from news import send_news, news_war_ended, news_disaster, news_world_event, news_milestone


class GameEngine:
    """Core game simulation engine using SQLite3."""

    def process_tick(self):
        """Main tick handler - called every TICK_INTERVAL_MINUTES."""
        state = get_game_state()
        if not state:
            create_game_state()
            state = get_game_state()

        if state["is_paused"]:
            return {"status": "paused"}

        new_turn = state["current_turn"] + 1
        update_game_state(current_turn=new_turn, last_tick=datetime.utcnow().isoformat())

        # Process all alive countries
        countries = get_all_countries()
        for country in countries:
            self._process_country_tick(country, new_turn)

        # Update global market prices
        update_global_market(new_turn)

        # Process international trades
        process_all_trades(new_turn)
        check_trade_risks(new_turn)

        # Process wars (advanced)
        self._process_wars(new_turn)

        # War economy effects for countries at war
        for country in countries:
            if country.get("at_war_with"):
                apply_war_economy_effects(country["id"], new_turn)

        # Counter-intelligence checks
        for country in countries:
            counter_intel_check(country["id"], new_turn)

        # Update global economy
        self._update_global_economy(countries)

        # Process construction projects
        self._process_construction(countries, new_turn)

        # Process espionage missions
        self._process_espionage(new_turn)

        # Process seasonal effects
        self._process_seasons(new_turn)

        # Random world events
        self._check_world_events(new_turn)

        # Random disasters
        self._check_disasters(countries, new_turn)

        # Check achievements
        self._check_achievements(countries, new_turn)

        return {"status": "ok", "turn": new_turn, "countries": len(countries)}

    # ───────────── COUNTRY TICK ─────────────

    def _process_country_tick(self, country: dict, turn: int):
        """Process a single country's tick."""
        cid = country["id"]

        # 1. Tax collection
        tax_efficiency = GOVERNMENT_TYPES.get(country["government_type"], {}).get("tax_efficiency", 0.9)
        tax_income = country["population"] * country["tax_rate"] * 10 * tax_efficiency
        corruption_loss = tax_income * country["corruption"]
        net_tax = tax_income - corruption_loss
        execute("UPDATE countries SET tax_income = ?, money = money + ? WHERE id = ?",
                (net_tax, net_tax, cid))

        # 2. Company processing
        company_income, company_expenses = self._process_companies(cid, turn)
        execute("UPDATE countries SET money = money + ? - ? WHERE id = ?",
                (company_income, company_expenses, cid))

        # 3. Resource processing
        self._process_resources(cid)

        # 4. Military maintenance
        mil_maintenance = self._process_military_maintenance(cid)
        execute("UPDATE countries SET money = money - ? WHERE id = ?", (mil_maintenance, cid))

        # 5. Transport maintenance
        transport_maintenance = self._process_transport_maintenance(cid)
        execute("UPDATE countries SET money = money - ? WHERE id = ?", (transport_maintenance, cid))

        # 6. Infrastructure maintenance
        country = get_country_by_id(cid)
        infra_cost = self._infrastructure_maintenance(country)
        execute("UPDATE countries SET money = money - ? WHERE id = ?", (infra_cost, cid))

        # 7. Government spending
        gov_spending = self._government_spending(country)
        execute("UPDATE countries SET money = money - ? WHERE id = ?", (gov_spending, cid))

        # 8. Strategic reserve costs
        reserve_cost = (country["strategic_oil_reserve"] * 0.001 + country["strategic_food_reserve"] * 0.002)
        execute("UPDATE countries SET money = money - ? WHERE id = ?", (reserve_cost, cid))

        # 9. Season effects
        season_data = SEASONS.get(country["season"], {})
        energy_mod = season_data.get("energy_demand", 1.0)
        agriculture_mod = season_data.get("agriculture", 1.0)
        happiness_mod = season_data.get("happiness_mod", 0)

        # 10. Population dynamics
        self._process_population(cid, country, agriculture_mod)

        # 11. Happiness
        self._calculate_happiness(cid, country, happiness_mod)

        # 12. Corruption evolution
        self._process_corruption(cid, country)

        # 13. Stability
        self._process_stability(cid, country)

        # 14. Economy
        country = get_country_by_id(cid)
        self._update_economy(cid, country, company_income, net_tax)

        # 15. Research
        self._process_research(cid, country, turn)

        # 16. Debt interest
        if country["debt"] > 0:
            interest = country["debt"] * country["central_bank_rate"]
            execute("UPDATE countries SET money = money - ?, debt = debt + ? WHERE id = ?",
                    (interest, interest, cid))

        # 17. Bankruptcy
        country = get_country_by_id(cid)
        if country["money"] < game_config.BANKRUPTCY_THRESHOLD:
            self._handle_bankruptcy(cid, turn)

        # 18. Sanctions
        self._apply_sanctions_effects(cid)

        # 19. Election check
        self._check_election(cid, country, turn)

        # 20. Logistic efficiency
        transport_cap = sum(t["total_capacity"] for t in get_country_transport(cid))
        pop_mil = max(1, country["population"] + sum(m["count"] for m in get_country_military(cid)))
        logi_eff = min(1.0, transport_cap / (pop_mil * 0.01))
        execute("UPDATE countries SET logistic_efficiency = ?, war_cooldown = MAX(0, war_cooldown - 1), turn_number = ? WHERE id = ?",
                (logi_eff, turn, cid))

    # ───────────── COMPANIES ─────────────

    def _process_companies(self, country_id: int, turn: int):
        """Process all companies."""
        companies = get_country_companies(country_id)
        total_income = 0.0
        total_expenses = 0.0

        for comp in companies:
            if comp["is_bankrupt"]:
                continue

            # Age and condition
            new_age = comp["age"] + 1
            condition = max(0.5, 1.0 - (new_age * 0.005))  # Equipment degrades over time
            tech_bonus = 1.0 + (query_one("SELECT technology_level FROM countries WHERE id = ?", (country_id,))["technology_level"] * 0.02)

            # Apply specialization bonuses
            spec_multiplier = 1.0
            if comp["specialization"] == "quality":
                spec_multiplier = 1.5
            elif comp["specialization"] == "export":
                spec_multiplier = 2.0
            elif comp["specialization"] == "volume":
                spec_multiplier = 1.3
            elif comp["specialization"] == "tech":
                spec_multiplier = 1.2

            # Research level bonus
            research_bonus = 1.0 + (comp["research_level"] * 0.1)

            # Quality level bonus
            quality_bonus = comp["quality_level"]

            # Price multiplier
            price_mult = comp["price_multiplier"]

            base_income = comp["production_capacity"] * comp["factories"] * 1000 * condition * tech_bonus * spec_multiplier * research_bonus * quality_bonus * price_mult
            employee_cost = comp["employees"] * 500
            factory_cost = comp["factories"] * 10_000
            operating_cost = comp["value"] * 0.001

            # Government subsidy
            if comp["government_subsidy"] > 0:
                base_income *= 1.1  # Subsidy boosts income by 10%

            # Random events for companies
            if random.random() < 0.02:  # 2% chance of equipment failure
                base_income *= 0.5
                create_game_event(country_id, "company_event", "Equipment Failure",
                                  f"Equipment failure at {comp['name']} reduces output!", turn)

            if random.random() < 0.01:  # 1% chance of boom
                base_income *= 1.5

            gross = max(0, base_income - employee_cost - factory_cost - operating_cost)
            tax = gross * game_config.COMPANY_TAX_RATE
            profit = base_income - employee_cost - factory_cost - operating_cost - tax

            new_stock_price = comp["stock_price"]
            if profit > 0:
                new_stock_price *= (1 + random.uniform(0.001, 0.02))
            else:
                new_stock_price *= (1 - random.uniform(0.001, 0.03))
            new_stock_price = max(1.0, new_stock_price)
            new_value = new_stock_price * comp["shares_total"] * 0.01

            is_bankrupt = 1 if (new_value <= 0 or (profit < 0 and new_stock_price < 1.0)) else 0

            execute("""
                UPDATE companies SET
                    income = ?, expenses = ?, profit = ?, tax_paid = ?,
                    stock_price = ?, value = ?, is_bankrupt = ?, age = ?, equipment_condition = ?
                WHERE id = ?
            """, (base_income, employee_cost + factory_cost + operating_cost + tax, profit, tax,
                  new_stock_price, new_value, is_bankrupt, new_age, condition, comp["id"]))

            total_income += base_income
            total_expenses += employee_cost + factory_cost + operating_cost + tax

            if is_bankrupt:
                create_game_event(country_id, "company_bankrupt", "Company Bankrupt",
                                  f"{comp['name']} has gone bankrupt!", turn)

        return total_income, total_expenses

    # ───────────── RESOURCES ─────────────

    def _process_resources(self, country_id: int):
        """Process resource production and consumption."""
        resources = get_country_resources(country_id)
        for res in resources:
            new_amount = res["amount"] + res["production_per_tick"] - res["consumption_per_tick"]

            # Price fluctuation
            new_price = res["price"]
            if new_amount < 100:
                new_price *= 1.1
            elif new_amount > 10000:
                new_price *= 0.95
            new_price = max(10.0, min(10000.0, new_price))

            # World event effects
            state = get_game_state()
            if state and state["active_world_event"]:
                if state["active_world_event"] == "oil_crisis" and res["resource_type"] == "oil":
                    new_price *= 1.5
                elif state["active_world_event"] == "gold_rush" and res["resource_type"] == "gold":
                    new_amount += res["production_per_tick"] * 0.5

            update_resource(country_id, res["resource_type"],
                          amount=max(0, new_amount), price=new_price)

    # ───────────── MILITARY MAINTENANCE ─────────────

    def _process_military_maintenance(self, country_id: int):
        """Calculate military maintenance."""
        units = get_country_military(country_id)
        total_maintenance = 0.0
        total_fuel = 0.0
        total_strength = 0.0

        for unit in units:
            if unit["count"] <= 0:
                continue
            template = MILITARY_UNITS.get(unit["unit_type"], {})
            maintenance = template.get("maintenance", 0) * unit["count"]
            fuel = template.get("fuel", 0) * unit["count"]
            morale = unit["morale"]
            age_penalty = max(0.5, 1.0 - (unit["equipment_age"] * 0.01))
            strength = template.get("strength", 0) * unit["count"] * unit["tech_level"] * morale * age_penalty

            new_age = unit["equipment_age"] + 1
            # Equipment breakdown chance
            if random.random() < 0.005 * new_age:
                lost = max(1, unit["count"] // 20)
                new_count = max(0, unit["count"] - lost)
                execute("UPDATE military_units SET count = ? WHERE id = ?", (new_count, unit["id"]))
                create_game_event(country_id, "equipment_breakdown", "Equipment Breakdown",
                                  f"{lost} {unit['unit_type']} units lost to equipment failure!", 0)

            update_military_unit(country_id, unit["unit_type"],
                               total_maintenance=maintenance, total_fuel_use=fuel,
                               combat_strength=strength, equipment_age=new_age)

            total_maintenance += maintenance
            total_fuel += fuel
            total_strength += strength

        # Consume oil for fuel
        oil_res = query_one("SELECT * FROM country_resources WHERE country_id = ? AND resource_type = 'oil'", (country_id,))
        if oil_res:
            new_amount = max(0, oil_res["amount"] - total_fuel * 0.1)
            update_resource(country_id, "oil", amount=new_amount)

        execute("UPDATE countries SET military_budget = ?, military_power = ? WHERE id = ?",
                (total_maintenance, total_strength, country_id))

        return total_maintenance

    # ───────────── TRANSPORT MAINTENANCE ─────────────

    def _process_transport_maintenance(self, country_id: int):
        """Calculate transport maintenance."""
        units = get_country_transport(country_id)
        total_maintenance = 0.0
        total_fuel = 0.0

        for unit in units:
            if unit["count"] <= 0:
                continue
            template = TRANSPORT_UNITS.get(unit["unit_type"], {})
            maintenance = template.get("maintenance", 0) * unit["count"]
            fuel = template.get("fuel", 0) * unit["count"]
            capacity = template.get("capacity", 0) * unit["count"]

            update_transport_unit(country_id, unit["unit_type"],
                                total_maintenance=maintenance, total_fuel_use=fuel,
                                total_capacity=capacity)

            total_maintenance += maintenance
            total_fuel += fuel

        # Consume oil
        oil_res = query_one("SELECT * FROM country_resources WHERE country_id = ? AND resource_type = 'oil'", (country_id,))
        if oil_res:
            new_amount = max(0, oil_res["amount"] - total_fuel * 0.05)
            update_resource(country_id, "oil", amount=new_amount)

        return total_maintenance

    # ───────────── INFRASTRUCTURE ─────────────

    def _infrastructure_maintenance(self, country: dict):
        """Calculate infrastructure maintenance."""
        cost = 0.0
        cost += country["railway_level"] * INFRASTRUCTURE_COSTS["railway"]["maintenance"]
        cost += country["port_level"] * INFRASTRUCTURE_COSTS["port"]["maintenance"]
        cost += country["airport_level"] * INFRASTRUCTURE_COSTS["airport"]["maintenance"]
        cost += country["road_level"] * INFRASTRUCTURE_COSTS["road"]["maintenance"]
        cost += country["power_grid_level"] * INFRASTRUCTURE_COSTS["power_grid"]["maintenance"]
        cost += country["internet_infrastructure"] * INFRASTRUCTURE_COSTS["internet_net"]["maintenance"]
        return cost

    # ───────────── GOVERNMENT SPENDING ─────────────

    def _government_spending(self, country: dict):
        """Calculate government spending."""
        spending = 0.0
        spending += country["population"] * country["healthcare"] * 0.00001
        spending += country["population"] * country["education"] * 0.00001
        if country["food_supply"] < 50:
            spending += country["population"] * 0.5
        if country["housing"] < 40:
            spending += country["population"] * 0.3
        # Anti-corruption spending
        if country["corruption"] > 0.1:
            spending += country["money"] * 0.001
        return spending

    # ───────────── POPULATION ─────────────

    def _process_population(self, country_id: int, country: dict, agriculture_mod: float):
        """Process population growth/decline."""
        growth_rate = game_config.POPULATION_GROWTH_BASE

        if country["happiness"] > 60:
            growth_rate *= 1.2
        elif country["happiness"] < 30:
            growth_rate *= 0.5

        if country["food_supply"] < 30:
            growth_rate *= 0.3
        elif country["food_supply"] > 70:
            growth_rate *= 1.1

        growth_rate *= agriculture_mod

        if country["inflation"] > 0.20:
            growth_rate *= 0.7

        if country["healthcare"] > 70:
            growth_rate *= 1.05

        # Corruption reduces growth
        growth_rate *= (1 - country["corruption"] * 0.5)

        change = int(country["population"] * growth_rate)
        new_pop = max(1_000_000, country["population"] + change)

        # Employment
        companies = get_country_companies(country_id)
        total_employees = sum(c["employees"] for c in companies if not c["is_bankrupt"])
        employment_rate = min(1.0, total_employees / max(1, new_pop * 0.5))

        execute("UPDATE countries SET population = ?, employment_rate = ? WHERE id = ?",
                (new_pop, employment_rate, country_id))

    # ───────────── HAPPINESS ─────────────

    def _calculate_happiness(self, country_id: int, country: dict, season_mod: int):
        """Calculate happiness."""
        happiness = 50

        if country["inflation"] < 0.05:
            happiness += 10
        elif country["inflation"] > 0.15:
            happiness -= 15
        elif country["inflation"] > 0.30:
            happiness -= 30

        if country["employment_rate"] > 0.90:
            happiness += 10
        elif country["employment_rate"] < 0.70:
            happiness -= 15

        happiness += (country["food_supply"] - 50) * 0.2
        happiness += (country["housing"] - 50) * 0.2
        happiness += (country["healthcare"] - 50) * 0.15
        happiness += (country["education"] - 50) * 0.15
        happiness += (country["internet_access"] - 50) * 0.1

        gov = GOVERNMENT_TYPES.get(country["government_type"], {})
        happiness += gov.get("happiness_bonus", 0)

        if country["at_war_with"]:
            happiness -= 20

        if country["debt"] > country["gdp"] * 0.5:
            happiness -= 10

        # Season
        happiness += season_mod

        # Corruption
        happiness -= int(country["corruption"] * 30)

        # Media influence
        happiness += int((country["media_influence"] - 50) * 0.1)

        # Approval rating affects happiness
        happiness += int((country["approval_rating"] - 50) * 0.2)

        happiness = max(0, min(100, int(happiness)))
        execute("UPDATE countries SET happiness = ? WHERE id = ?", (happiness, country_id))

    # ───────────── CORRUPTION ─────────────

    def _process_corruption(self, country_id: int, country: dict):
        """Process corruption changes."""
        corruption = country["corruption"]
        gov = GOVERNMENT_TYPES.get(country["government_type"], {})
        gov_mod = gov.get("corruption_mod", 0)

        # Corruption tends to increase unless actively fought
        drift = 0.002 + gov_mod

        # Education fights corruption
        education_mod = (country["education"] - 50) * -0.0002

        # Wealth increases corruption temptation
        wealth_mod = 0.001 if country["money"] > 10_000_000_000 else 0

        new_corruption = max(0, min(0.5, corruption + drift + education_mod + wealth_mod))
        execute("UPDATE countries SET corruption = ? WHERE id = ?", (new_corruption, country_id))

    # ───────────── STABILITY ─────────────

    def _process_stability(self, country_id: int, country: dict):
        """Process national stability."""
        stability = 0.5

        gov = GOVERNMENT_TYPES.get(country["government_type"], {})
        stability += gov.get("stability", 0.5) * 0.5

        if country["happiness"] > 70:
            stability += 0.15
        elif country["happiness"] < 30:
            stability -= 0.2

        if country["at_war_with"]:
            stability -= 0.1

        stability -= country["corruption"] * 0.5

        if country["debt"] > country["gdp"]:
            stability -= 0.15

        stability = max(0.1, min(1.0, stability))
        execute("UPDATE countries SET stability = ? WHERE id = ?", (stability, country_id))

    # ───────────── ECONOMY ─────────────

    def _update_economy(self, country_id: int, country: dict, company_income: float, tax_income: float):
        """Update GDP, inflation, currency."""
        economic_output = tax_income + company_income
        gdp = economic_output * 4

        # Inflation
        inflation = country["inflation"]
        if country["printed_money_total"] > 0:
            pressure = (country["printed_money_total"] / max(1, country["money"])) * 0.5
            inflation = min(5.0, inflation + pressure * game_config.INFLATION_RATE_PER_PRINT)
        else:
            inflation = max(0.0, inflation - 0.001)

        # Corruption increases inflation
        inflation += country["corruption"] * 0.01

        currency_value = 1.0 / (1.0 + inflation) if inflation > 0 else 1.0
        gdp_growth = (company_income / max(1, gdp)) * 4

        execute("""
            UPDATE countries SET gdp = ?, inflation = ?, currency_value = ?, gdp_growth = ?
            WHERE id = ?
        """, (gdp, inflation, currency_value, gdp_growth, country_id))

    # ───────────── RESEARCH ─────────────

    def _process_research(self, country_id: int, country: dict, turn: int):
        """Process technology research."""
        education_bonus = country["education"] * 0.1
        base_research = education_bonus + country["research_points"]

        # Check for tech bonuses to research speed
        techs = get_country_technologies(country_id)
        tech_speed_multiplier = 1.0
        for tech in techs:
            if tech["is_researched"]:
                effects = TECHNOLOGIES.get(tech["tech_name"], {}).get("effects", {})
                if "tech_research_speed" in effects:
                    tech_speed_multiplier *= (1 + effects["tech_research_speed"])

        research_per_turn = base_research * tech_speed_multiplier

        for tech in techs:
            if tech["is_researched"]:
                continue

            # Only research technologies that have been started (research_per_turn > 0 in DB)
            if tech["research_per_turn"] <= 0:
                continue

            prereqs = TECHNOLOGIES.get(tech["tech_name"], {}).get("prereqs", [])
            prereqs_met = all(
                any(t["tech_name"] == p and t["is_researched"] for t in techs)
                for p in prereqs
            )
            if not prereqs_met:
                continue

            new_progress = tech["research_progress"] + research_per_turn
            is_complete = new_progress >= tech["research_required"]

            if is_complete:
                update_technology(country_id, tech["tech_name"],
                                research_progress=tech["research_required"],
                                is_researched=1)
                create_game_event(country_id, "tech_researched", "Technology Researched",
                                  f"'{tech['tech_name']}' has been researched!", turn)
                execute("UPDATE countries SET technology_level = technology_level + 0.1 WHERE id = ?",
                        (country_id,))
            else:
                update_technology(country_id, tech["tech_name"], research_progress=new_progress)

    # ───────────── WARS ─────────────

    def _process_wars(self, turn: int):
        """Process all active wars using advanced war system."""
        wars = query_all("""
            SELECT w.*, a.name as attacker_name, d.name as defender_name
            FROM wars w
            JOIN countries a ON w.attacker_id = a.id
            JOIN countries d ON w.defender_id = d.id
            WHERE w.is_active = 1
        """)

        for war in wars:
            # Use advanced battle system from war module
            battle_result = process_battle(war, turn)

            # Log the battle
            create_battle_log(war["id"], turn,
                            battle_result.get("attacker_supply", 0) * 1000,
                            battle_result.get("defender_supply", 0) * 1000,
                            battle_result.get("attacker_losses", 0),
                            battle_result.get("defender_losses", 0),
                            battle_result.get("result", "stalemate"),
                            f"Battle at turn {turn}: {battle_result.get('result', 'unknown')}")

    # ───────────── GLOBAL ECONOMY ─────────────

    def _update_global_economy(self, countries: list):
        """Update global indicators."""
        if not countries:
            return

        total_oil_prod = 0
        total_oil_cons = 0
        for c in countries:
            for r in get_country_resources(c["id"]):
                if r["resource_type"] == "oil":
                    total_oil_prod += r["production_per_tick"]
                    total_oil_cons += r["consumption_per_tick"]

        ratio = total_oil_prod / max(1, total_oil_cons)
        oil_price = 80.0 / ratio
        avg_inflation = sum(c["inflation"] for c in countries) / len(countries)

        update_game_state(global_oil_price=oil_price, global_inflation=avg_inflation)

    # ───────────── CONSTRUCTION ─────────────

    def _process_construction(self, countries: list, turn: int):
        """Process construction projects."""
        for country in countries:
            projects = query_all("SELECT * FROM construction_projects WHERE country_id = ? AND is_complete = 0",
                               (country["id"],))
            for project in projects:
                # Check if project is fully paid
                if project["paid_so_far"] >= project["total_cost"]:
                    # Already paid - just count down turns
                    new_turns = project["turns_remaining"] - 1
                    if new_turns <= 0:
                        execute("UPDATE construction_projects SET is_complete = 1, turns_remaining = 0 WHERE id = ?",
                                (project["id"],))
                        self._complete_construction(country["id"], project, turn)
                    else:
                        execute("UPDATE construction_projects SET turns_remaining = ? WHERE id = ?",
                                (new_turns, project["id"]))
                else:
                    # Not fully paid - charge installment
                    installment = project["total_cost"] / max(1, project["turns_remaining"] + 1)
                    if country["money"] >= installment:
                        execute("UPDATE countries SET money = money - ? WHERE id = ?", (installment, country["id"]))
                        new_turns = project["turns_remaining"] - 1
                        new_paid = project["paid_so_far"] + installment

                        if new_turns <= 0:
                            execute("UPDATE construction_projects SET is_complete = 1, turns_remaining = 0, paid_so_far = ? WHERE id = ?",
                                    (new_paid, project["id"]))
                            self._complete_construction(country["id"], project, turn)
                        else:
                            execute("UPDATE construction_projects SET turns_remaining = ?, paid_so_far = ? WHERE id = ?",
                                    (new_turns, new_paid, project["id"]))

    def _complete_construction(self, country_id: int, project: dict, turn: int):
        """Complete a construction project."""
        if project["project_type"] == "infrastructure":
            attr = project["extra_data"]
            if attr:
                execute(f"UPDATE countries SET {attr} = {attr} + 1 WHERE id = ?", (country_id,))
        elif project["project_type"] == "company":
            data = json.loads(project["extra_data"]) if project["extra_data"] else {}
            from database import create_company
            create_company(country_id, project["project_name"],
                         data.get("company_type", "manufacturing"),
                         data.get("category", "industrial"),
                         data.get("value", 10_000_000),
                         data.get("employees", 1000),
                         data.get("factories", 1),
                         data.get("is_gov", False))

        create_game_event(country_id, "construction_complete", "Construction Complete",
                          f"'{project['project_name']}' completed!", turn)

        # Send completion news for major projects
        country = get_country_by_id(country_id)
        if country:
            try:
                import asyncio
                asyncio.create_task(send_news(
                    "CONSTRUCTION COMPLETE",
                    f"🏗️ {country['name']} has completed construction of '{project['project_name']}'.\n\n"
                    f"The new facility is now operational and contributing to the nation's economy.",
                    priority="normal"
                ))
            except Exception:
                pass

    # ───────────── SANCTIONS ─────────────

    def _apply_sanctions_effects(self, country_id: int):
        """Apply sanctions effects."""
        sanctions = query_all("""
            SELECT * FROM sanctions WHERE target_country_id = ? AND is_active = 1
        """, (country_id,))

        for sanction in sanctions:
            if sanction["sanction_type"] == "trade":
                execute("UPDATE countries SET gdp_growth = gdp_growth * 0.9 WHERE id = ?", (country_id,))
            elif sanction["sanction_type"] == "financial":
                execute("UPDATE countries SET money = money * 0.995, inflation = inflation + 0.01 WHERE id = ?", (country_id,))
            elif sanction["sanction_type"] == "full":
                execute("UPDATE countries SET gdp_growth = gdp_growth * 0.7, inflation = inflation + 0.03, happiness = MAX(0, happiness - 5) WHERE id = ?", (country_id,))

    # ───────────── BANKRUPTCY ─────────────

    def _handle_bankruptcy(self, country_id: int, turn: int):
        """Handle bankruptcy."""
        execute("""
            UPDATE countries SET
                money = 0, debt = debt + 100000000,
                happiness = MAX(0, happiness - 30), inflation = inflation + 0.1
            WHERE id = ?
        """, (country_id,))
        # Fire workers
        execute("UPDATE companies SET employees = CAST(employees * 0.8 AS INTEGER) WHERE country_id = ? AND is_bankrupt = 0",
                (country_id,))
        create_game_event(country_id, "bankruptcy", "National Bankruptcy!",
                          "Your country is in severe debt! Economy collapsing!", turn)

    # ───────────── SEASONS ─────────────

    def _process_seasons(self, turn: int):
        """Update seasons for all countries."""
        season_index = (turn // game_config.SEASON_LENGTH) % 4
        execute("UPDATE countries SET season = ?", (season_index,))

        state = get_game_state()
        if state and state["current_season"] != season_index:
            update_game_state(current_season=season_index)
            season_name = SEASONS.get(season_index, {}).get("name", "Unknown")
            for c in get_all_countries():
                create_game_event(c["id"], "season_change", "Season Changed",
                                  f"{season_name} has arrived!", turn)

    # ───────────── WORLD EVENTS ─────────────

    def _check_world_events(self, turn: int):
        """Check for random world events."""
        state = get_game_state()

        # Process active event
        if state["active_world_event"]:
            if state["world_event_turns_left"] > 0:
                update_game_state(world_event_turns_left=state["world_event_turns_left"] - 1)
            else:
                update_game_state(active_world_event=None, world_event_turns_left=0)
                for c in get_all_countries():
                    create_game_event(c["id"], "world_event_end", "World Event Ended",
                                      "The global event has subsided.", turn)
            return

        # Chance for new event
        if random.random() < 0.03:  # 3% per tick
            event_key = random.choice(list(WORLD_EVENTS.keys()))
            event = WORLD_EVENTS[event_key]
            update_game_state(active_world_event=event_key, world_event_turns_left=event["duration"])
            for c in get_all_countries():
                create_game_event(c["id"], "world_event", "World Event!", event["description"], turn)

            # Send world event news
            try:
                import asyncio
                asyncio.create_task(news_world_event(
                    event_key.replace('_', ' ').title(),
                    event["description"]
                ))
            except Exception:
                pass

    # ───────────── DISASTERS ─────────────

    def _check_disasters(self, countries: list, turn: int):
        """Check for natural disasters."""
        for country in countries:
            if random.random() < game_config.DISASTER_CHANCE:
                disaster_key = random.choice(list(NATURAL_DISASTERS.keys()))
                disaster = NATURAL_DISASTERS[disaster_key]

                # Higher infrastructure = more damage
                infra_total = (country["railway_level"] + country["port_level"] +
                             country["airport_level"] + country["road_level"] +
                             country["power_grid_level"] + country["internet_infrastructure"])

                pop_loss = int(country["population"] * disaster["casualty_rate"])
                econ_loss = country["gdp"] * disaster["economic_hit"]
                infra_loss = infra_total * disaster["damage_to_infra"]

                # Better infrastructure and healthcare reduce damage
                healthcare_mod = max(0.3, 1.0 - country["healthcare"] * 0.005)
                pop_loss = int(pop_loss * healthcare_mod)

                execute("""
                    UPDATE countries SET
                        population = MAX(1000000, population - ?),
                        money = MAX(0, money - ?),
                        happiness = MAX(0, happiness - 15)
                    WHERE id = ?
                """, (pop_loss, econ_loss, country["id"]))

                # Reduce infrastructure
                if infra_loss > 0:
                    for attr in ["railway_level", "port_level", "airport_level",
                               "road_level", "power_grid_level", "internet_infrastructure"]:
                        current = country[attr]
                        reduction = min(current - 1, int(infra_loss * 0.1))
                        if reduction > 0:
                            execute(f"UPDATE countries SET {attr} = {attr} - ? WHERE id = ?",
                                    (reduction, country["id"]))

                create_game_event(country_id=country["id"], event_type="disaster",
                                title=f"Natural Disaster: {disaster_key.replace('_', ' ').title()}",
                                description=disaster["description"], turn=turn)

                # Send disaster news
                try:
                    import asyncio
                    asyncio.create_task(news_disaster(
                        country["name"], disaster_key.replace('_', ' ').title(),
                        disaster["description"]
                    ))
                except Exception:
                    pass

    # ───────────── ELECTIONS ─────────────

    def _check_election(self, country_id: int, country: dict, turn: int):
        """Check for elections in democracies."""
        if country["government_type"] not in ("democracy", "republic", "federation"):
            return

        if turn >= country["election_turn"]:
            approval = country["approval_rating"]
            stability = country["stability"]

            # Election outcome based on performance
            if approval > 60 and stability > 0.6:
                # Win - boost
                execute("""
                    UPDATE countries SET
                        approval_rating = MIN(100, approval_rating + 10),
                        happiness = MIN(100, happiness + 5),
                        election_turn = ?
                    WHERE id = ?
                """, (turn + game_config.ELECTION_INTERVAL, country_id))
                create_game_event(country_id, "election", "Election Won!",
                                  "Your government won the election! Approval soars!", turn)
            elif approval < 40 or stability < 0.4:
                # Lose - government change
                new_gov = random.choice(["democracy", "republic", "federation"])
                execute("""
                    UPDATE countries SET
                        government_type = ?, approval_rating = 50,
                        happiness = MAX(0, happiness - 10), stability = stability * 0.8,
                        election_turn = ?
                    WHERE id = ?
                """, (new_gov, turn + game_config.ELECTION_INTERVAL, country_id))
                create_game_event(country_id, "election", "Election Lost!",
                                  f"Government overthrown! New government: {new_gov.replace('_', ' ').title()}", turn)
            else:
                # Narrow win
                execute("UPDATE countries SET election_turn = ? WHERE id = ?",
                        (turn + game_config.ELECTION_INTERVAL, country_id))

    # ───────────── ESPIONAGE ─────────────

    def _process_espionage(self, turn: int):
        """Process espionage missions."""
        missions = query_all("""
            SELECT * FROM espionage_missions WHERE is_complete = 0 AND end_turn <= ?
        """, (turn,))

        for mission in missions:
            template = ESPIONAGE_MISSIONS.get(mission["mission_type"], {})
            success_base = template.get("success_base", 0.3)
            risk = template.get("risk", 0.1)

            # Technology bonus
            source = get_country_by_id(mission["source_country_id"])
            techs = get_country_technologies(mission["source_country_id"])
            tech_bonus = sum(
                t.get("effects", {}).get("espionage_power", 0)
                for t in [TECHNOLOGIES.get(tech["tech_name"], {}) for tech in techs]
                if tech["is_researched"]
            )

            success_chance = min(0.9, success_base + tech_bonus)
            was_successful = random.random() < success_chance
            was_caught = random.random() < risk and not was_successful

            result_data = json.dumps({
                "success": was_successful,
                "caught": was_caught,
                "mission": mission["mission_type"]
            })

            complete_espionage(mission["id"], was_successful, result_data)

            # Apply effects
            if was_successful:
                target_id = mission["target_country_id"]
                if mission["mission_type"] == "sabotage":
                    execute("UPDATE countries SET money = money - ? WHERE id = ?",
                            (50_000_000, target_id))
                elif mission["mission_type"] == "disrupt_economy":
                    execute("UPDATE countries SET gdp_growth = gdp_growth - 0.05 WHERE id = ?",
                            (target_id,))
                elif mission["mission_type"] == "steal_tech":
                    execute("UPDATE countries SET technology_level = technology_level + 0.05 WHERE id = ?",
                            (mission["source_country_id"],))

                create_game_event(mission["source_country_id"], "espionage", "Mission Successful",
                                  f"Espionage mission '{mission['mission_type']}' succeeded!", turn)
            else:
                create_game_event(mission["source_country_id"], "espionage", "Mission Failed",
                                  f"Espionage mission '{mission['mission_type']}' failed.", turn)

            if was_caught:
                # Relationship damage
                from database import update_diplomatic_relation
                existing = query_one("""
                    SELECT relation_score FROM diplomatic_relations
                    WHERE (country1_id = ? AND country2_id = ?) OR (country1_id = ? AND country2_id = ?)
                """, (mission["source_country_id"], mission["target_country_id"],
                      mission["target_country_id"], mission["source_country_id"]))
                if existing:
                    new_score = existing["relation_score"] - 30
                else:
                    new_score = -30
                from database import update_diplomatic_relation
                update_diplomatic_relation(mission["source_country_id"], mission["target_country_id"],
                                          new_score, turn)
                create_game_event(mission["source_country_id"], "espionage_caught", "Spies Caught!",
                                  "Your espionage agents were caught! Diplomatic relations damaged!", turn)

    # ───────────── ACHIEVEMENTS ─────────────

    def _check_achievements(self, countries: list, turn: int):
        """Check and grant achievements."""
        for c in countries:
            cid = c["id"]
            companies = get_country_companies(cid)
            active_companies = len([co for co in companies if not co["is_bankrupt"]])
            mil_power = c["military_power"]

            if active_companies >= 1:
                grant_achievement(cid, "first_company", turn)
            if active_companies >= 10:
                grant_achievement(cid, "industrialist", turn)
            if mil_power > 100_000:
                grant_achievement(cid, "full_military", turn)
            if c["money"] >= 10_000_000_000:
                grant_achievement(cid, "billionaire", turn)
            if c["money"] >= 1_000_000_000_000:
                grant_achievement(cid, "trillionaire", turn)
            if c["population"] >= 100_000_000:
                grant_achievement(cid, "pop_100m", turn)

            wars_won = query_one("SELECT COUNT(*) as cnt FROM wars WHERE winner_id = ?", (cid,))
            if wars_won and wars_won["cnt"] >= 1:
                grant_achievement(cid, "first_war", turn)
            if wars_won and wars_won["cnt"] >= 5:
                grant_achievement(cid, "conqueror", turn)

            researched = query_one("SELECT COUNT(*) as cnt FROM country_technologies WHERE country_id = ? AND is_researched = 1", (cid,))
            if researched and researched["cnt"] >= 1:
                grant_achievement(cid, "first_tech", turn)
            if researched and researched["cnt"] >= 10:
                grant_achievement(cid, "tech_master", turn)

            # Nuclear weapons
            nuke = query_one("SELECT is_researched FROM country_technologies WHERE country_id = ? AND tech_name = 'nuclear_weapons'", (cid,))
            if nuke and nuke["is_researched"]:
                grant_achievement(cid, "first_nuke", turn)

            trades = query_one("SELECT COUNT(*) as cnt FROM trade_agreements WHERE is_active = 1 AND (country1_id = ? OR country2_id = ?)", (cid, cid))
            if trades and trades["cnt"] >= 5:
                grant_achievement(cid, "diplomat", turn)

            black_count = get_black_market_count(cid)
            if black_count >= 20:
                grant_achievement(cid, "black_market_king", turn)

            esp_count = query_one("SELECT COUNT(*) as cnt FROM espionage_missions WHERE source_country_id = ? AND is_complete = 1", (cid,))
            if esp_count and esp_count["cnt"] >= 10:
                grant_achievement(cid, "espionage_master", turn)


# ───────────── PUBLIC INTERFACE ─────────────

def process_tick():
    """Public interface for game tick."""
    engine = GameEngine()
    return engine.process_tick()
