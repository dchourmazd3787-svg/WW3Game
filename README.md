# World War Economy Simulator

A realistic, detailed economy-focused world war simulation Telegram bot. Players control countries, manage economies, build industries, research technology, and engage in diplomatic or military conflicts.

## Features

### Core Systems
- **Government System** - Democracy, Republic, Monarchy, Dictatorship, Communism, etc.
- **Economy System** - GDP, inflation, currency, taxes, central bank
- **Resource System** - Oil, Gas, Coal, Uranium, Iron, Gold, Rare Minerals
- **Company System** - Energy, Industrial, Technology, Military, Financial companies
- **Military System** - Land, Air, Sea, Missile units with tech upgrades
- **War System** - Declare war, battles, alliances, peace treaties
- **Diplomacy System** - Sanctions, trade agreements, alliances
- **Technology Tree** - Research technologies to boost your country
- **Stock Market** - Buy/sell company shares
- **Construction** - Build infrastructure (railways, ports, airports, etc.)

## Prerequisites

1. **Python 3.10+**
2. **PostgreSQL 12+**
3. **Telegram Bot Token** (from @BotFather)

## Installation

### 1. Clone/Create Project

Place all files in a directory structure:
```
world_war_economy_bot/
├── main.py
├── config.py
├── database.py
├── game_engine.py
├── handlers.py
├── requirements.txt
└── .env
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Setup PostgreSQL

```bash
# Create database
psql -U postgres
CREATE DATABASE world_war_economy;
\q
```

### 4. Configure Environment

Create `.env` file:
```env
BOT_TOKEN=your_bot_token_from_botfather
ADMIN_IDS=your_telegram_id
DATABASE_URL=postgresql+asyncpg://postgres:your_password@localhost:5432/world_war_economy
```

### 5. Run the Bot

```bash
python main.py
```

## Bot Commands

| Command | Description |
|---------|-------------|
| `/start` | Welcome message and main menu |
| `/create_country` | Create a new country |
| `/country_status` | View country overview |
| `/economy` | Manage economy (taxes, printing money, etc.) |
| `/resources` | View resource production/consumption |
| `/companies` | View and manage companies |
| `/create_company` | Build a new company |
| `/military` | View military and buy units |
| `/technology` | Research technologies |
| `/diplomacy` | Diplomatic relations with other countries |
| `/war` | War status and declare war |
| `/trade` | Trade agreements |
| `/stock` | Stock market |
| `/construction` | Build infrastructure |
| `/statistics` | Global rankings |
| `/events` | Recent events in your country |

## Game Mechanics

### Economy
- **Tax Collection**: Collect taxes from population each turn
- **Money Printing**: Increases money supply but causes inflation
- **Interest Rates**: Central bank rates affect growth and inflation
- **GDP**: Based on economic output (taxes + company income)

### Resources
- Each country produces and consumes resources each turn
- Prices fluctuate based on supply/demand
- Export excess, import deficits

### Companies
- Build companies in different sectors
- Companies generate income and employ citizens
- Stock market allows trading shares

### Military
- Recruit soldiers, build tanks, aircraft, ships
- Technology level affects unit effectiveness
- Maintenance costs money and fuel each turn

### War
- Declare war on other players
- Battles occur each turn based on military strength
- Economic factors affect war outcome
- Peace treaties end wars

### Technology
- Research technologies from a tech tree
- Prerequisites must be met first
- Tech provides bonuses to economy/military

## Game Tick

The game processes a tick every **30 minutes** by default. Each tick:
1. Collects taxes
2. Processes company income/expenses
3. Produces/consumes resources
4. Calculates military maintenance
5. Updates population and happiness
6. Processes battles in active wars
7. Updates global economy

## Configuration

Edit `config.py` to adjust:
- Tick interval
- Starting money/population
- Tax rates
- Military costs
- Technology requirements
- And more...

## Admin Commands

Admins (configured in `.env`) can:
- Pause/unpause the game
- Reset the database
- Manually trigger ticks

## Project Structure

```
├── main.py          # Bot entry point and scheduler
├── config.py        # Configuration and game constants
├── database.py      # SQLAlchemy models
├── game_engine.py   # Core game logic and tick processing
├── handlers.py      # Telegram command/callback handlers
├── requirements.txt # Python dependencies
└── .env            # Environment variables (not committed)
```

## Future Expansion Ideas

- [ ] Alliances with multiple countries
- [ ] United Nations system
- [ ] Nuclear weapons and deterrence
- [ ] Espionage system
- [ ] Natural disasters
- [ ] Elections in democracies
- [ ] More company types
- [ ] Supply chain logistics
- [ ] Weather effects on military
- [ ] Historical scenarios

## License

MIT License - Feel free to modify and expand!
