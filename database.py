"""
Database module using SQLite3 for World War Economy Simulator.
Synchronous access with thread-safe connections.
"""

import sqlite3
import json
from datetime import datetime
from contextlib import contextmanager
from typing import Optional, List, Dict, Any

from config import db_config


def get_connection() -> sqlite3.Connection:
    """Get a database connection."""
    conn = sqlite3.connect(db_config.PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


@contextmanager
def get_db():
    """Context manager for database connections."""
    conn = get_connection()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db():
    """Create all tables."""
    with get_db() as conn:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS players (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            telegram_id INTEGER UNIQUE NOT NULL,
            username TEXT,
            first_name TEXT,
            language TEXT DEFAULT 'en',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            is_admin INTEGER DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS countries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            player_id INTEGER REFERENCES players(id),
            government_type TEXT DEFAULT 'democracy',
            flag_emoji TEXT DEFAULT '🏳️',
            -- Economy
            money REAL DEFAULT 1000000000.0,
            gdp REAL DEFAULT 50000000000.0,
            gdp_growth REAL DEFAULT 0.02,
            debt REAL DEFAULT 0.0,
            inflation REAL DEFAULT 0.02,
            currency_value REAL DEFAULT 1.0,
            tax_rate REAL DEFAULT 0.20,
            central_bank_rate REAL DEFAULT 0.05,
            printed_money_total REAL DEFAULT 0.0,
            tax_income REAL DEFAULT 0.0,
            -- Population
            population INTEGER DEFAULT 10000000,
            population_growth REAL DEFAULT 0.001,
            employment_rate REAL DEFAULT 0.90,
            happiness INTEGER DEFAULT 50,
            food_supply INTEGER DEFAULT 80,
            housing INTEGER DEFAULT 60,
            internet_access INTEGER DEFAULT 40,
            healthcare INTEGER DEFAULT 50,
            education INTEGER DEFAULT 50,
            -- Military
            military_budget REAL DEFAULT 0.0,
            military_power REAL DEFAULT 0.0,
            mobilization_speed REAL DEFAULT 1.0,
            -- Diplomacy
            war_cooldown INTEGER DEFAULT 0,
            at_war_with TEXT,
            -- Tech
            technology_level REAL DEFAULT 1.0,
            research_points REAL DEFAULT 0.0,
            -- Infrastructure
            railway_level INTEGER DEFAULT 1,
            port_level INTEGER DEFAULT 1,
            airport_level INTEGER DEFAULT 1,
            road_level INTEGER DEFAULT 1,
            power_grid_level INTEGER DEFAULT 1,
            internet_infrastructure INTEGER DEFAULT 1,
            -- State
            is_alive INTEGER DEFAULT 1,
            turn_number INTEGER DEFAULT 0,
            last_tick TIMESTAMP,
            -- NEW SYSTEMS
            corruption REAL DEFAULT 0.05,
            stability REAL DEFAULT 0.8,
            approval_rating REAL DEFAULT 50.0,
            election_turn INTEGER DEFAULT 100,
            black_market_level INTEGER DEFAULT 0,
            strategic_oil_reserve REAL DEFAULT 0.0,
            strategic_food_reserve REAL DEFAULT 0.0,
            logistic_efficiency REAL DEFAULT 0.8,
            media_influence REAL DEFAULT 50.0,
            season INTEGER DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS country_resources (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            country_id INTEGER REFERENCES countries(id),
            resource_type TEXT NOT NULL,
            amount REAL DEFAULT 0.0,
            production_per_tick REAL DEFAULT 0.0,
            consumption_per_tick REAL DEFAULT 0.0,
            price REAL DEFAULT 100.0,
            UNIQUE(country_id, resource_type)
        );

        CREATE TABLE IF NOT EXISTS companies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            country_id INTEGER REFERENCES countries(id),
            name TEXT NOT NULL,
            company_type TEXT NOT NULL,
            category TEXT NOT NULL,
            is_government_owned INTEGER DEFAULT 0,
            value REAL DEFAULT 0.0,
            shares_total INTEGER DEFAULT 1000000,
            shares_available INTEGER DEFAULT 1000000,
            stock_price REAL DEFAULT 10.0,
            income REAL DEFAULT 0.0,
            expenses REAL DEFAULT 0.0,
            profit REAL DEFAULT 0.0,
            tax_paid REAL DEFAULT 0.0,
            employees INTEGER DEFAULT 0,
            factories INTEGER DEFAULT 1,
            production_capacity REAL DEFAULT 100.0,
            is_bankrupt INTEGER DEFAULT 0,
            age INTEGER DEFAULT 0,
            equipment_condition REAL DEFAULT 1.0,
            -- NEW COMPANY FEATURES
            specialization TEXT DEFAULT 'none',
            export_focus REAL DEFAULT 1.0,
            research_level INTEGER DEFAULT 0,
            price_multiplier REAL DEFAULT 1.0,
            government_subsidy REAL DEFAULT 0.0,
            total_invested REAL DEFAULT 0.0,
            quality_level REAL DEFAULT 1.0
        );

        CREATE TABLE IF NOT EXISTS stock_holdings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            country_id INTEGER REFERENCES countries(id),
            company_id INTEGER REFERENCES companies(id),
            shares_owned INTEGER DEFAULT 0,
            average_buy_price REAL DEFAULT 0.0,
            UNIQUE(country_id, company_id)
        );

        CREATE TABLE IF NOT EXISTS military_units (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            country_id INTEGER REFERENCES countries(id),
            unit_type TEXT NOT NULL,
            category TEXT NOT NULL,
            count INTEGER DEFAULT 0,
            tech_level REAL DEFAULT 1.0,
            total_maintenance REAL DEFAULT 0.0,
            total_fuel_use REAL DEFAULT 0.0,
            combat_strength REAL DEFAULT 0.0,
            equipment_age INTEGER DEFAULT 0,
            morale REAL DEFAULT 1.0,
            UNIQUE(country_id, unit_type)
        );

        CREATE TABLE IF NOT EXISTS transport_units (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            country_id INTEGER REFERENCES countries(id),
            unit_type TEXT NOT NULL,
            category TEXT NOT NULL,
            count INTEGER DEFAULT 0,
            total_capacity REAL DEFAULT 0.0,
            total_maintenance REAL DEFAULT 0.0,
            total_fuel_use REAL DEFAULT 0.0,
            UNIQUE(country_id, unit_type)
        );

        CREATE TABLE IF NOT EXISTS country_technologies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            country_id INTEGER REFERENCES countries(id),
            tech_name TEXT NOT NULL,
            is_researched INTEGER DEFAULT 0,
            research_progress REAL DEFAULT 0.0,
            research_required REAL DEFAULT 0.0,
            research_per_turn REAL DEFAULT 0.0,
            UNIQUE(country_id, tech_name)
        );

        CREATE TABLE IF NOT EXISTS trade_agreements (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            country1_id INTEGER REFERENCES countries(id),
            country2_id INTEGER REFERENCES countries(id),
            resource_type TEXT NOT NULL,
            price_per_unit REAL DEFAULT 100.0,
            amount_per_tick REAL DEFAULT 100.0,
            is_active INTEGER DEFAULT 1,
            created_turn INTEGER DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS sanctions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source_country_id INTEGER REFERENCES countries(id),
            target_country_id INTEGER REFERENCES countries(id),
            sanction_type TEXT NOT NULL,
            reason TEXT,
            created_turn INTEGER DEFAULT 0,
            is_active INTEGER DEFAULT 1
        );

        CREATE TABLE IF NOT EXISTS alliances (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            country1_id INTEGER REFERENCES countries(id),
            country2_id INTEGER REFERENCES countries(id),
            is_active INTEGER DEFAULT 1,
            created_turn INTEGER DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS wars (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            attacker_id INTEGER REFERENCES countries(id),
            defender_id INTEGER REFERENCES countries(id),
            start_turn INTEGER DEFAULT 0,
            end_turn INTEGER,
            winner_id INTEGER REFERENCES countries(id),
            is_active INTEGER DEFAULT 1,
            war_name TEXT DEFAULT 'Unnamed War',
            casualties_attacker INTEGER DEFAULT 0,
            casualties_defender INTEGER DEFAULT 0,
            cost_attacker REAL DEFAULT 0.0,
            cost_defender REAL DEFAULT 0.0
        );

        CREATE TABLE IF NOT EXISTS battle_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            war_id INTEGER REFERENCES wars(id),
            turn INTEGER,
            attacker_strength REAL,
            defender_strength REAL,
            attacker_losses INTEGER DEFAULT 0,
            defender_losses INTEGER DEFAULT 0,
            result TEXT,
            description TEXT
        );

        CREATE TABLE IF NOT EXISTS construction_projects (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            country_id INTEGER REFERENCES countries(id),
            project_type TEXT NOT NULL,
            project_name TEXT NOT NULL,
            total_cost REAL,
            paid_so_far REAL DEFAULT 0.0,
            turns_remaining INTEGER,
            extra_data TEXT,
            is_complete INTEGER DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS game_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            country_id INTEGER REFERENCES countries(id),
            event_type TEXT NOT NULL,
            title TEXT NOT NULL,
            description TEXT NOT NULL,
            turn INTEGER DEFAULT 0,
            is_read INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS game_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            action TEXT NOT NULL,
            actor_id INTEGER,
            details TEXT,
            turn INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS game_state (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            current_turn INTEGER DEFAULT 0,
            is_paused INTEGER DEFAULT 0,
            game_start TIMESTAMP,
            last_tick TIMESTAMP,
            global_inflation REAL DEFAULT 0.0,
            global_oil_price REAL DEFAULT 80.0,
            global_food_index REAL DEFAULT 100.0,
            current_season INTEGER DEFAULT 0,
            active_world_event TEXT,
            world_event_turns_left INTEGER DEFAULT 0
        );

        -- NEW SYSTEM TABLES
        CREATE TABLE IF NOT EXISTS espionage_missions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source_country_id INTEGER REFERENCES countries(id),
            target_country_id INTEGER REFERENCES countries(id),
            mission_type TEXT NOT NULL,
            start_turn INTEGER,
            end_turn INTEGER,
            is_complete INTEGER DEFAULT 0,
            was_successful INTEGER DEFAULT 0,
            result_data TEXT
        );

        CREATE TABLE IF NOT EXISTS achievements (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            country_id INTEGER REFERENCES countries(id),
            achievement_key TEXT NOT NULL,
            earned_turn INTEGER,
            UNIQUE(country_id, achievement_key)
        );

        CREATE TABLE IF NOT EXISTS black_market_transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            country_id INTEGER REFERENCES countries(id),
            item_type TEXT NOT NULL,
            cost REAL,
            turn INTEGER,
            was_caught INTEGER DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS diplomatic_relations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            country1_id INTEGER REFERENCES countries(id),
            country2_id INTEGER REFERENCES countries(id),
            relation_score REAL DEFAULT 0.0,
            last_interaction_turn INTEGER DEFAULT 0,
            UNIQUE(country1_id, country2_id)
        );

        CREATE TABLE IF NOT EXISTS country_laws (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            country_id INTEGER REFERENCES countries(id),
            law_name TEXT NOT NULL,
            law_type TEXT NOT NULL,
            effect_json TEXT DEFAULT '{}',
            enacted_turn INTEGER DEFAULT 0,
            is_active INTEGER DEFAULT 1
        );

        -- Trade offers table
        CREATE TABLE IF NOT EXISTS trade_offers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sender_id INTEGER REFERENCES countries(id),
            receiver_id INTEGER REFERENCES countries(id),
            resource_type TEXT NOT NULL,
            quantity REAL NOT NULL,
            price_per_unit REAL NOT NULL,
            duration INTEGER DEFAULT 12,
            payment_type TEXT DEFAULT 'monthly',
            status TEXT DEFAULT 'pending',
            created_turn INTEGER DEFAULT 0,
            UNIQUE(sender_id, receiver_id, resource_type)
        );

        -- Intelligence operations table
        CREATE TABLE IF NOT EXISTS intel_operations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            spy_country_id INTEGER REFERENCES countries(id),
            target_country_id INTEGER REFERENCES countries(id),
            operation_type TEXT NOT NULL,
            start_turn INTEGER,
            end_turn INTEGER,
            is_complete INTEGER DEFAULT 0,
            was_successful INTEGER DEFAULT 0,
            was_caught INTEGER DEFAULT 0,
            result_data TEXT
        );

        -- Market prices history
        CREATE TABLE IF NOT EXISTS market_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            resource_type TEXT NOT NULL,
            price REAL NOT NULL,
            turn INTEGER NOT NULL
        );

        -- Trade routes (for logistics)
        CREATE TABLE IF NOT EXISTS trade_routes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            country1_id INTEGER REFERENCES countries(id),
            country2_id INTEGER REFERENCES countries(id),
            transport_type TEXT NOT NULL,
            capacity REAL DEFAULT 0.0,
            risk_level REAL DEFAULT 0.05,
            is_active INTEGER DEFAULT 1,
            UNIQUE(country1_id, country2_id, transport_type)
        );
        """)


def sync_technologies():
    """Ensure all countries have all technologies from config. Adds missing ones."""
    from config import TECHNOLOGIES
    countries = query_all("SELECT id FROM countries")
    for country in countries:
        existing = query_all("SELECT tech_name FROM country_technologies WHERE country_id = ?",
                           (country["id"],))
        existing_names = {t["tech_name"] for t in existing}
        for tech_name, tech_data in TECHNOLOGIES.items():
            if tech_name not in existing_names:
                execute(
                    "INSERT INTO country_technologies (country_id, tech_name, research_required) VALUES (?, ?, ?)",
                    (country["id"], tech_name, tech_data["turns"] * 100)
                )


# ───────────────────────── HELPER FUNCTIONS ─────────────────────────

def dict_from_row(row) -> dict:
    """Convert sqlite3.Row to dict."""
    if row is None:
        return None
    return dict(row)


def query_one(sql: str, params: tuple = ()) -> Optional[dict]:
    """Execute query and return single row as dict."""
    with get_db() as conn:
        row = conn.execute(sql, params).fetchone()
        return dict_from_row(row)


def query_all(sql: str, params: tuple = ()) -> List[dict]:
    """Execute query and return all rows as list of dicts."""
    with get_db() as conn:
        rows = conn.execute(sql, params).fetchall()
        return [dict(r) for r in rows]


def execute(sql: str, params: tuple = ()):
    """Execute a write query."""
    with get_db() as conn:
        conn.execute(sql, params)


def executemany(sql: str, params_list: list):
    """Execute a write query with many parameter sets."""
    with get_db() as conn:
        conn.executemany(sql, params_list)


# ───────────────────────── PLAYER FUNCTIONS ─────────────────────────

def get_or_create_player(telegram_id: int, username: str = None, first_name: str = None) -> dict:
    """Get or create a player."""
    player = query_one("SELECT * FROM players WHERE telegram_id = ?", (telegram_id,))
    if not player:
        execute(
            "INSERT INTO players (telegram_id, username, first_name) VALUES (?, ?, ?)",
            (telegram_id, username, first_name)
        )
        player = query_one("SELECT * FROM players WHERE telegram_id = ?", (telegram_id,))
    return player


def get_player_language(telegram_id: int) -> str:
    """Get player's language preference."""
    player = query_one("SELECT language FROM players WHERE telegram_id = ?", (telegram_id,))
    return player["language"] if player else "en"


def set_player_language(telegram_id: int, lang: str):
    """Set player's language preference."""
    execute("UPDATE players SET language = ? WHERE telegram_id = ?", (lang, telegram_id))


# ───────────────────────── COUNTRY FUNCTIONS ─────────────────────────

def get_country_by_player(telegram_id: int) -> Optional[dict]:
    """Get country for a player."""
    return query_one("""
        SELECT c.* FROM countries c
        JOIN players p ON c.player_id = p.id
        WHERE p.telegram_id = ?
    """, (telegram_id,))


def get_country_by_id(country_id: int) -> Optional[dict]:
    """Get country by ID."""
    return query_one("SELECT * FROM countries WHERE id = ?", (country_id,))


def get_all_countries() -> List[dict]:
    """Get all alive countries."""
    return query_all("SELECT * FROM countries WHERE is_alive = 1")


def create_country(player_id: int, name: str, gov_type: str = "democracy") -> dict:
    """Create a new country with starting data."""
    from config import STARTING_RESOURCES, MILITARY_UNITS, TRANSPORT_UNITS, TECHNOLOGIES, game_config

    with get_db() as conn:
        cursor = conn.execute("""
            INSERT INTO countries (player_id, name, government_type, money, population, election_turn)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (player_id, name, gov_type, game_config.STARTING_MONEY, game_config.STARTING_POPULATION, game_config.ELECTION_INTERVAL))
        country_id = cursor.lastrowid

        # Add starting resources
        for res_type, data in STARTING_RESOURCES.items():
            conn.execute(
                "INSERT INTO country_resources (country_id, resource_type, amount, production_per_tick, consumption_per_tick, price) VALUES (?, ?, ?, ?, ?, ?)",
                (country_id, res_type, data["amount"], data["production"], data["consumption"], 100.0)
            )

        # Add starting technologies (locked)
        for tech_name, tech_data in TECHNOLOGIES.items():
            conn.execute(
                "INSERT INTO country_technologies (country_id, tech_name, research_required) VALUES (?, ?, ?)",
                (country_id, tech_name, tech_data["turns"] * 100)
            )

        # Add starting military units (0 of each)
        for unit_type, unit_data in MILITARY_UNITS.items():
            conn.execute(
                "INSERT INTO military_units (country_id, unit_type, category) VALUES (?, ?, ?)",
                (country_id, unit_type, unit_data["category"])
            )

        # Add starting transport units (0 of each)
        for unit_type, unit_data in TRANSPORT_UNITS.items():
            conn.execute(
                "INSERT INTO transport_units (country_id, unit_type, category) VALUES (?, ?, ?)",
                (country_id, unit_type, unit_data["category"])
            )

    return get_country_by_id(country_id)


# ───────────────────────── RESOURCE FUNCTIONS ─────────────────────────

def get_country_resources(country_id: int) -> List[dict]:
    """Get all resources for a country."""
    return query_all("SELECT * FROM country_resources WHERE country_id = ?", (country_id,))


def get_resource(country_id: int, resource_type: str) -> Optional[dict]:
    """Get a single resource for a country."""
    return query_one("SELECT * FROM country_resources WHERE country_id = ? AND resource_type = ?",
                     (country_id, resource_type))


def update_resource(country_id: int, resource_type: str, **kwargs):
    """Update a resource's fields."""
    set_clause = ", ".join(f"{k} = ?" for k in kwargs)
    values = list(kwargs.values()) + [country_id, resource_type]
    execute(f"UPDATE country_resources SET {set_clause} WHERE country_id = ? AND resource_type = ?", tuple(values))


def check_resources(country_id: int, requirements: dict) -> tuple:
    """
    Check if a country has enough resources.
    Returns (has_enough, missing_resources_dict).
    """
    if not requirements:
        return True, {}
    missing = {}
    for res_type, amount in requirements.items():
        res = get_resource(country_id, res_type)
        current = res["amount"] if res else 0
        if current < amount:
            missing[res_type] = amount - current
    return (len(missing) == 0, missing)


def deduct_resources(country_id: int, requirements: dict):
    """Deduct resources from a country."""
    for res_type, amount in requirements.items():
        execute("UPDATE country_resources SET amount = amount - ? WHERE country_id = ? AND resource_type = ?",
                (amount, country_id, res_type))


# ───────────────────────── COMPANY FUNCTIONS ─────────────────────────

def get_country_companies(country_id: int) -> List[dict]:
    """Get all companies for a country."""
    return query_all("SELECT * FROM companies WHERE country_id = ?", (country_id,))


def create_company(country_id: int, name: str, company_type: str, category: str,
                   value: float, employees: int, factories: int, is_gov: bool = False) -> int:
    """Create a company."""
    with get_db() as conn:
        cursor = conn.execute("""
            INSERT INTO companies (country_id, name, company_type, category, is_government_owned, value, employees, factories, total_invested)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (country_id, name, company_type, category, int(is_gov), value, employees, factories, value))
        return cursor.lastrowid


def update_company(company_id: int, **kwargs):
    """Update a company's fields."""
    set_clause = ", ".join(f"{k} = ?" for k in kwargs)
    values = list(kwargs.values()) + [company_id]
    execute(f"UPDATE companies SET {set_clause} WHERE id = ?", tuple(values))


def get_company(company_id: int) -> Optional[dict]:
    """Get a company by ID."""
    return query_one("SELECT * FROM companies WHERE id = ?", (company_id,))


def sell_company(country_id: int, company_id: int) -> Optional[float]:
    """Sell a company. Returns sale price or None if invalid."""
    company = get_company(company_id)
    if not company or company["country_id"] != country_id or company["is_bankrupt"]:
        return None
    # Sell at 70% of current value
    sale_price = company["value"] * 0.7
    execute("DELETE FROM companies WHERE id = ?", (company_id,))
    return sale_price


def upgrade_company_factories(company_id: int, cost: float) -> bool:
    """Add one factory to a company."""
    company = get_company(company_id)
    if not company:
        return False
    update_company(company_id, factories=company["factories"] + 1)
    return True


def upgrade_company_capacity(company_id: int, cost: float) -> bool:
    """Increase production capacity by 25%."""
    company = get_company(company_id)
    if not company:
        return False
    new_capacity = company["production_capacity"] * 1.25
    update_company(company_id, production_capacity=new_capacity)
    return True


def invest_in_company(company_id: int, amount: float) -> bool:
    """Invest capital in company."""
    company = get_company(company_id)
    if not company:
        return False
    new_value = company["value"] + amount
    new_capacity = company["production_capacity"] * (1 + amount / company["value"] * 0.1)
    update_company(company_id, value=new_value, production_capacity=new_capacity,
                   total_invested=company["total_invested"] + amount)
    return True


def subsidy_company(company_id: int, amount: float) -> bool:
    """Government subsidy."""
    company = get_company(company_id)
    if not company:
        return False
    update_company(company_id, value=company["value"] + amount,
                   government_subsidy=company["government_subsidy"] + amount)
    return True


def nationalize_company(company_id: int) -> bool:
    """Take over a private company."""
    company = get_company(company_id)
    if not company:
        return False
    update_company(company_id, is_government_owned=1)
    return True


def specialize_company(company_id: int, spec_type: str) -> bool:
    """Specialize a company. spec_type: quality, export, volume, tech"""
    company = get_company(company_id)
    if not company:
        return False
    update_company(company_id, specialization=spec_type)
    return True


def set_company_price(company_id: int, price_multiplier: float) -> bool:
    """Set company price multiplier (0.5 to 2.0)."""
    price_multiplier = max(0.5, min(2.0, price_multiplier))
    update_company(company_id, price_multiplier=price_multiplier)
    return True


def hire_employees(company_id: int, count: int) -> bool:
    """Hire more employees."""
    company = get_company(company_id)
    if not company:
        return False
    update_company(company_id, employees=company["employees"] + count)
    return True


def fire_employees(company_id: int, count: int) -> bool:
    """Fire employees."""
    company = get_company(company_id)
    if not company:
        return False
    new_employees = max(0, company["employees"] - count)
    update_company(company_id, employees=new_employees)
    return True


def upgrade_company_research(company_id: int, cost: float) -> bool:
    """Upgrade company research level."""
    company = get_company(company_id)
    if not company:
        return False
    update_company(company_id, research_level=company["research_level"] + 1)
    return True


# ───────────────────────── MILITARY FUNCTIONS ─────────────────────────

def get_country_military(country_id: int) -> List[dict]:
    """Get military units for a country."""
    return query_all("SELECT * FROM military_units WHERE country_id = ? AND count > 0", (country_id,))


def get_military_unit(country_id: int, unit_type: str) -> Optional[dict]:
    """Get a specific military unit."""
    return query_one("SELECT * FROM military_units WHERE country_id = ? AND unit_type = ?", (country_id, unit_type))


def update_military_unit(country_id: int, unit_type: str, **kwargs):
    """Update a military unit."""
    set_clause = ", ".join(f"{k} = ?" for k in kwargs)
    values = list(kwargs.values()) + [country_id, unit_type]
    execute(f"UPDATE military_units SET {set_clause} WHERE country_id = ? AND unit_type = ?", tuple(values))


# ───────────────────────── TRANSPORT FUNCTIONS ─────────────────────────

def get_country_transport(country_id: int) -> List[dict]:
    """Get transport units for a country."""
    return query_all("SELECT * FROM transport_units WHERE country_id = ?", (country_id,))


def get_transport_unit(country_id: int, unit_type: str) -> Optional[dict]:
    """Get a specific transport unit."""
    return query_one("SELECT * FROM transport_units WHERE country_id = ? AND unit_type = ?", (country_id, unit_type))


def update_transport_unit(country_id: int, unit_type: str, **kwargs):
    """Update a transport unit."""
    set_clause = ", ".join(f"{k} = ?" for k in kwargs)
    values = list(kwargs.values()) + [country_id, unit_type]
    execute(f"UPDATE transport_units SET {set_clause} WHERE country_id = ? AND unit_type = ?", tuple(values))


# ───────────────────────── TECHNOLOGY FUNCTIONS ─────────────────────────

def get_country_technologies(country_id: int) -> List[dict]:
    """Get technologies for a country."""
    return query_all("SELECT * FROM country_technologies WHERE country_id = ?", (country_id,))


def update_technology(country_id: int, tech_name: str, **kwargs):
    """Update a technology."""
    set_clause = ", ".join(f"{k} = ?" for k in kwargs)
    values = list(kwargs.values()) + [country_id, tech_name]
    execute(f"UPDATE country_technologies SET {set_clause} WHERE country_id = ? AND tech_name = ?", tuple(values))


# ───────────────────────── WAR FUNCTIONS ─────────────────────────

def get_active_wars(country_id: int) -> List[dict]:
    """Get active wars for a country."""
    return query_all("""
        SELECT w.*, a.name as attacker_name, d.name as defender_name
        FROM wars w
        JOIN countries a ON w.attacker_id = a.id
        JOIN countries d ON w.defender_id = d.id
        WHERE w.is_active = 1 AND (w.attacker_id = ? OR w.defender_id = ?)
    """, (country_id, country_id))


def create_war(attacker_id: int, defender_id: int, name: str, turn: int) -> int:
    """Create a new war."""
    with get_db() as conn:
        cursor = conn.execute(
            "INSERT INTO wars (attacker_id, defender_id, start_turn, war_name) VALUES (?, ?, ?, ?)",
            (attacker_id, defender_id, turn, name)
        )
        return cursor.lastrowid


def end_war(war_id: int, winner_id: int, turn: int):
    """End a war."""
    execute("UPDATE wars SET is_active = 0, winner_id = ?, end_turn = ? WHERE id = ?", (winner_id, turn, war_id))


def create_battle_log(war_id: int, turn: int, atk_str: float, def_str: float,
                      atk_losses: int, def_losses: int, result: str, desc: str):
    """Log a battle."""
    execute("""
        INSERT INTO battle_logs (war_id, turn, attacker_strength, defender_strength, attacker_losses, defender_losses, result, description)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (war_id, turn, atk_str, def_str, atk_losses, def_losses, result, desc))


# ───────────────────────── TRADE / SANCTIONS ─────────────────────────

def get_country_trades(country_id: int) -> List[dict]:
    """Get trade agreements for a country."""
    return query_all("""
        SELECT t.*, c1.name as country1_name, c2.name as country2_name
        FROM trade_agreements t
        JOIN countries c1 ON t.country1_id = c1.id
        JOIN countries c2 ON t.country2_id = c2.id
        WHERE t.is_active = 1 AND (t.country1_id = ? OR t.country2_id = ?)
    """, (country_id, country_id))


def get_country_sanctions(country_id: int) -> List[dict]:
    """Get sanctions against a country."""
    return query_all("""
        SELECT s.*, c.name as source_name
        FROM sanctions s
        JOIN countries c ON s.source_country_id = c.id
        WHERE s.target_country_id = ? AND s.is_active = 1
    """, (country_id,))


# ───────────────────────── ESPIONAGE ─────────────────────────

def create_espionage_mission(source_id: int, target_id: int, mission_type: str, start_turn: int, end_turn: int) -> int:
    """Create an espionage mission."""
    with get_db() as conn:
        cursor = conn.execute(
            "INSERT INTO espionage_missions (source_country_id, target_country_id, mission_type, start_turn, end_turn) VALUES (?, ?, ?, ?, ?)",
            (source_id, target_id, mission_type, start_turn, end_turn)
        )
        return cursor.lastrowid


def get_active_espionage(country_id: int) -> List[dict]:
    """Get active espionage missions for a country."""
    return query_all("""
        SELECT e.*, c1.name as source_name, c2.name as target_name
        FROM espionage_missions e
        JOIN countries c1 ON e.source_country_id = c1.id
        JOIN countries c2 ON e.target_country_id = c2.id
        WHERE e.is_complete = 0 AND (e.source_country_id = ? OR e.target_country_id = ?)
    """, (country_id, country_id))


def complete_espionage(mission_id: int, was_successful: bool, result_data: str = ""):
    """Mark espionage mission as complete."""
    execute("UPDATE espionage_missions SET is_complete = 1, was_successful = ?, result_data = ? WHERE id = ?",
            (int(was_successful), result_data, mission_id))


# ───────────────────────── ACHIEVEMENTS ─────────────────────────

def grant_achievement(country_id: int, achievement_key: str, turn: int):
    """Grant an achievement to a country."""
    existing = query_one("SELECT id FROM achievements WHERE country_id = ? AND achievement_key = ?",
                         (country_id, achievement_key))
    if not existing:
        execute("INSERT INTO achievements (country_id, achievement_key, earned_turn) VALUES (?, ?, ?)",
                (country_id, achievement_key, turn))


def get_country_achievements(country_id: int) -> List[dict]:
    """Get all achievements for a country."""
    return query_all("SELECT * FROM achievements WHERE country_id = ?", (country_id,))


# ───────────────────────── BLACK MARKET ─────────────────────────

def add_black_market_transaction(country_id: int, item_type: str, cost: float, turn: int, was_caught: bool):
    """Record a black market transaction."""
    execute("INSERT INTO black_market_transactions (country_id, item_type, cost, turn, was_caught) VALUES (?, ?, ?, ?, ?)",
            (country_id, item_type, cost, turn, int(was_caught)))


def get_black_market_count(country_id: int) -> int:
    """Count black market transactions."""
    row = query_one("SELECT COUNT(*) as cnt FROM black_market_transactions WHERE country_id = ?", (country_id,))
    return row["cnt"] if row else 0


# ───────────────────────── DIPLOMATIC RELATIONS ─────────────────────────

def get_diplomatic_relation(country1_id: int, country2_id: int) -> Optional[dict]:
    """Get diplomatic relation between two countries."""
    return query_one("""
        SELECT * FROM diplomatic_relations
        WHERE (country1_id = ? AND country2_id = ?) OR (country1_id = ? AND country2_id = ?)
    """, (country1_id, country2_id, country2_id, country1_id))


def update_diplomatic_relation(country1_id: int, country2_id: int, score: float, turn: int):
    """Update diplomatic relation score."""
    existing = get_diplomatic_relation(country1_id, country2_id)
    if existing:
        execute("UPDATE diplomatic_relations SET relation_score = ?, last_interaction_turn = ? WHERE id = ?",
                (score, turn, existing["id"]))
    else:
        execute("INSERT INTO diplomatic_relations (country1_id, country2_id, relation_score, last_interaction_turn) VALUES (?, ?, ?, ?)",
                (country1_id, country2_id, score, turn))


# ───────────────────────── GAME STATE ─────────────────────────

def get_game_state() -> Optional[dict]:
    """Get the global game state."""
    return query_one("SELECT * FROM game_state WHERE id = 1")


def create_game_state():
    """Create initial game state."""
    execute("INSERT OR IGNORE INTO game_state (id, current_turn, game_start) VALUES (1, 0, ?)",
            (datetime.utcnow().isoformat(),))


def update_game_state(**kwargs):
    """Update game state."""
    set_clause = ", ".join(f"{k} = ?" for k in kwargs)
    values = list(kwargs.values())
    execute(f"UPDATE game_state SET {set_clause} WHERE id = 1", tuple(values))


# ───────────────────────── CONSTRUCTION ─────────────────────────

def get_active_projects(country_id: int) -> List[dict]:
    """Get active construction projects."""
    return query_all("SELECT * FROM construction_projects WHERE country_id = ? AND is_complete = 0", (country_id,))


def create_construction_project(country_id: int, project_type: str, project_name: str,
                                total_cost: float, turns: int, extra_data: str = None) -> int:
    """Create a construction project."""
    with get_db() as conn:
        cursor = conn.execute(
            "INSERT INTO construction_projects (country_id, project_type, project_name, total_cost, turns_remaining, extra_data) VALUES (?, ?, ?, ?, ?, ?)",
            (country_id, project_type, project_name, total_cost, turns, extra_data)
        )
        return cursor.lastrowid


def complete_project(project_id: int):
    """Mark a project as complete."""
    execute("UPDATE construction_projects SET is_complete = 1, turns_remaining = 0 WHERE id = ?", (project_id,))


# ───────────────────────── EVENTS ─────────────────────────

def create_game_event(country_id: int, event_type: str, title: str, description: str, turn: int):
    """Create a game event."""
    execute("INSERT INTO game_events (country_id, event_type, title, description, turn) VALUES (?, ?, ?, ?, ?)",
            (country_id, event_type, title, description, turn))


def get_country_events(country_id: int, limit: int = 10) -> List[dict]:
    """Get recent events for a country."""
    return query_all("SELECT * FROM game_events WHERE country_id = ? ORDER BY created_at DESC LIMIT ?",
                     (country_id, limit))


# ───────────────────────── STATISTICS ─────────────────────────

def get_top_countries_by_gdp(limit: int = 10) -> List[dict]:
    """Get top countries by GDP."""
    return query_all("SELECT * FROM countries WHERE is_alive = 1 ORDER BY gdp DESC LIMIT ?", (limit,))


def get_top_countries_by_military(limit: int = 10) -> List[dict]:
    """Get top countries by military power."""
    return query_all("SELECT * FROM countries WHERE is_alive = 1 ORDER BY military_power DESC LIMIT ?", (limit,))
