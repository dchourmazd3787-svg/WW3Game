"""
Translation system for World War Economy Simulator.
Supports English (en) and Persian/Farsi (fa).
"""

from typing import Dict

LANGUAGES = {
    "en": "English",
    "fa": "فارسی",
}

TRANSLATIONS: Dict[str, Dict[str, str]] = {
    # ───────────── GENERAL ─────────────
    "welcome": {
        "en": "🌍 Welcome to World War Economy Simulator!\n\nYou will lead a country through economic development, military buildup, and diplomatic negotiations.\n\nTo begin, use /create_country to found your nation.",
        "fa": "🌍 به شبیه‌ساز اقتصاد جنگ جهانی خوش آمدید!\n\nشما یک کشور را از طریق توسعه اقتصادی، تقویت نظامی و مذاکرات دیپلماتیک هدایت خواهید کرد.\n\nبرای شروع، از /create_country استفاده کنید.",
    },
    "welcome_back": {
        "en": "Welcome back, Leader of {name}!\n\nUse the menu below to manage your country.",
        "fa": "خوش آمدید، رهبر {name}!\n\nاز منوی زیر برای مدیریت کشور خود استفاده کنید.",
    },
    "main_menu": {
        "en": "Main Menu:",
        "fa": "منوی اصلی:",
    },
    "already_have_country": {
        "en": "You already lead {name}!",
        "fa": "شما از قبل رهبر {name} هستید!",
    },
    "no_country_yet": {
        "en": "You don't have a country yet. Use /create_country",
        "fa": "شما هنوز کشوری ندارید. از /create_country استفاده کنید",
    },
    "unknown_command": {
        "en": "Unknown command. Use /help to see available commands.",
        "fa": "دستور ناشناخته. از /help برای مشاهده دستورات موجود استفاده کنید.",
    },

    # ───────────── LANGUAGE ─────────────
    "language_select": {
        "en": "Select your language:",
        "fa": "زبان خود را انتخاب کنید:",
    },
    "language_set_en": {
        "en": "Language set to English.",
        "fa": "زبان به انگلیسی تغییر کرد.",
    },
    "language_set_fa": {
        "en": "Language set to Persian.",
        "fa": "زبان به فارسی تغییر کرد.",
    },

    # ───────────── CREATE COUNTRY ─────────────
    "choose_gov": {
        "en": "🏛️ Choose your government type:\n\nEach type has different effects on happiness, tax efficiency, and military mobilization.",
        "fa": "🏛️ نوع حکومت خود را انتخاب کنید:\n\nهر نوع تأثیرات متفاوتی بر خوشحالی، بازده مالیاتی و بسیج نظامی دارد.",
    },
    "choose_country_name": {
        "en": "Now choose your country name (Page {page}/{total}):",
        "fa": "حال نام کشور خود را انتخاب کنید (صفحه {page}/{total}):",
    },
    "country_founded": {
        "en": "🎉 {name} has been founded!\n\nGovernment: {gov}\nStarting Money: ${money:,.0f}\nPopulation: {pop:,}\n\nUse the menu to start developing your nation!",
        "fa": "🎉 {name} تأسیس شد!\n\nحکومت: {gov}\nسرمایه اولیه: ${money:,.0f}\nجمعیت: {pop:,}\n\nاز منو برای شروع توسعه ملت خود استفاده کنید!",
    },

    # ───────────── COUNTRY STATUS ─────────────
    "country_status": {
        "en": "🌍 {name}\n========================================\nGovernment: {gov}\nTurn: {turn}\n\n💰 Money: ${money:,.0f}\n📊 GDP: ${gdp:,.0f}\n📈 GDP Growth: {growth:.1f}%\n💵 Inflation: {inflation:.1f}%\n💱 Currency Value: {currency:.2f}\n\n👥 Population: {pop:,}\n😊 Happiness: {happiness}/100\n💼 Employment: {employment:.0f}%\n\n🏭 Companies: {companies}\n🎖️ Military Power: {military:,.0f}\n🔬 Tech Level: {tech:.1f}",
        "fa": "🌍 {name}\n========================================\nحکومت: {gov}\nنوبت: {turn}\n\n💰 پول: ${money:,.0f}\n📊 تولید ناخالص داخلی: ${gdp:,.0f}\n📈 رشد اقتصادی: {growth:.1f}%\n💵 تورم: {inflation:.1f}%\n💱 ارزش پول: {currency:.2f}\n\n👥 جمعیت: {pop:,}\n😊 خوشحالی: {happiness}/100\n💼 اشتغال: {employment:.0f}%\n\n🏭 شرکت‌ها: {companies}\n🎖️ قدرت نظامی: {military:,.0f}\n🔬 سطح فناوری: {tech:.1f}",
    },
    "at_war_with": {
        "en": "\n⚔️ AT WAR WITH: {name}",
        "fa": "\n⚔️ در جنگ با: {name}",
    },
    "has_debt": {
        "en": "\n💳 Debt: ${debt:,.0f}",
        "fa": "\n💳 بدهی: ${debt:,.0f}",
    },

    # ───────────── MENU BUTTONS ─────────────
    "menu_government": {"en": "🏛️ Government", "fa": "🏛️ حکومت"},
    "menu_economy": {"en": "💰 Economy", "fa": "💰 اقتصاد"},
    "menu_companies": {"en": "🏭 Companies", "fa": "🏭 شرکت‌ها"},
    "menu_resources": {"en": "📦 Resources", "fa": "📦 منابع"},
    "menu_military": {"en": "🎖️ Military", "fa": "🎖️ نظامی"},
    "menu_transport": {"en": "🚚 Transport", "fa": "🚚 حمل‌ونقل"},
    "menu_technology": {"en": "🔬 Technology", "fa": "🔬 فناوری"},
    "menu_diplomacy": {"en": "🤝 Diplomacy", "fa": "🤝 دیپلماسی"},
    "menu_war": {"en": "⚔️ War", "fa": "⚔️ جنگ"},
    "menu_statistics": {"en": "📊 Statistics", "fa": "📊 آمار"},
    "menu_stock": {"en": "📈 Stock Market", "fa": "📈 بورس"},
    "menu_construction": {"en": "🏗️ Construction", "fa": "🏗️ ساخت‌وساز"},
    "menu_country_status": {"en": "🌍 Country Status", "fa": "🌍 وضعیت کشور"},
    "menu_events": {"en": "📜 Events", "fa": "📜 رویدادها"},

    # ───────────── ECONOMY ─────────────
    "economy_title": {
        "en": "💰 Economy of {name}",
        "fa": "💰 اقتصاد {name}",
    },
    "print_money": {"en": "🖨️ Print Money", "fa": "🖨️ چاپ پول"},
    "set_tax_rate": {"en": "📊 Set Tax Rate", "fa": "📊 تنظیم نرخ مالیات"},
    "set_interest_rate": {"en": "🏦 Set Interest Rate", "fa": "🏦 تنظیم نرخ بهره"},
    "take_loan": {"en": "💳 Take Loan", "fa": "💳 دریافت وام"},
    "money_printed": {
        "en": "🖨️ Money Printed: ${amount:,.0f}\n\nNew Money Supply: ${total:,.0f}\nInflation: {inflation:.1f}% ⚠️\n\nWarning: Printing money increases inflation!",
        "fa": "🖨️ پول چاپ شده: ${amount:,.0f}\n\nعرضه پول جدید: ${total:,.0f}\nتورم: {inflation:.1f}% ⚠️\n\nهشدار: چاپ پول تورم را افزایش می‌دهد!",
    },
    "select_tax_rate": {
        "en": "📊 Select tax rate:\n\nHigher taxes = more income but less happiness\nLower taxes = less income but happier population",
        "fa": "📊 نرخ مالیات را انتخاب کنید:\n\nمالیات بالاتر = درآمد بیشتر ولی خوشحالی کمتر\nمالیات پایین‌تر = درآمد کمتر ولی جمعیت خوشحال‌تر",
    },
    "tax_rate_set": {"en": "✅ Tax rate set to {rate}%", "fa": "✅ نرخ مالیات به {rate}% تنظیم شد"},
    "interest_rate_set": {"en": "✅ Interest rate set to {rate}%", "fa": "✅ نرخ بهره به {rate}% تنظیم شد"},

    # ───────────── RESOURCES ─────────────
    "resources_title": {"en": "📦 Resources of {name}", "fa": "📦 منابع {name}"},

    # ───────────── COMPANIES ─────────────
    "companies_title": {"en": "🏭 Companies in {name}", "fa": "🏭 شرکت‌های {name}"},
    "no_companies": {
        "en": "No companies yet. Use /create_company to build one!",
        "fa": "هنوز شرکتی وجود ندارد. از /create_company برای ساخت شرکت استفاده کنید!",
    },
    "create_company": {
        "en": "🏭 Select company type to build:\n\nBuilding a company takes time and money.",
        "fa": "🏭 نوع شرکت برای ساخت را انتخاب کنید:\n\nساخت شرکت زمان و پول نیاز دارد.",
    },
    "insufficient_funds": {
        "en": "❌ Insufficient funds!\n\nNeed: ${need:,.0f}\nHave: ${have:,.0f}",
        "fa": "❌ بودجه کافی نیست!\n\nنیاز: ${need:,.0f}\nموجودی: ${have:,.0f}",
    },

    # ───────────── MILITARY ─────────────
    "military_title": {"en": "🎖️ Military of {name}", "fa": "🎖️ نظامی {name}"},
    "select_unit_buy": {"en": "🎖️ Select unit to purchase:", "fa": "🎖️ واحد نظامی برای خرید را انتخاب کنید:"},
    "unit_purchased": {
        "en": "✅ Purchased {qty}x {unit}\n\nCost: ${cost:,.0f}\nMoney remaining: ${money:,.0f}",
        "fa": "✅ {qty} عدد {unit} خریداری شد\n\nهزینه: ${cost:,.0f}\nبودجه باقیمانده: ${money:,.0f}",
    },
    "tech_too_low": {
        "en": "❌ Technology too low!\n\nRequired: {required:.1f}\nYours: {current:.1f}",
        "fa": "❌ فناوری بسیار پایین است!\n\nمورد نیاز: {required:.1f}\nشما: {current:.1f}",
    },

    # ───────────── TECHNOLOGY ─────────────
    "tech_title": {"en": "🔬 Technology of {name}", "fa": "🔬 فناوری {name}"},
    "research_started": {
        "en": "🔬 Research started: {name}\n\nCost: ${cost:,.0f}\nEstimated turns: {turns}\nMoney remaining: ${money:,.0f}",
        "fa": "🔬 تحقیق آغاز شد: {name}\n\nهزینه: ${cost:,.0f}\nنوبت‌های تقریبی: {turns}\nبودجه باقیمانده: ${money:,.0f}",
    },
    "research_needed": {
        "en": "❌ Research 'Espionage Tech' first!",
        "fa": "❌ ابتدا 'فناوری جاسوسی' را تحقیق کنید!",
    },

    # ───────────── DIPLOMACY ─────────────
    "diplo_title": {"en": "🤝 Diplomacy of {name}", "fa": "🤝 دیپلماسی {name}"},
    "select_country": {
        "en": "Select a country:",
        "fa": "یک کشور را انتخاب کنید:",
    },
    "sanction_placed": {
        "en": "🚫 {type} sanction placed on {target}!",
        "fa": "🚫 تحریم {type} علیه {target} اعمال شد!",
    },

    # ───────────── WAR ─────────────
    "war_title": {"en": "⚔️ War Status - {name}", "fa": "⚔️ وضعیت جنگ - {name}"},
    "war_declared": {
        "en": "⚔️ WAR DECLARED!\n\n{name} has declared war on {target}!\n\nBattles will occur each turn.\nBuild up your military and economy to win!",
        "fa": "⚔️ جنگ اعلان شد!\n\n{name} به {target} جنگ اعلان کرد!\n\nنبردها در هر نوبت رخ می‌دهند.\nارتش و اقتصاد خود را برای پیروزی تقویت کنید!",
    },
    "already_at_war": {
        "en": "Already at war!",
        "fa": "از قبل در جنگ هستید!",
    },
    "war_cooldown": {
        "en": "⏳ Cooldown: {turns} turns",
        "fa": "⏳ زمان باقیمانده: {turns} نوبت",
    },
    "select_target": {
        "en": "Select target:",
        "fa": "هدف را انتخاب کنید:",
    },
    "no_active_wars": {
        "en": "No active wars.",
        "fa": "جنگ فعالی وجود ندارد.",
    },

    # ───────────── TRADE ─────────────
    "trade_title": {"en": "🤝 Trade Agreements - {name}", "fa": "🤝 توافقنامه‌های تجاری - {name}"},

    # ───────────── STOCK ─────────────
    "stock_title": {"en": "📈 Stock Market - {name}", "fa": "📈 بورس - {name}"},
    "no_companies_trade": {
        "en": "No companies to trade.",
        "fa": "شرکتی برای معامله وجود ندارد.",
    },

    # ───────────── CONSTRUCTION ─────────────
    "construction_title": {"en": "🏗️ Construction - {name}", "fa": "🏗️ ساخت‌وساز - {name}"},
    "no_active_construction": {
        "en": "No active construction.",
        "fa": "ساخت‌وساز فعالی وجود ندارد.",
    },
    "infra_started": {
        "en": "🏗️ {name} - {turns} turns",
        "fa": "🏗️ {name} - {turns} نوبت",
    },
    "factory_select": {
        "en": "🏭 Select factory:",
        "fa": "🏭 کارخانه را انتخاب کنید:",
    },
    "factory_started": {
        "en": "🏭 Factory construction started - 8 turns",
        "fa": "🏭 ساخت کارخانه آغاز شد - 8 نوبت",
    },

    # ───────────── STATISTICS ─────────────
    "global_stats": {"en": "📊 Global Statistics", "fa": "📊 آمار جهانی"},
    "top_gdp": {
        "en": "🏆 Top GDP:",
        "fa": "🏆 برترین تولید ناخالص داخلی:",
    },
    "top_military": {
        "en": "🎖️ Top Military:",
        "fa": "🎖️ برترین نیروی نظامی:",
    },

    # ───────────── EVENTS ─────────────
    "events_title": {"en": "📜 Recent Events - {name}", "fa": "📜 رویدادهای اخیر - {name}"},
    "no_events": {"en": "No recent events.", "fa": "رویداد اخیری وجود ندارد."},

    # ───────────── GOVERNMENT ─────────────
    "government_title": {"en": "🏛️ Government of {name}", "fa": "🏛️ حکومت {name}"},

    # ───────────── TRANSPORT ─────────────
    "transport_title": {"en": "🚚 Transport - {name}", "fa": "🚚 حمل‌ونقل - {name}"},
    "select_transport": {
        "en": "🚚 Select transport:",
        "fa": "🚚 حمل‌ونقل را انتخاب کنید:",
    },
    "transport_purchased": {
        "en": "✅ Purchased 1x {unit}",
        "fa": "✅ 1 عدد {unit} خریداری شد",
    },

    # ───────────── LOAN ─────────────
    "loan_title": {
        "en": "💳 Take a Loan\n\nCurrent debt: ${debt:,.0f}\nMax capacity: ${max:,.0f}\nAvailable: ${available:,.0f}\nInterest rate: {rate:.1f}%/tick\n\nSelect loan amount:",
        "fa": "💳 دریافت وام\n\nبدهی فعلی: ${debt:,.0f}\nحداکثر ظرفیت: ${max:,.0f}\nموجود: ${available:,.0f}\nنرخ بهره: {rate:.1f}%/نوبت\n\nمبلغ وام را انتخاب کنید:",
    },
    "loan_approved": {
        "en": "✅ Loan Approved!\n\nAmount: ${amount:,.0f}\nTotal debt: ${debt:,.0f}\nMoney: ${money:,.0f}\n\n⚠️ Interest of {rate:.1f}% will be charged each tick!",
        "fa": "✅ وام تأیید شد!\n\nمبلغ: ${amount:,.0f}\nکل بدهی: ${debt:,.0f}\nپول: ${money:,.0f}\n\n⚠️ بهره {rate:.1f}% در هر نوبت کسر می‌شود!",
    },
    "no_loans": {
        "en": "💳 No loans available. Max debt capacity reached!",
        "fa": "💳 وامی موجود نیست. حداکثر ظرفیت بدهی رسیده!",
    },
    "loan_exceeds": {
        "en": "❌ Loan exceeds maximum debt capacity!",
        "fa": "❌ وام از حداکثر ظرفیت بدهی فراتر می‌رود!",
    },

    # ───────────── RESERVES ─────────────
    "oil_reserve_bought": {
        "en": "✅ Bought 1000 oil for strategic reserve!",
        "fa": "✅ 1000 نفت برای ذخیره استراتژیک خریداری شد!",
    },
    "food_reserve_bought": {
        "en": "✅ Bought 1000 food for strategic reserve!",
        "fa": "✅ 1000 غذا برای ذخیره استراتژیک خریداری شد!",
    },

    # ───────────── ESPIONAGE ─────────────
    "espionage_title": {
        "en": "🕵️ Espionage - {name}",
        "fa": "🕵️ جاسوسی - {name}",
    },
    "no_espionage_tech": {
        "en": "❌ Research 'Espionage Tech' first!",
        "fa": "❌ ابتدا 'فناوری جاسوسی' را تحقیق کنید!",
    },
    "espionage_select_target": {
        "en": "Select target:",
        "fa": "هدف را انتخاب کنید:",
    },
    "espionage_launched": {
        "en": "🕵️ Mission launched! {mission} vs {target}",
        "fa": "🕵️ عملیات آغاز شد! {mission} علیه {target}",
    },
    "espionage_insufficient": {
        "en": "❌ Insufficient funds!",
        "fa": "❌ بودجه کافی نیست!",
    },

    # ───────────── BLACK MARKET ─────────────
    "blackmarket_title": {
        "en": "🏴 Black Market\n========================================\n\n⚠️ Risk of getting caught increases with use!",
        "fa": "🏴 بازار سیاه\n========================================\n\n⚠️ خطر دستگیری با استفاده بیشتر افزایش می‌یابد!",
    },
    "blackmarket_caught": {
        "en": "❌ CAUGHT! You were caught using the black market!\nCorruption increased, happiness dropped!",
        "fa": "❌ دستگیر شدید! در استفاده از بازار سیاه گرفتار شدید!\nفساد افزایش یافت، خوشحالی کاهش یافت!",
    },
    "blackmarket_success": {
        "en": "✅ Black market deal completed! ({item})",
        "fa": "✅ معامله بازار سیاه انجام شد! ({item})",
    },

    # ───────────── ACHIEVEMENTS ─────────────
    "achievements_title": {
        "en": "🏆 Achievements - {name}",
        "fa": "🏆 دستاوردها - {name}",
    },

    # ───────────── ADMIN ─────────────
    "admin_only": {
        "en": "❌ Admin only.",
        "fa": "❌ فقط برای مدیر.",
    },
    "game_paused": {
        "en": "⏸️ Game paused.",
        "fa": "⏸️ بازی متوقف شد.",
    },
    "game_resumed": {
        "en": "▶️ Game resumed.",
        "fa": "▶️ بازی از سر گرفته شد.",
    },
    "tick_running": {
        "en": "⏳ Running tick...",
        "fa": "⏳ در حال اجرای نوبت...",
    },
    "tick_done": {
        "en": "✅ Done: {result}",
        "fa": "✅ انجام شد: {result}",
    },
    "tick_error": {
        "en": "❌ Error: {error}",
        "fa": "❌ خطا: {error}",
    },
    "money_given": {
        "en": "✅ Gave ${amount:,.0f} to {name}",
        "fa": "✅ ${amount:,.0f} به {name} داده شد",
    },
    "country_not_found": {
        "en": "Country '{name}' not found.",
        "fa": "کشور '{name}' یافت نشد.",
    },
    "event_sent": {
        "en": "✅ Event sent to {name}",
        "fa": "✅ رویداد به {name} ارسال شد",
    },

    # ───────────── SEASON ─────────────
    "season_label": {
        "en": "🌍 Season: {season}",
        "fa": "🌍 فصل: {season}",
    },
    "stability_label": {
        "en": "🔒 Stability: {value}%",
        "fa": "🔒 ثبات: {value}%",
    },
    "corruption_label": {
        "en": "🎭 Corruption: {value}%",
        "fa": "🎭 فساد: {value}%",
    },

    # ───────────── WORLD EVENT ─────────────
    "world_event_active": {
        "en": "🌍 Event: {event} ({turns} turns left)",
        "fa": "🌍 رویداد: {event} ({turns} نوبت باقیمانده)",
    },
}


def t(key: str, lang: str = "en", **kwargs) -> str:
    """
    Get a translated string by key.
    Falls back to English if key not found in requested language.
    Supports string formatting with **kwargs.
    """
    entry = TRANSLATIONS.get(key, {})
    text = entry.get(lang, entry.get("en", f"[{key}]"))
    try:
        return text.format(**kwargs)
    except (KeyError, IndexError):
        return text
