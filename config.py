"""
Configuration module for World War Economy Simulator Bot.
Loads environment variables and provides game configuration constants.
"""

import os
from dataclasses import dataclass, field
from typing import Dict, List
from dotenv import load_dotenv

load_dotenv()


@dataclass
class BotConfig:
    """Bot and API configuration."""
    TOKEN: str = os.getenv("BOT_TOKEN", "")
    ADMIN_IDS: List[int] = field(default_factory=lambda: [
        int(x) for x in os.getenv("ADMIN_IDS", "").split(",") if x.strip()
    ])


@dataclass
class DatabaseConfig:
    """SQLite database configuration."""
    PATH: str = os.getenv("DATABASE_PATH", "game.db")


@dataclass
class GameConfig:
    """Core game balance constants."""
    TICK_INTERVAL_MINUTES: int = 30
    STARTING_MONEY: float = 1_000_000_000.0
    STARTING_POPULATION: int = 20_000_000
    BASE_TAX_RATE: float = 0.15
    INFLATION_RATE_PER_PRINT: float = 0.05
    POPULATION_GROWTH_BASE: float = 0.001
    MAX_HAPPINESS: int = 100
    MIN_HAPPINESS: int = 0
    WAR_COOLDOWN_TURNS: int = 48
    PEACE_TREATY_MIN_TURNS: int = 24
    STOCK_MARKET_TAX: float = 0.02
    COMPANY_TAX_RATE: float = 0.25
    RESOURCE_BASE_PRICE: float = 100.0
    MILITARY_MAINTENANCE_RATIO: float = 0.10
    MAX_DEBT_RATIO: float = 2.0
    BANKRUPTCY_THRESHOLD: float = -100_000_000.0
    # New systems
    CORRUPTION_BASE: float = 0.05
    ESPIONAGE_COST: float = 10_000_000
    ELECTION_INTERVAL: int = 100  # turns
    BLACK_MARKET_TAX: float = 0.40
    DISASTER_CHANCE: float = 0.02  # 2% per tick
    SEASON_LENGTH: int = 12  # ticks per season


# Starting resources for each country (amount, production_per_tick)
STARTING_RESOURCES: Dict[str, Dict] = {
    "oil":         {"amount": 5000, "production": 100, "consumption": 80},
    "natural_gas": {"amount": 4000, "production": 80,  "consumption": 60},
    "coal":        {"amount": 6000, "production": 120, "consumption": 90},
    "uranium":     {"amount": 200,  "production": 5,   "consumption": 2},
    "iron":        {"amount": 8000, "production": 200, "consumption": 150},
    "gold":        {"amount": 500,  "production": 10,  "consumption": 5},
    "rare_minerals":{"amount":300,  "production": 8,   "consumption": 4},
    "steel":       {"amount": 2000, "production": 50,  "consumption": 40},
    "food":        {"amount": 10000,"production": 300, "consumption": 250},
    "electronics": {"amount": 500,  "production": 20,  "consumption": 15},
    "vehicles":    {"amount": 200,  "production": 10,  "consumption": 8},
    "weapons":     {"amount": 100,  "production": 5,   "consumption": 3},
    "luxury_goods":{"amount": 100,  "production": 5,   "consumption": 3},
    "machinery":   {"amount": 300,  "production": 15,  "consumption": 10},
}

# Company type templates
COMPANY_TYPES: Dict[str, Dict] = {
    "oil_company":      {"base_cost": 50_000_000, "base_employees": 5000,  "category": "energy"},
    "gas_company":      {"base_cost": 40_000_000, "base_employees": 4000,  "category": "energy"},
    "mining_company":   {"base_cost": 30_000_000, "base_employees": 3000,  "category": "energy"},
    "power_plant":      {"base_cost": 60_000_000, "base_employees": 2000,  "category": "energy"},
    "solar_energy":     {"base_cost": 40_000_000, "base_employees": 1000,  "category": "energy"},
    "wind_energy":      {"base_cost": 35_000_000, "base_employees": 800,   "category": "energy"},
    "nuclear_plant":    {"base_cost": 200_000_000,"base_employees": 3000,  "category": "energy"},
    "steel_company":    {"base_cost": 45_000_000, "base_employees": 6000,  "category": "industrial"},
    "cement_company":   {"base_cost": 20_000_000, "base_employees": 2500,  "category": "industrial"},
    "manufacturing":    {"base_cost": 35_000_000, "base_employees": 4000,  "category": "industrial"},
    "machinery_company": {"base_cost":40_000_000, "base_employees": 3500,  "category": "industrial"},
    "tech_software":    {"base_cost": 25_000_000, "base_employees": 2000,  "category": "technology"},
    "tech_hardware":    {"base_cost": 50_000_000, "base_employees": 3000,  "category": "technology"},
    "tech_ai":          {"base_cost": 60_000_000, "base_employees": 1500,  "category": "technology"},
    "electronics":      {"base_cost": 40_000_000, "base_employees": 3500,  "category": "technology"},
    "aircraft_factory": {"base_cost": 150_000_000,"base_employees": 8000,  "category": "military"},
    "drone_factory":    {"base_cost": 80_000_000, "base_employees": 4000,  "category": "military"},
    "military_equipment":{"base_cost":100_000_000,"base_employees": 5000,  "category": "military"},
    "bank":             {"base_cost": 80_000_000, "base_employees": 2000,  "category": "financial"},
    "insurance_company": {"base_cost":30_000_000, "base_employees": 1500,  "category": "financial"},
    "investment_fund":  {"base_cost": 50_000_000, "base_employees": 500,   "category": "financial"},
}

# Military unit templates
MILITARY_UNITS: Dict[str, Dict] = {
    "soldier":          {"cost": 50_000,      "maintenance": 500,   "fuel": 0,     "strength": 1,   "category": "land", "tech": 0},
    "tank":             {"cost": 5_000_000,   "maintenance": 50_000,"fuel": 200,   "strength": 50,  "category": "land", "tech": 20},
    "armored_vehicle":  {"cost": 2_000_000,   "maintenance": 20_000,"fuel": 80,    "strength": 20,  "category": "land", "tech": 10},
    "apc":              {"cost": 1_500_000,   "maintenance": 15_000,"fuel": 60,    "strength": 15,  "category": "land", "tech": 10},
    "artillery":        {"cost": 3_000_000,   "maintenance": 30_000,"fuel": 0,     "strength": 40,  "category": "land", "tech": 15},
    "fighter":          {"cost": 50_000_000,  "maintenance": 200_000,"fuel": 1000, "strength": 100, "category": "air", "tech": 40},
    "bomber":           {"cost": 80_000_000,  "maintenance": 300_000,"fuel": 2000, "strength": 150, "category": "air", "tech": 50},
    "drone":            {"cost": 10_000_000,  "maintenance": 50_000, "fuel": 50,   "strength": 30,  "category": "air", "tech": 30},
    "tanker_aircraft":  {"cost": 60_000_000,  "maintenance": 250_000,"fuel": 1500, "strength": 10,  "category": "air", "tech": 45},
    "helicopter":       {"cost": 15_000_000,  "maintenance": 80_000, "fuel": 300,  "strength": 25,  "category": "air", "tech": 25},
    "aircraft_carrier":{"cost": 500_000_000, "maintenance": 500_000,"fuel": 3000, "strength": 200, "category": "sea", "tech": 60},
    "destroyer":        {"cost": 100_000_000, "maintenance": 150_000,"fuel": 800,  "strength": 80,  "category": "sea", "tech": 40},
    "frigate":          {"cost": 60_000_000,  "maintenance": 100_000,"fuel": 500,  "strength": 50,  "category": "sea", "tech": 35},
    "submarine":        {"cost": 120_000_000, "maintenance": 180_000,"fuel": 400,  "strength": 90,  "category": "sea", "tech": 50},
    "warship":          {"cost": 80_000_000,  "maintenance": 120_000,"fuel": 600,  "strength": 60,  "category": "sea", "tech": 35},
    "ballistic_missile":{"cost": 30_000_000,  "maintenance": 10_000, "fuel": 0,    "strength": 120, "category": "missile", "tech": 55},
    "cruise_missile":   {"cost": 15_000_000,  "maintenance": 5_000,  "fuel": 0,    "strength": 60,  "category": "missile", "tech": 40},
    "icbm":             {"cost": 200_000_000, "maintenance": 50_000, "fuel": 0,    "strength": 500, "category": "missile", "tech": 80},
}

# Technology tree
TECHNOLOGIES: Dict[str, Dict] = {
    "basic_industry":      {"cost": 10_000_000,  "turns": 5,  "prereqs": [],                    "effects": {"industrial_output": 0.1}},
    "advanced_mining":     {"cost": 15_000_000,  "turns": 6,  "prereqs": ["basic_industry"],     "effects": {"mining_output": 0.15}},
    "oil_refining":        {"cost": 20_000_000,  "turns": 8,  "prereqs": ["basic_industry"],     "effects": {"oil_processing": 0.2}},
    "steel_processing":    {"cost": 25_000_000,  "turns": 10, "prereqs": ["basic_industry"],     "effects": {"steel_output": 0.2}},
    "basic_computing":     {"cost": 30_000_000,  "turns": 12, "prereqs": [],                    "effects": {"tech_research_speed": 0.1}},
    "internet":            {"cost": 40_000_000,  "turns": 15, "prereqs": ["basic_computing"],    "effects": {"happiness": 5, "trade_bonus": 0.1}},
    "advanced_computing":  {"cost": 50_000_000,  "turns": 18, "prereqs": ["basic_computing"],    "effects": {"tech_research_speed": 0.2}},
    "ai_research":         {"cost": 80_000_000,  "turns": 25, "prereqs": ["advanced_computing"], "effects": {"all_output": 0.1}},
    "basic_weapons":       {"cost": 20_000_000,  "turns": 8,  "prereqs": ["basic_industry"],     "effects": {"military_strength": 0.1}},
    "armor_tech":          {"cost": 35_000_000,  "turns": 12, "prereqs": ["basic_weapons", "steel_processing"], "effects": {"tank_strength": 0.2}},
    "aviation":            {"cost": 40_000_000,  "turns": 14, "prereqs": ["basic_weapons"],      "effects": {"air_strength": 0.2}},
    "jet_engines":         {"cost": 50_000_000,  "turns": 16, "prereqs": ["aviation"],           "effects": {"air_strength": 0.3}},
    "stealth_tech":        {"cost": 70_000_000,  "turns": 20, "prereqs": ["jet_engines"],        "effects": {"air_strength": 0.4}},
    "naval_design":        {"cost": 35_000_000,  "turns": 12, "prereqs": ["basic_weapons"],      "effects": {"naval_strength": 0.2}},
    "missile_tech":        {"cost": 45_000_000,  "turns": 15, "prereqs": ["basic_weapons"],      "effects": {"missile_strength": 0.3}},
    "nuclear_weapons":     {"cost": 150_000_000, "turns": 30, "prereqs": ["missile_tech"],       "effects": {"missile_strength": 1.0}},
    "drone_tech":          {"cost": 30_000_000,  "turns": 10, "prereqs": ["aviation", "basic_computing"], "effects": {"drone_strength": 0.3}},
    "renewable_energy":    {"cost": 25_000_000,  "turns": 10, "prereqs": [],                    "effects": {"energy_output": 0.2}},
    "nuclear_energy":      {"cost": 60_000_000,  "turns": 18, "prereqs": ["renewable_energy"],   "effects": {"energy_output": 0.5}},
    "space_tech":          {"cost": 100_000_000, "turns": 25, "prereqs": ["jet_engines", "advanced_computing"], "effects": {"all_output": 0.15}},
    # New techs
    "espionage_tech":      {"cost": 20_000_000,  "turns": 10, "prereqs": ["basic_computing"],    "effects": {"espionage_power": 0.2}},
    "cyber_warfare":       {"cost": 60_000_000,  "turns": 18, "prereqs": ["espionage_tech", "ai_research"], "effects": {"cyber_defense": 0.3, "espionage_power": 0.3}},
    "advanced_logistics":  {"cost": 35_000_000,  "turns": 12, "prereqs": ["basic_industry"],     "effects": {"supply_efficiency": 0.2}},
    "satellite_tech":      {"cost": 70_000_000,  "turns": 20, "prereqs": ["space_tech"],         "effects": {"intelligence": 0.3, "missile_accuracy": 0.2}},
    "biotech":             {"cost": 55_000_000,  "turns": 16, "prereqs": ["ai_research"],        "effects": {"healthcare": 0.2, "population_growth": 0.1}},
}

# Government types
GOVERNMENT_TYPES: Dict[str, Dict] = {
    "democracy":       {"stability": 0.8, "happiness_bonus": 10, "tax_efficiency": 0.9, "mobilization_speed": 0.7, "corruption_mod": -0.03},
    "republic":        {"stability": 0.75,"happiness_bonus": 8,  "tax_efficiency": 0.85,"mobilization_speed": 0.75,"corruption_mod": -0.02},
    "monarchy":        {"stability": 0.7, "happiness_bonus": 2,  "tax_efficiency": 0.8, "mobilization_speed": 0.8, "corruption_mod": 0.02},
    "dictatorship":    {"stability": 0.6, "happiness_bonus": -5, "tax_efficiency": 0.95,"mobilization_speed": 1.0, "corruption_mod": 0.05},
    "communism":       {"stability": 0.65,"happiness_bonus": -2, "tax_efficiency": 1.0, "mobilization_speed": 0.9, "corruption_mod": 0.03},
    "theocracy":       {"stability": 0.55,"happiness_bonus": -8, "tax_efficiency": 0.7, "mobilization_speed": 0.85,"corruption_mod": 0.01},
    "military_junta":  {"stability": 0.5, "happiness_bonus": -10,"tax_efficiency": 0.85,"mobilization_speed": 1.0, "corruption_mod": 0.04},
    "federation":      {"stability": 0.85,"happiness_bonus": 12, "tax_efficiency": 0.8, "mobilization_speed": 0.6, "corruption_mod": -0.04},
}

# Transportation units
TRANSPORT_UNITS: Dict[str, Dict] = {
    "truck":           {"cost": 100_000,   "maintenance": 2_000,  "fuel": 20,  "capacity": 10,   "category": "road"},
    "cargo_train":     {"cost": 5_000_000, "maintenance": 50_000, "fuel": 100, "capacity": 500,  "category": "rail"},
    "oil_tanker":      {"cost": 50_000_000,"maintenance": 200_000,"fuel": 500, "capacity": 2000, "category": "sea"},
    "cargo_aircraft":  {"cost": 80_000_000,"maintenance": 300_000,"fuel": 2000,"capacity": 500,  "category": "air"},
    "commercial_ship": {"cost": 30_000_000,"maintenance": 150_000,"fuel": 400, "capacity": 1500, "category": "sea"},
}

# Infrastructure
INFRASTRUCTURE_COSTS: Dict[str, Dict] = {
    "railway":    {"base_cost": 10_000_000, "maintenance": 100_000, "build_turns": 5},
    "port":       {"base_cost": 50_000_000, "maintenance": 200_000, "build_turns": 10},
    "airport":    {"base_cost": 80_000_000, "maintenance": 300_000, "build_turns": 12},
    "road":       {"base_cost": 5_000_000,  "maintenance": 50_000,  "build_turns": 3},
    "power_grid": {"base_cost": 30_000_000, "maintenance": 150_000, "build_turns": 8},
    "internet_net":{"base_cost":20_000_000, "maintenance": 100_000, "build_turns": 6},
}

# Natural disasters
NATURAL_DISASTERS: Dict[str, Dict] = {
    "earthquake":    {"damage_to_infra": 0.3, "casualty_rate": 0.02, "economic_hit": 0.15, "description": "A devastating earthquake strikes!"},
    "flood":         {"damage_to_infra": 0.15,"casualty_rate": 0.005,"economic_hit": 0.08, "description": "Severe flooding devastates the region!"},
    "drought":       {"damage_to_infra": 0.0, "casualty_rate": 0.001,"economic_hit": 0.12, "description": "A severe drought hits agricultural output!"},
    "hurricane":     {"damage_to_infra": 0.2, "casualty_rate": 0.01, "economic_hit": 0.10, "description": "A massive hurricane makes landfall!"},
    "pandemic":      {"damage_to_infra": 0.0, "casualty_rate": 0.03, "economic_hit": 0.20, "description": "A deadly pandemic sweeps through the population!"},
    "wildfire":      {"damage_to_infra": 0.1, "casualty_rate": 0.003,"economic_hit": 0.05, "description": "Massive wildfires destroy infrastructure!"},
    "volcanic_eruption":{"damage_to_infra":0.25,"casualty_rate":0.015,"economic_hit":0.12, "description": "A volcanic eruption devastates the area!"},
    "tsunami":       {"damage_to_infra": 0.35,"casualty_rate": 0.025,"economic_hit": 0.18, "description": "A massive tsunami strikes the coast!"},
}

# Espionage missions
ESPIONAGE_MISSIONS: Dict[str, Dict] = {
    "gather_intel":      {"cost": 10_000_000,  "duration": 5,  "success_base": 0.6, "risk": 0.1, "reward": "intelligence"},
    "sabotage":          {"cost": 30_000_000,  "duration": 8,  "success_base": 0.4, "risk": 0.2, "reward": "damage"},
    "steal_tech":        {"cost": 50_000_000,  "duration": 12, "success_base": 0.3, "risk": 0.25,"reward": "technology"},
    "disrupt_economy":   {"cost": 25_000_000,  "duration": 6,  "success_base": 0.45,"risk": 0.15,"reward": "economic"},
    "assassinate_leader":{"cost": 80_000_000,  "duration": 15, "success_base": 0.2, "risk": 0.35,"reward": "political"},
    "hack_infrastructure":{"cost":40_000_000,  "duration": 10, "success_base": 0.35,"risk": 0.2, "reward": "infrastructure"},
}

# World events
WORLD_EVENTS: Dict[str, Dict] = {
    "oil_crisis":        {"effect": "oil_price_spike",  "magnitude": 2.0, "duration": 10, "description": "Global oil crisis! Prices skyrocket!"},
    "tech_boom":         {"effect": "tech_cost_reduce", "magnitude": 0.3, "duration": 8,  "description": "Technology boom! Research costs reduced!"},
    "global_recession":  {"effect": "gdp_hit",          "magnitude": 0.15,"duration": 12, "description": "Global recession hits all economies!"},
    "trade_war":         {"effect": "trade_disruption", "magnitude": 0.25,"duration": 6,  "description": "Major trade war erupts between powers!"},
    "peace_dividend":    {"effect": "military_reduce",  "magnitude": 0.2, "duration": 8,  "description": "Peace dividend! Military spending pressure eases."},
    "food_shortage":     {"effect": "food_crisis",      "magnitude": 1.5, "duration": 5,  "description": "Global food shortage! Prices surge!"},
    "mining_disaster":   {"effect": "mineral_shortage", "magnitude": 1.3, "duration": 7,  "description": "Major mining disaster reduces mineral supply!"},
    "gold_rush":         {"effect": "gold_bonus",       "magnitude": 2.0, "duration": 6,  "description": "Gold rush! Gold production and prices surge!"},
    "cyber_attack":      {"effect": "infrastructure_hit","magnitude":0.1, "duration": 4,  "description": "Major cyber attack disrupts global infrastructure!"},
    "renewable_push":    {"effect": "green_bonus",      "magnitude": 0.3, "duration": 10, "description": "Global push for renewable energy! Green tech boosted!"},
}

# Resource requirements for building (resource_type: amount)
BUILD_RESOURCE_COSTS: Dict[str, Dict[str, Dict[str, float]]] = {
    # Companies
    "oil_company":       {"iron": 500, "coal": 300},
    "gas_company":       {"iron": 400, "coal": 250},
    "mining_company":    {"iron": 300, "coal": 200},
    "power_plant":       {"iron": 600, "coal": 500},
    "solar_energy":      {"iron": 200, "rare_minerals": 50},
    "wind_energy":       {"iron": 250, "rare_minerals": 40},
    "nuclear_plant":     {"iron": 1000, "uranium": 200, "coal": 500},
    "steel_company":     {"iron": 400, "coal": 400},
    "cement_company":    {"iron": 200, "coal": 150},
    "manufacturing":     {"iron": 300, "coal": 200},
    "machinery_company": {"iron": 450, "coal": 300},
    "tech_software":     {"iron": 50, "rare_minerals": 20},
    "tech_hardware":     {"iron": 200, "rare_minerals": 100},
    "tech_ai":           {"iron": 100, "rare_minerals": 150},
    "electronics":       {"iron": 300, "rare_minerals": 80},
    "aircraft_factory":  {"iron": 1000, "coal": 400, "rare_minerals": 200},
    "drone_factory":     {"iron": 600, "rare_minerals": 100},
    "military_equipment":{"iron": 800, "coal": 400},
    "bank":              {"iron": 100, "coal": 50},
    "insurance_company": {"iron": 50, "coal": 30},
    "investment_fund":   {"iron": 20, "coal": 10},
    # Military units
    "soldier":           {"iron": 1, "coal": 0},
    "tank":              {"iron": 50, "oil": 10},
    "armored_vehicle":   {"iron": 30, "oil": 5},
    "apc":               {"iron": 20, "oil": 5},
    "artillery":         {"iron": 35, "oil": 0},
    "fighter":           {"iron": 80, "oil": 30, "rare_minerals": 5},
    "bomber":            {"iron": 120, "oil": 50, "rare_minerals": 10},
    "drone":             {"iron": 30, "rare_minerals": 10},
    "tanker_aircraft":   {"iron": 60, "oil": 40},
    "helicopter":        {"iron": 45, "oil": 15},
    "aircraft_carrier":  {"iron": 500, "oil": 200, "steel": 300},
    "destroyer":         {"iron": 200, "oil": 80},
    "frigate":           {"iron": 150, "oil": 60},
    "submarine":         {"iron": 180, "oil": 50, "uranium": 10},
    "warship":           {"iron": 160, "oil": 70},
    "ballistic_missile": {"iron": 50, "uranium": 20, "rare_minerals": 5},
    "cruise_missile":    {"iron": 30, "oil": 5},
    "icbm":              {"iron": 100, "uranium": 80, "rare_minerals": 10},
    # Transport
    "truck":             {"iron": 5, "oil": 2},
    "cargo_train":       {"iron": 50, "coal": 20},
    "oil_tanker":        {"iron": 100, "oil": 30},
    "cargo_aircraft":    {"iron": 60, "oil": 40},
    "commercial_ship":   {"iron": 80, "oil": 25},
    # Infrastructure
    "railway":           {"iron": 500, "coal": 200},
    "port":              {"iron": 1000, "coal": 400},
    "airport":           {"iron": 800, "coal": 300},
    "road":              {"iron": 200, "coal": 100},
    "power_grid":        {"iron": 300, "coal": 150},
    "internet_net":      {"iron": 150, "rare_minerals": 30},
    # Technology research
    "basic_industry":    {"iron": 200, "coal": 100},
    "advanced_mining":   {"iron": 150, "coal": 100},
    "basic_weapons":     {"iron": 300, "coal": 150},
    "espionage_tech":    {"iron": 100, "rare_minerals": 50},
    "aviation":          {"iron": 200, "oil": 50},
    "naval_design":      {"iron": 400, "coal": 100},
}

# Black market items
BLACK_MARKET_ITEMS: Dict[str, Dict] = {
    "stolen_weapons":    {"buy_price": 5_000_000,  "military_bonus": 0.05, "risk": 0.15},
    "smuggled_oil":      {"buy_price": 2_000_000,  "resource_bonus": 200,  "risk": 0.10},
    "counterfeit_tech":  {"buy_price": 10_000_000, "tech_bonus": 0.02,     "risk": 0.20},
    "black_money":       {"buy_price": 1_000_000,  "money_bonus": 10_000_000,"risk": 0.08},
    "mercenary_crew":    {"buy_price": 15_000_000, "military_bonus": 0.10, "risk": 0.12},
    "corrupt_officials": {"buy_price": 8_000_000,  "corruption_increase": 0.05,"risk": 0.18},
}

# Achievements
ACHIEVEMENTS: Dict[str, Dict] = {
    "first_company":     {"name": "Entrepreneur",      "description": "Build your first company"},
    "first_war":         {"name": "War Hawk",          "description": "Declare your first war"},
    "first_nuke":        {"name": "Nuclear Power",     "description": "Research nuclear weapons"},
    "billionaire":       {"name": "Billionaire",       "description": "Reach $10 billion in reserves"},
    "trillionaire":      {"name": "Trillionaire",      "description": "Reach $1 trillion"},
    "pop_100m":          {"name": "Population Giant",  "description": "Reach 100 million population"},
    "tech_master":       {"name": "Tech Master",       "description": "Research 10 technologies"},
    "conqueror":         {"name": "Conqueror",         "description": "Win 5 wars"},
    "diplomat":          {"name": "Master Diplomat",   "description": "Have 5 active trade agreements"},
    "industrialist":     {"name": "Industrialist",     "description": "Have 10 companies"},
    "green_energy":      {"name": "Green Pioneer",     "description": "Research all energy technologies"},
    "survivor":          {"name": "Survivor",          "description": "Survive 3 natural disasters"},
    "espionage_master":  {"name": "Spy Master",        "description": "Complete 10 espionage missions"},
    "black_market_king": {"name": "Black Market King", "description": "Use black market 20 times"},
    "full_military":     {"name": "Military Superpower","description": "Have military power over 100,000"},
}

# Seasonal effects
SEASONS = {
    0: {"name": "Spring", "agriculture": 1.2, "energy_demand": 0.9, "happiness_mod": 3},
    1: {"name": "Summer", "agriculture": 1.0, "energy_demand": 1.3, "happiness_mod": 5},
    2: {"name": "Fall",   "agriculture": 0.9, "energy_demand": 1.0, "happiness_mod": 0},
    3: {"name": "Winter", "agriculture": 0.6, "energy_demand": 1.4, "happiness_mod": -3},
}

# Country names
COUNTRY_NAMES = [
    "Afghanistan", "Albania", "Algeria", "Andorra", "Angola",
    "Argentina", "Armenia", "Australia", "Austria", "Azerbaijan",
    "Bahamas", "Bahrain", "Bangladesh", "Belarus", "Belgium",
    "Belize", "Benin", "Bhutan", "Bolivia", "Botswana",
    "Brazil", "Brunei", "Bulgaria", "Burkina_Faso", "Burundi",
    "Cambodia", "Cameroon", "Canada", "Chad", "Chile",
    "China", "Colombia", "Costa_Rica", "Croatia", "Cuba",
    "Cyprus", "Czech_Republic", "Denmark", "Djibouti", "Dominican_Republic",
    "Ecuador", "Egypt", "Estonia", "Ethiopia", "Fiji",
    "Finland", "France", "Gabon", "Georgia", "Germany",
    "Ghana", "Greece", "Guatemala", "Guinea", "Haiti",
    "Honduras", "Hungary", "Iceland", "India", "Indonesia",
    "Iran", "Iraq", "Ireland", "Israel", "Italy",
    "Jamaica", "Japan", "Jordan", "Kazakhstan", "Kenya",
    "Kuwait", "Kyrgyzstan", "Laos", "Latvia", "Lebanon",
    "Liberia", "Libya", "Lithuania", "Luxembourg", "Madagascar",
    "Malawi", "Malaysia", "Mali", "Malta", "Mauritania",
    "Mexico", "Moldova", "Mongolia", "Montenegro", "Morocco",
    "Mozambique", "Myanmar", "Namibia", "Nepal", "Netherlands",
    "New_Zealand", "Nicaragua", "Niger", "Nigeria", "North_Korea",
    "Norway", "Oman", "Pakistan", "Palestine", "Panama",
    "Paraguay", "Peru", "Philippines", "Poland", "Portugal",
    "Qatar", "Romania", "Russia", "Rwanda", "Saudi_Arabia",
    "Senegal", "Serbia", "Sierra_Leone", "Singapore", "Slovakia",
    "Slovenia", "Somalia", "South_Africa", "South_Korea", "Spain",
    "Sri_Lanka", "Sudan", "Sweden", "Switzerland", "Syria",
    "Tajikistan", "Tanzania", "Thailand", "Togo", "Tunisia",
    "Turkey", "Turkmenistan", "Uganda", "Ukraine", "United_Arab_Emirates",
    "United_Kingdom", "United_States", "Uruguay", "Uzbekistan", "Venezuela",
    "Vietnam", "Yemen", "Zambia", "Zimbabwe",
]

config = BotConfig()
db_config = DatabaseConfig()
game_config = GameConfig()
