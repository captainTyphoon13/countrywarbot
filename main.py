#!/usr/bin/env python3
"""
World Domination — Telegram Country Strategy Game
14 countries · 6-branch military · Military shop · Industry · Bilingual EN/FA
Button-based navigation · Language selection on first start
"""

import copy, os, random, sqlite3, time
from telegram import (
    Update, InlineKeyboardButton, InlineKeyboardMarkup,
    ReplyKeyboardMarkup, KeyboardButton
)
from telegram.ext import (
    Application, CommandHandler, CallbackQueryHandler,
    MessageHandler, ContextTypes, filters
)

# ══════════════════════════════════════════════════════════════════════════════
# BILINGUAL STRINGS  (military equipment names are NEVER translated)
# ══════════════════════════════════════════════════════════════════════════════

STRINGS = {
    "en": {
        # Language selection
        "select_lang":           "🌐 *Welcome to World Domination!*\n\nPlease choose your language:",
        "lang_btn_en":           "🇬🇧 English",
        "lang_btn_fa":           "🇮🇷 فارسی",
        "lang_set":              "✅ Language set to English!",

        # Already playing
        "already_playing":       "You already play as *{country}*. Use the menu below.",

        # Country selection
        "choose_country":        "🌍 Choose your country to begin:\n❌ = already taken by another player",
        "country_taken_alert":   "{country} is taken by {player}!",
        "country_taken_text":    "⚠️ *{country}* is taken by *{player}*! Choose another:",
        "welcome_ingame":        (
            "🎉 You are now playing as *{country}*!\n\n"
            "💰 Starting money: ${money:,}\n"
            "🏭 Industry: Lv.1\n"
            "✈️ Air Force: {fighters}\n\n"
            "Use the menu buttons below to navigate the game:"
        ),

        # Main menu buttons (Reply Keyboard)
        "btn_profile":           "👤 Profile",
        "btn_economy":           "💰 Economy",
        "btn_military":          "🪖 Military",
        "btn_market":            "🛒 Market",
        "btn_banks":             "🏦 Banks",
        "btn_factories":         "🏭 Factories",
        "btn_alliance":          "🤝 Alliance",
        "btn_war":               "⚔️ War",
        "btn_leaderboard":       "🏆 Leaderboard",
        "btn_settings":          "⚙️ Settings",

        # Profile
        "profile_header":        "🌍 *{country}* — {username}",
        "profile_money":         "💰 Money: ${money:,}",
        "profile_banks":         "🏦 Banks: {banks} (+${income:,}/hr)",
        "profile_factories":     "🏭 Factories: {factories} | Industry: Lv.{industry}",
        "profile_power":         "⚔️ Total Power: {power:,}",
        "profile_branch":        "{branch}: {units} units | 💪 {power:,}",
        "profile_alliance":      "🤝 Alliance: {alliance}",
        "profile_record":        "🏆 {wins}W  💀 {losses}L",
        "profile_none":          "None",
        "profile_footer":        "Use the menu buttons to navigate.",

        # Economy overview
        "economy_title":         "💰 *Economy — {country}*",
        "economy_money":         "💰 Treasury: ${money:,}",
        "economy_banks":         "🏦 Banks: {banks} (${income:,}/hr passive income)",
        "economy_factories":     "🏭 Factories: {factories} | Industry Lv.{industry}",
        "economy_power":         "⚔️ Military Power: {power:,}",
        "economy_income_note":   "Open *Banks* to build a bank. Open *Factories* to upgrade industry.",

        # Banks
        "banks_title":           "🏦 *Banks — {country}*",
        "banks_current":         "Current banks: {banks}\nHourly income: ${income:,}/hr\nTreasury: ${money:,}",
        "banks_build_btn":       "🏦 Build Bank — ${cost:,}",
        "bank_built":            "🏦 *Bank #{num} built!*\nTotal: {banks} | Income: ${income:,}/hr\nBalance: ${money:,}",
        "not_enough":            "❌ Not enough money! Need ${need:,} — you have ${have:,}.",

        # Factories
        "factories_title":       "🏭 *Factories & Industry — {country}*",
        "factories_current":     (
            "Factories built: {factories}\n"
            "Industry Level: *{industry}*\n\n"
            "🔓 Lv.1 — basic units\n"
            "🔓 Lv.2 — intermediate units\n"
            "🔓 Lv.3 — advanced units\n"
            "🔓 Lv.4 — elite units"
        ),
        "factories_build_btn":   "🏭 Build Factory — ${cost:,}",
        "factory_built":         (
            "🏭 *Factory #{num} built!*\n"
            "Industry Level: *{industry}* — new shop units unlocked!\n"
            "Balance: ${money:,}\nNext factory: ${next_cost:,}"
        ),

        # Military
        "military_title":        "🗺 *{country} — Military Inventory*\nSelect a branch:",
        "branch_power_line":     "Branch Power: {power:,}",
        "unit_line":             "{icon} *{name}* ×{count}\n   {type}\n   ⚔️{atk}  🛡{df}  ⚡{spd}  💪{cv}/unit",
        "back_btn":              "⬅️ Back",

        # Shop
        "shop_title":            "🛒 *Military Shop — {country}*",
        "shop_sub":              "💰 ${money:,}  |  🏭 Industry Lv.{industry}\nSelect a category. 🔒 = higher industry required.",
        "shop_cat_title":        "🛒 *{cat} — {country}*\n💰 ${money:,}  🏭 Lv.{industry}\n🔒 = locked (build factories to unlock):",
        "shop_locked_alert":     "🔒 Build factories to unlock this unit!",
        "shop_item_detail":      (
            "🛒 *{name}*\n"
            "Type: {type}\n"
            "⚔️ Atk: {atk}  🛡 Def: {df}  ⚡ Spd: {spd}\n"
            "💪 Combat Value: {cv}/unit\n"
            "💰 Cost: ${cost:,}\n"
            "🏭 Industry Required: Lv.{ir}\n\n"
            "Purchase 1 unit?"
        ),
        "shop_bought":           (
            "✅ *{name} purchased!*\n"
            "Added to: {branch}\n"
            "💪 Combat Value: {cv}/unit\n"
            "💰 Remaining: ${money:,}\n"
            "⚔️ Total Power: {power:,}"
        ),
        "shop_not_enough":       "❌ Not enough money! Need ${need:,} — you have ${have:,}.",
        "shop_keep":             "🛒 Keep Shopping",
        "shop_profile":          "📊 My Profile",
        "shop_confirm_btn":      "✅ Confirm",
        "shop_cancel_btn":       "❌ Cancel",

        # Shop category labels (keys for lookup)
        "scat_air":              "✈️ Air Force",
        "scat_tanks":            "🛡 Tanks",
        "scat_infantry":         "🪖 Infantry",
        "scat_navy":             "🚢 Navy",
        "scat_missiles":         "🚀 Missiles",
        "scat_air_defense":      "🛡 Air Defense",

        # Branch labels
        "branch_ground":         "🪖 Ground Forces",
        "branch_air":            "✈️ Air Force",
        "branch_missile":        "🚀 Missile Forces",
        "branch_air_defense":    "🛡 Air Defense",
        "branch_navy":           "🚢 Navy",
        "branch_intelligence":   "🕵️ Intelligence",

        # War / Attack
        "war_title":             "⚔️ *War — Choose Your Target:*",
        "war_no_targets":        "No other players yet. Invite friends!",
        "war_cooldown":          "⏳ You can attack *{player}* again in *{mins}* minutes.",
        "battle_victory":        (
            "⚔️ *Battle Report*\n\n"
            "🏆 *{attacker}* defeats *{defender}*!\n\n"
            "📊 Scores:\n  {attacker}: {ar:,} ✅\n  {defender}: {dr:,} ❌\n\n"
            "💰 Plunder seized: +${plunder:,}\n"
            "⚠️ Both sides took casualties (10–25%)\n"
            "💪 Your remaining power: {power:,}"
        ),
        "battle_defeat":         (
            "⚔️ *Battle Report*\n\n"
            "💀 *{attacker}* defeated by *{defender}*!\n\n"
            "📊 Scores:\n  {attacker}: {ar:,} ❌\n  {defender}: {dr:,} ✅\n\n"
            "💰 Plunder lost: ${plunder:,}\n"
            "⚠️ Both sides took casualties (10–25%)\n"
            "💪 Your remaining power: {power:,}"
        ),
        "notif_defended":        (
            "🚨 *You were attacked by {attacker}!*\n\n"
            "✅ Your forces repelled the attack!\n"
            "{attacker}: {ar:,}  |  You: {dr:,}\n"
            "🛡 Treasury defended!\nRemaining power: {power:,}"
        ),
        "notif_lost":            (
            "🚨 *You were attacked by {attacker}!*\n\n"
            "💀 Your forces were defeated.\n"
            "{attacker}: {ar:,}  |  You: {dr:,}\n"
            "💰 Lost: ${plunder:,}\nRemaining power: {power:,}"
        ),

        # Alliance
        "alliance_title":        "🤝 *Alliance*",
        "alliance_yours":        "Your alliance: *{name}*\nMembers: {count}\nLeader: {leader}",
        "alliance_none":         "You are not in any alliance.",
        "alliance_create_btn":   "➕ Create Alliance",
        "alliance_join_btn":     "🔗 Join Alliance",
        "alliance_ask_name":     "✏️ Type the name for your new alliance:",
        "alliance_created":      "🤝 Alliance *{name}* created!\nYou are the founder. Others can join via *Alliance → Join Alliance*.",
        "alliance_exists":       "⚠️ An alliance named *{name}* already exists!",
        "alliance_already_in":   "You are already a member of *{name}*.",
        "alliance_pick":         "🔗 *Join an Alliance* — pick one:",
        "alliance_none_exist":   "No alliances yet. Create one first!",
        "alliance_joined":       "✅ Joined *{name}*!\nMembers: {count}",
        "alliance_not_found":    "❌ Alliance *{name}* not found.",
        "alliance_cancel_btn":   "❌ Cancel",

        # Leaderboard
        "lb_title":              "🏆 *World Leaderboard*",
        "lb_row":                "{medal} {country} — {player}\n   💰${money:,} | ⚔️{power:,} | 🏭Lv.{industry} | {wins}W/{losses}L",
        "lb_empty":              "No players yet — use /start!",

        # Settings
        "settings_title":        "⚙️ *Settings*",
        "settings_sub":          "Current language: *English*",
        "settings_lang_btn":     "🌐 Change Language",

        # Errors / misc
        "not_started":           "You haven't joined yet! Send /start to begin.",
        "income_note":           "\n💵 *+${amount:,} bank income collected!*",
        "no_items":              "No items available in this category for your country.",
    },

    "fa": {
        # Language selection
        "select_lang":           "🌐 *به بازی تسخیر جهان خوش آمدید!*\n\nلطفاً زبان خود را انتخاب کنید:",
        "lang_btn_en":           "🇬🇧 English",
        "lang_btn_fa":           "🇮🇷 فارسی",
        "lang_set":              "✅ زبان فارسی انتخاب شد!",

        # Already playing
        "already_playing":       "شما در حال حاضر *{country}* را بازی می‌کنید. از منوی زیر استفاده کنید.",

        # Country selection
        "choose_country":        "🌍 کشور خود را انتخاب کنید:\n❌ = قبلاً توسط بازیکن دیگری انتخاب شده",
        "country_taken_alert":   "{country} توسط {player} گرفته شده!",
        "country_taken_text":    "⚠️ *{country}* توسط *{player}* انتخاب شده! کشور دیگری انتخاب کنید:",
        "welcome_ingame":        (
            "🎉 شما اکنون *{country}* را بازی می‌کنید!\n\n"
            "💰 پول اولیه: ${money:,}\n"
            "🏭 سطح صنعت: ۱\n"
            "✈️ نیروی هوایی: {fighters}\n\n"
            "از دکمه‌های منو برای بازی استفاده کنید:"
        ),

        # Main menu buttons (Reply Keyboard)
        "btn_profile":           "👤 پروفایل",
        "btn_economy":           "💰 اقتصاد",
        "btn_military":          "🪖 نظامی",
        "btn_market":            "🛒 بازار",
        "btn_banks":             "🏦 بانک‌ها",
        "btn_factories":         "🏭 کارخانه‌ها",
        "btn_alliance":          "🤝 اتحاد",
        "btn_war":               "⚔️ جنگ",
        "btn_leaderboard":       "🏆 رتبه‌بندی",
        "btn_settings":          "⚙️ تنظیمات",

        # Profile
        "profile_header":        "🌍 *{country}* — {username}",
        "profile_money":         "💰 پول: ${money:,}",
        "profile_banks":         "🏦 بانک‌ها: {banks} (+${income:,}/ساعت)",
        "profile_factories":     "🏭 کارخانه‌ها: {factories} | صنعت: سطح {industry}",
        "profile_power":         "⚔️ قدرت کل: {power:,}",
        "profile_branch":        "{branch}: {units} واحد | 💪 {power:,}",
        "profile_alliance":      "🤝 اتحاد: {alliance}",
        "profile_record":        "🏆 {wins} برد  💀 {losses} باخت",
        "profile_none":          "ندارد",
        "profile_footer":        "از دکمه‌های منو استفاده کنید.",

        # Economy overview
        "economy_title":         "💰 *اقتصاد — {country}*",
        "economy_money":         "💰 خزانه: ${money:,}",
        "economy_banks":         "🏦 بانک‌ها: {banks} (${income:,}/ساعت درآمد غیرفعال)",
        "economy_factories":     "🏭 کارخانه‌ها: {factories} | صنعت سطح {industry}",
        "economy_power":         "⚔️ قدرت نظامی: {power:,}",
        "economy_income_note":   "از *بانک‌ها* برای ساخت بانک استفاده کنید. از *کارخانه‌ها* برای ارتقاء صنعت.",

        # Banks
        "banks_title":           "🏦 *بانک‌ها — {country}*",
        "banks_current":         "بانک‌های فعلی: {banks}\nدرآمد ساعتی: ${income:,}/ساعت\nموجودی: ${money:,}",
        "banks_build_btn":       "🏦 ساخت بانک — ${cost:,}",
        "bank_built":            "🏦 *بانک #{num} ساخته شد!*\nتعداد: {banks} | درآمد: ${income:,}/ساعت\nموجودی: ${money:,}",
        "not_enough":            "❌ پول کافی ندارید! نیاز: ${need:,} — موجودی: ${have:,}",

        # Factories
        "factories_title":       "🏭 *کارخانه‌ها و صنعت — {country}*",
        "factories_current":     (
            "کارخانه‌های ساخته شده: {factories}\n"
            "سطح صنعت: *{industry}*\n\n"
            "🔓 سطح ۱ — واحدهای پایه\n"
            "🔓 سطح ۲ — واحدهای متوسط\n"
            "🔓 سطح ۳ — واحدهای پیشرفته\n"
            "🔓 سطح ۴ — واحدهای نخبه"
        ),
        "factories_build_btn":   "🏭 ساخت کارخانه — ${cost:,}",
        "factory_built":         (
            "🏭 *کارخانه #{num} ساخته شد!*\n"
            "سطح صنعت: *{industry}* — واحدهای جدید فروشگاه باز شد!\n"
            "موجودی: ${money:,}\nکارخانه بعدی: ${next_cost:,}"
        ),

        # Military
        "military_title":        "🗺 *{country} — موجودی نظامی*\nیک شاخه انتخاب کنید:",
        "branch_power_line":     "قدرت شاخه: {power:,}",
        "unit_line":             "{icon} *{name}* ×{count}\n   {type}\n   ⚔️{atk}  🛡{df}  ⚡{spd}  💪{cv}/واحد",
        "back_btn":              "⬅️ برگشت",

        # Shop
        "shop_title":            "🛒 *فروشگاه نظامی — {country}*",
        "shop_sub":              "💰 ${money:,}  |  🏭 صنعت سطح {industry}\nیک دسته انتخاب کنید. 🔒 = نیاز به صنعت بیشتر.",
        "shop_cat_title":        "🛒 *{cat} — {country}*\n💰 ${money:,}  🏭 سطح {industry}\n🔒 = قفل (کارخانه بسازید):",
        "shop_locked_alert":     "🔒 برای باز کردن این واحد کارخانه بسازید!",
        "shop_item_detail":      (
            "🛒 *{name}*\n"
            "نوع: {type}\n"
            "⚔️ حمله: {atk}  🛡 دفاع: {df}  ⚡ سرعت: {spd}\n"
            "💪 ارزش رزمی: {cv}/واحد\n"
            "💰 قیمت: ${cost:,}\n"
            "🏭 صنعت مورد نیاز: سطح {ir}\n\n"
            "یک واحد خریداری شود؟"
        ),
        "shop_bought":           (
            "✅ *{name} خریداری شد!*\n"
            "اضافه به: {branch}\n"
            "💪 ارزش رزمی: {cv}/واحد\n"
            "💰 موجودی: ${money:,}\n"
            "⚔️ قدرت کل: {power:,}"
        ),
        "shop_not_enough":       "❌ پول کافی ندارید! نیاز: ${need:,} — موجودی: ${have:,}",
        "shop_keep":             "🛒 ادامه خرید",
        "shop_profile":          "📊 پروفایل من",
        "shop_confirm_btn":      "✅ تأیید",
        "shop_cancel_btn":       "❌ لغو",

        # Shop category labels
        "scat_air":              "✈️ نیروی هوایی",
        "scat_tanks":            "🛡 تانک‌ها",
        "scat_infantry":         "🪖 پیاده‌نظام",
        "scat_navy":             "🚢 نیروی دریایی",
        "scat_missiles":         "🚀 موشک‌ها",
        "scat_air_defense":      "🛡 پدافند هوایی",

        # Branch labels
        "branch_ground":         "🪖 نیروی زمینی",
        "branch_air":            "✈️ نیروی هوایی",
        "branch_missile":        "🚀 نیروی موشکی",
        "branch_air_defense":    "🛡 پدافند هوایی",
        "branch_navy":           "🚢 نیروی دریایی",
        "branch_intelligence":   "🕵️ اطلاعات",

        # War / Attack
        "war_title":             "⚔️ *جنگ — هدف خود را انتخاب کنید:*",
        "war_no_targets":        "هنوز بازیکن دیگری نیست. دوستانتان را دعوت کنید!",
        "war_cooldown":          "⏳ تا *{mins}* دقیقه دیگر می‌توانید به *{player}* حمله کنید.",
        "battle_victory":        (
            "⚔️ *گزارش نبرد*\n\n"
            "🏆 *{attacker}* بر *{defender}* پیروز شد!\n\n"
            "📊 امتیاز:\n  {attacker}: {ar:,} ✅\n  {defender}: {dr:,} ❌\n\n"
            "💰 غنیمت: +${plunder:,}\n"
            "⚠️ هر دو طرف تلفات دادند (۱۰–۲۵٪)\n"
            "💪 قدرت باقی‌مانده شما: {power:,}"
        ),
        "battle_defeat":         (
            "⚔️ *گزارش نبرد*\n\n"
            "💀 *{attacker}* توسط *{defender}* شکست خورد!\n\n"
            "📊 امتیاز:\n  {attacker}: {ar:,} ❌\n  {defender}: {dr:,} ✅\n\n"
            "💰 از دست رفت: ${plunder:,}\n"
            "⚠️ هر دو طرف تلفات دادند (۱۰–۲۵٪)\n"
            "💪 قدرت باقی‌مانده شما: {power:,}"
        ),
        "notif_defended":        (
            "🚨 *{attacker} به شما حمله کرد!*\n\n"
            "✅ نیروهای شما حمله را دفع کردند!\n"
            "{attacker}: {ar:,}  |  شما: {dr:,}\n"
            "🛡 خزانه محافظت شد!\nقدرت باقی‌مانده: {power:,}"
        ),
        "notif_lost":            (
            "🚨 *{attacker} به شما حمله کرد!*\n\n"
            "💀 نیروهای شما شکست خوردند.\n"
            "{attacker}: {ar:,}  |  شما: {dr:,}\n"
            "💰 از دست رفت: ${plunder:,}\nقدرت باقی‌مانده: {power:,}"
        ),

        # Alliance
        "alliance_title":        "🤝 *اتحاد*",
        "alliance_yours":        "اتحاد شما: *{name}*\nاعضا: {count}\nرهبر: {leader}",
        "alliance_none":         "شما در هیچ اتحادی عضو نیستید.",
        "alliance_create_btn":   "➕ ایجاد اتحاد",
        "alliance_join_btn":     "🔗 پیوستن به اتحاد",
        "alliance_ask_name":     "✏️ نام اتحاد جدید خود را بنویسید:",
        "alliance_created":      "🤝 اتحاد *{name}* ایجاد شد!\nشما بنیان‌گذار هستید. دیگران می‌توانند از *اتحاد ← پیوستن* بپیوندند.",
        "alliance_exists":       "⚠️ اتحادی با نام *{name}* قبلاً وجود دارد!",
        "alliance_already_in":   "شما در حال حاضر عضو *{name}* هستید.",
        "alliance_pick":         "🔗 *پیوستن به اتحاد* — یکی را انتخاب کنید:",
        "alliance_none_exist":   "هنوز اتحادی وجود ندارد. ابتدا یکی بسازید!",
        "alliance_joined":       "✅ به *{name}* پیوستید!\nاعضا: {count}",
        "alliance_not_found":    "❌ اتحاد *{name}* پیدا نشد.",
        "alliance_cancel_btn":   "❌ لغو",

        # Leaderboard
        "lb_title":              "🏆 *رتبه‌بندی جهانی*",
        "lb_row":                "{medal} {country} — {player}\n   💰${money:,} | ⚔️{power:,} | 🏭سطح{industry} | {wins}برد/{losses}باخت",
        "lb_empty":              "هنوز بازیکنی نیست — /start را بزنید!",

        # Settings
        "settings_title":        "⚙️ *تنظیمات*",
        "settings_sub":          "زبان فعلی: *فارسی*",
        "settings_lang_btn":     "🌐 تغییر زبان",

        # Errors / misc
        "not_started":           "هنوز به بازی نپیوسته‌اید! /start را بزنید.",
        "income_note":           "\n💵 *+${amount:,} درآمد بانک دریافت شد!*",
        "no_items":              "موردی در این دسته برای کشور شما وجود ندارد.",
    },
}

def t(lang, key, **kw):
    """Translate string key in the given language, falling back to EN."""
    s = STRINGS.get(lang, STRINGS["en"]).get(key) or STRINGS["en"].get(key, key)
    return s.format(**kw) if kw else s

def pl(player_or_lang):
    """Get language string from player dict or lang code."""
    if isinstance(player_or_lang, dict):
        return player_or_lang.get("lang", "en")
    return player_or_lang if player_or_lang in STRINGS else "en"

# ══════════════════════════════════════════════════════════════════════════════
# COUNTRY META
# ══════════════════════════════════════════════════════════════════════════════

COUNTRIES = {
    "🇮🇷 Iran":          "iran",
    "🇺🇸 USA":           "usa",
    "🇷🇺 Russia":        "russia",
    "🇨🇳 China":         "china",
    "🇬🇧 UK":            "uk",
    "🇮🇱 Israel":        "israel",
    "🇰🇵 North Korea":   "north_korea",
    "🇩🇪 Germany":       "germany",
    "🇹🇷 Turkey":        "turkey",
    "🇫🇷 France":        "france",
    "🇯🇵 Japan":         "japan",
    "🇮🇳 India":         "india",
    "🇵🇰 Pakistan":      "pakistan",
    "🇰🇷 South Korea":   "south_korea",
}
COUNTRY_LABELS = {v: k for k, v in COUNTRIES.items()}

STARTING_MONEY        = 10_000
BANK_COST             = 2_000
BANK_INCOME_PER_HOUR  = 500
FACTORY_BASE_COST     = 3_000

BRANCHES = ["ground", "air", "missile", "air_defense", "navy", "intelligence"]

SHOP_CATS = ["air", "tanks", "infantry", "navy", "missiles", "air_defense"]
SHOP_TO_BRANCH = {
    "air": "air", "tanks": "ground", "infantry": "ground",
    "navy": "navy", "missiles": "missile", "air_defense": "air_defense",
}

# ══════════════════════════════════════════════════════════════════════════════
# DATA HELPERS
# ══════════════════════════════════════════════════════════════════════════════

def u(name, t_, atk, df, spd, cnt):
    return {"name": name, "type": t_, "attack": atk, "defense": df, "speed": spd, "count": cnt}

def si(name, t_, cost, atk, df, spd, ir):
    return {"name": name, "type": t_, "cost": cost, "attack": atk, "defense": df, "speed": spd, "industry_req": ir}

# ══════════════════════════════════════════════════════════════════════════════
# COUNTRY MILITARY TEMPLATES  (starting equipment)
# ══════════════════════════════════════════════════════════════════════════════

COUNTRY_MILITARY_TEMPLATES = {
    "usa": {
        "ground": [u("M1A2 Abrams","MBT",180,200,70,5), u("M2 Bradley","IFV",120,130,65,8), u("M109 Paladin","SPG",160,75,40,3)],
        "air":    [u("F-22 Raptor","Stealth Fighter",220,180,240,4), u("F-35 Lightning II","Multi-Role",200,170,220,4), u("F-16 Falcon","Fighter",155,135,200,2)],
        "missile":[u("Tomahawk BGM-109","Cruise",210,20,250,5), u("JASSM-ER","Air-Launched",195,20,235,4), u("Hellfire AGM-114","Air-Ground",155,10,300,8)],
        "air_defense":[u("Patriot PAC-3","SAM",50,260,155,3), u("THAAD","Terminal Defense",30,285,200,2), u("Aegis BMD","Naval SAM",65,265,180,2)],
        "navy":   [u("Nimitz CVN","Carrier",300,350,50,1), u("Arleigh Burke DDG","Destroyer",200,205,90,3), u("Virginia SSN","Attack Sub",255,185,80,2)],
        "intelligence":[u("CIA Special Ops","Covert",105,85,125,3), u("RQ-4 Global Hawk","ISR Drone",60,40,185,2), u("U-2 Spy Plane","Recon",50,30,200,1)],
    },
    "russia": {
        "ground": [u("T-90M Proryv","MBT",175,195,65,5), u("BMP-3","IFV",115,125,65,8), u("Tornado-G MLRS","Rocket Arty",175,60,80,3)],
        "air":    [u("Su-57 Felon","Stealth",210,175,235,3), u("Su-35S","Air Superiority",190,165,225,4), u("MiG-31 Foxhound","Interceptor",165,140,250,3)],
        "missile":[u("Kalibr 3M-54","Cruise",215,15,260,5), u("Iskander-M","Ballistic",225,10,245,4), u("Kinzhal","Hypersonic",245,10,360,3)],
        "air_defense":[u("S-400 Triumf","SAM",60,280,160,3), u("S-500 Prometey","Strategic SAM",50,305,185,1), u("Pantsir-S1","SHORAD",85,205,125,3)],
        "navy":   [u("Kuznetsov Carrier","Carrier",255,305,45,1), u("Borei SSBN","Nuclear Sub",285,205,50,2), u("Kirov Battlecruiser","Cruiser",225,245,60,1)],
        "intelligence":[u("GRU Spetsnaz","Covert",115,95,125,3), u("Orlan-10 UAV","ISR Drone",75,30,160,3), u("SVR Officers","Intel Unit",85,75,105,2)],
    },
    "china": {
        "ground": [u("Type 99A","MBT",170,190,70,5), u("Type 04A IFV","IFV",115,125,65,8), u("PLZ-05 SPH","SPG",165,75,55,3)],
        "air":    [u("J-20 Mighty Dragon","Stealth",205,170,230,4), u("J-16","Multi-Role",180,155,215,4), u("J-10C","Fighter",155,135,205,2)],
        "missile":[u("DF-41 ICBM","ICBM",285,10,305,2), u("DF-21D ASBM","Anti-Ship BM",235,10,285,4), u("DF-17 Hypersonic","HGV",255,10,345,3)],
        "air_defense":[u("HQ-9B","SAM",55,265,155,3), u("HQ-19","BMD",45,295,180,2), u("PGZ-09 AA","SHORAD",85,195,115,3)],
        "navy":   [u("Type 003 Carrier","Carrier",275,325,48,1), u("Type 055 Destroyer","Destroyer",195,215,85,3), u("Type 094A SSBN","Nuclear Sub",265,195,55,2)],
        "intelligence":[u("MSS Agents","Intel",95,85,110,3), u("CH-4 Rainbow UAV","ISR Drone",80,35,170,3), u("BeiDou Recon Sat","Sat Recon",60,50,190,2)],
    },
    "iran": {
        "ground": [u("Zulfiqar MBT","MBT",150,160,60,5), u("T-72S","MBT",130,150,60,5), u("Raad SPH","SPG",145,65,50,3)],
        "air":    [u("F-14 Tomcat","Fighter",155,140,210,4), u("Kowsar","Domestic Fighter",130,110,190,3), u("Su-24 Fencer","Strike",145,125,195,3)],
        "missile":[u("Shahab-3","Ballistic",190,10,225,4), u("Fateh-110","SRBM",170,10,235,5), u("Zolfaghar","Ballistic",185,10,240,4)],
        "air_defense":[u("Bavar-373","Long-Range SAM",50,255,145,2), u("Khordad-15","Med SAM",60,230,125,3), u("Tor-M1","Short SAM",55,215,110,3)],
        "navy":   [u("Moudge Frigate","Frigate",160,160,70,2), u("Ghadir Sub","Midget Sub",180,150,40,3), u("Kilo-class Sub","Sub",200,170,45,1)],
        "intelligence":[u("IRGC Quds Force","Covert",125,105,115,3), u("Shahed-129 UAV","Strike Drone",95,35,155,4), u("Mohajer-6 UAV","ISR Drone",80,30,145,3)],
    },
    "uk": {
        "ground": [u("Challenger 2","MBT",165,195,60,5), u("Warrior IFV","IFV",110,120,65,6), u("AS-90 Braveheart","SPG",155,70,45,3)],
        "air":    [u("Typhoon FGR4","Multi-Role",195,165,225,5), u("F-35B Lightning","Stealth",195,168,218,3), u("Tornado GR4","Strike",155,135,200,2)],
        "missile":[u("Storm Shadow","Cruise",195,15,245,4), u("Brimstone 2","Air-Ground",155,10,265,6), u("Trident II D5","SLBM",295,10,315,2)],
        "air_defense":[u("Sky Sabre CAMM","SAM",55,255,155,3), u("Rapier FSC","Short SAM",60,215,130,3), u("Type 45 Aster 30","Naval SAM",65,245,165,2)],
        "navy":   [u("HMS Queen Elizabeth","Carrier",265,315,46,1), u("Type 45 Destroyer","Destroyer",190,200,88,2), u("Astute SSN","Attack Sub",240,175,55,2)],
        "intelligence":[u("MI6 Agents","Intel",110,95,120,3), u("Reaper MQ-9","ISR Drone",90,40,180,2), u("Sentinel R1","Recon",55,35,185,1)],
    },
    "israel": {
        "ground": [u("Merkava Mk4","MBT",175,215,62,5), u("Namer IFV","Heavy IFV",120,150,58,6), u("M109 Doher","SPG",155,75,45,3)],
        "air":    [u("F-35I Adir","Stealth",210,178,220,4), u("F-15I Ra'am","Strike",198,165,220,4), u("F-16I Sufa","Multi-Role",162,142,206,2)],
        "missile":[u("Jericho III","ICBM",275,10,295,2), u("Delilah","Loitering",175,10,255,5), u("Popeye Turbo","Stand-Off",185,10,245,4)],
        "air_defense":[u("Iron Dome","Rocket Intercept",30,275,185,4), u("David's Sling","Med SAM",40,292,178,2), u("Arrow 3","Exo-Atm",35,305,205,2)],
        "navy":   [u("Sa'ar 6 Corvette","Corvette",170,178,82,2), u("Dolphin Sub","Sub",215,170,45,2), u("Super Dvora Mk3","Patrol",90,80,115,3)],
        "intelligence":[u("Mossad Kidon","Covert",135,115,130,3), u("Heron TP UAV","ISR Drone",95,45,165,2), u("Unit 8200","Cyber Intel",115,105,135,2)],
    },
    "north_korea": {
        "ground": [u("Pokpung-ho MBT","MBT",145,155,55,5), u("M-2010 APC","APC",100,115,60,8), u("M-1978 Koksan","SPG",150,50,25,4)],
        "air":    [u("MiG-29 Fulcrum","Fighter",148,132,212,4), u("MiG-21bis","Fighter",112,100,196,4), u("Su-25 Frogfoot","Ground Attack",122,112,180,2)],
        "missile":[u("Hwasong-17 ICBM","ICBM",295,10,305,2), u("Pukkuksong-2","MRBM",230,10,265,3), u("KN-23","SRBM",200,10,275,4)],
        "air_defense":[u("KN-06","SAM",50,242,135,3), u("S-200 Volga","Long SAM",45,212,122,3), u("Strela-10M","Short SAM",55,188,105,4)],
        "navy":   [u("Sinpo-class Sub","Sub",180,145,35,2), u("Romeo-class Sub","Sub",152,132,30,3), u("Najin Frigate","Frigate",132,142,55,1)],
        "intelligence":[u("RGB Agents","Intel",108,88,108,3), u("Recon Satellite","Sat",58,42,185,1), u("Haetmuri UAV","ISR Drone",78,32,148,3)],
    },
    "germany": {
        "ground": [u("Leopard 2A7+","MBT",178,208,68,5), u("Puma IFV","IFV",128,142,70,6), u("PzH 2000 SPH","SPG",168,78,55,3)],
        "air":    [u("Typhoon EF2000","Multi-Role",195,165,225,6), u("Tornado IDS","Strike",150,130,196,3), u("Tornado ECR","SEAD",142,122,192,1)],
        "missile":[u("Taurus KEPD 350","Cruise",202,15,238,4), u("IRIS-T SL","AAM",142,15,252,5), u("Patriot PAC-2 SM","SAM Missile",152,10,225,3)],
        "air_defense":[u("IRIS-T SLM","Med SAM",55,258,152,3), u("Patriot PAC-3 MSE","SAM",50,262,158,2), u("LeFlaSys Ozelot","SHORAD",68,202,118,3)],
        "navy":   [u("F125 Frigate","Frigate",175,188,80,2), u("Type 212A Sub","AIP Sub",212,172,45,2), u("K130 Corvette","Corvette",142,148,85,2)],
        "intelligence":[u("BND Agents","Intel",98,88,112,3), u("Heron 1 UAV","ISR Drone",78,38,162,2), u("Euro Hawk","Maritime Recon",62,42,178,1)],
    },
    "turkey": {
        "ground": [u("Altay MBT","MBT",168,188,65,5), u("ACV-15 IFV","IFV",108,122,65,7), u("T-155 Firtina","SPG",162,72,50,3)],
        "air":    [u("F-16C Block 70","Fighter",168,148,212,5), u("Bayraktar TB2","UCAV",122,62,152,3), u("F-16D Block 40","Fighter",152,138,206,2)],
        "missile":[u("Roketsan SOM-J","Cruise",188,15,242,4), u("BORA Ballistic","SRBM",198,10,252,3), u("CIRIT Rocket","Laser-Guided",132,10,268,6)],
        "air_defense":[u("HISAR-O+","Med SAM",55,248,142,3), u("S-400 Triumf","Long SAM",60,272,158,1), u("Hawk PIP III","Med SAM",52,218,122,3)],
        "navy":   [u("TCG Anadolu LHD","LHD",182,192,40,1), u("Barbaros Frigate","Frigate",162,168,75,2), u("Type 214 Sub","AIP Sub",208,168,45,2)],
        "intelligence":[u("MIT Agents","Intel",102,88,118,3), u("Akinci UCAV","Strike Drone",115,52,162,2), u("Bayraktar TB3","Naval UCAV",128,58,158,2)],
    },
    "france": {
        "ground": [u("Leclerc MBT","MBT",172,198,68,5), u("VBCI IFV","IFV",118,128,68,6), u("Caesar SPH","Wheeled SPG",162,72,75,3)],
        "air":    [u("Rafale F3R","Multi-Role",195,168,222,5), u("Mirage 2000-5","Fighter",172,148,210,3), u("Mirage 2000D","Strike",155,135,198,2)],
        "missile":[u("ASMP-A","Nuclear Cruise",235,10,295,2), u("Scalp EG","Cruise",192,15,240,4), u("Exocet AM39","Anti-Ship",170,10,250,4)],
        "air_defense":[u("Aster 30 SAMP/T","Long SAM",55,262,158,3), u("Crotale NG","Short SAM",60,218,128,3), u("Mistral SHORAD","SHORAD",58,198,112,3)],
        "navy":   [u("Charles de Gaulle","Carrier",262,312,47,1), u("FREMM Frigate","Frigate",188,198,82,3), u("Barracuda SSN","Attack Sub",242,178,55,2)],
        "intelligence":[u("DGSE Agents","Covert",108,92,118,3), u("Harfang UAV","ISR Drone",78,38,165,2), u("Pleiades Sat","Sat Recon",62,48,188,1)],
    },
    "japan": {
        "ground": [u("Type 10 MBT","MBT",172,202,70,5), u("Type 89 IFV","IFV",118,132,68,6), u("Type 99 SPH","SPG",165,78,58,3)],
        "air":    [u("F-35A","Stealth",200,170,220,4), u("F-15J Eagle","Air Superiority",188,162,220,4), u("F-2 Viper Zero","Fighter",155,138,205,2)],
        "missile":[u("Type 12 SSM","Anti-Ship",175,10,260,4), u("Type 88 SSM","Anti-Ship",162,10,245,4), u("ASM-3","Supersonic",198,10,290,4)],
        "air_defense":[u("PAC-3 Patriot","SAM",52,260,155,3), u("Type 03 SAM","Long SAM",55,248,145,3), u("Type 11 SAM","Short SAM",58,205,118,3)],
        "navy":   [u("Izumo DDH","Helicopter Carrier",252,295,48,1), u("Atago DDG","Destroyer",192,208,88,3), u("Soryu SSK","AIP Sub",218,172,48,2)],
        "intelligence":[u("CIRO Agents","Intel",95,88,112,3), u("RQ-4 Global Hawk","ISR Drone",62,42,188,2), u("P-1 Patrol","Maritime Patrol",58,38,178,1)],
    },
    "india": {
        "ground": [u("Arjun Mk2","MBT",168,192,62,5), u("BMP-2 Sarath","IFV",112,122,62,8), u("K9 Vajra SPH","SPG",162,72,55,3)],
        "air":    [u("Su-30MKI","Air Superiority",188,160,222,4), u("Rafale","Multi-Role",192,165,220,4), u("Tejas Mk1A","Fighter",152,132,200,2)],
        "missile":[u("BrahMos CM","Supersonic Cruise",215,10,290,5), u("Agni-V ICBM","ICBM",278,10,300,2), u("Prithvi-II","SRBM",175,10,228,4)],
        "air_defense":[u("S-400 Triumf","Long SAM",60,278,158,2), u("Akash NG SAM","Med SAM",55,238,138,4), u("Barak-8 SAM","Med SAM",52,242,142,3)],
        "navy":   [u("INS Vikrant","Carrier",268,318,48,1), u("Kolkata DDG","Destroyer",188,205,85,3), u("Kalvari SSK","AIP Sub",212,168,48,2)],
        "intelligence":[u("RAW Agents","Intel",105,90,115,3), u("Rustom-2 UAV","ISR Drone",82,38,165,3), u("RISAT-2 Sat","Sat Recon",60,48,188,2)],
    },
    "pakistan": {
        "ground": [u("Al-Khalid MBT","MBT",162,175,65,5), u("Al-Zarrar MBT","MBT",140,158,62,5), u("M109 Paladin","SPG",155,72,40,3)],
        "air":    [u("JF-17 Block III","Fighter",158,138,208,4), u("F-16 C/D","Fighter",162,142,208,4), u("Mirage V ROSE","Strike",138,118,195,2)],
        "missile":[u("Shaheen-III","MRBM",228,10,262,3), u("Babur Cruise","Cruise",188,10,245,4), u("Nasr SRBM","SRBM",185,10,258,5)],
        "air_defense":[u("HQ-9/P","Long SAM",55,258,148,2), u("FM-90 SAM","Short SAM",58,212,118,4), u("Anza MANPAD","SHORAD",52,185,108,4)],
        "navy":   [u("Agosta 90B","AIP Sub",198,162,42,2), u("PNS Zulfiquar","Frigate",158,162,72,2), u("PNS Alamgir","Frigate",152,158,70,2)],
        "intelligence":[u("ISI-ISID Agents","Intel",108,88,112,3), u("Burraq UCAV","Strike Drone",85,35,152,3), u("Shahpar-II UAV","ISR Drone",72,32,145,3)],
    },
    "south_korea": {
        "ground": [u("K2 Black Panther","MBT",178,210,70,5), u("K21 IFV","IFV",125,140,68,8), u("K9 Thunder SPH","SPG",168,80,60,3)],
        "air":    [u("KF-21 Boramae","Stealth Fighter",198,168,225,4), u("F-35A","Stealth",200,170,220,3), u("F-15K Slam Eagle","Strike",192,162,218,3)],
        "missile":[u("Hyunmoo-4","Ballistic",238,10,268,4), u("Taurus KEPD 350","Cruise",202,15,238,4), u("Spike NLOS","Anti-Tank",155,10,250,6)],
        "air_defense":[u("L-SAM","BMD SAM",42,288,175,2), u("Cheolmae-2","Med SAM",55,252,148,3), u("Hawk PIP III","Med SAM",52,218,122,4)],
        "navy":   [u("Sejong the Great DDG","Destroyer",198,215,88,3), u("KSS-III SSBN","Nuclear Sub",272,200,52,2), u("ROKS Marado LHD","LHD",178,188,42,1)],
        "intelligence":[u("NIS Agents","Intel",98,88,112,3), u("RQ-4 Global Hawk","ISR Drone",62,42,188,2), u("Heron TP UAV","ISR Drone",92,42,162,2)],
    },
}

# ══════════════════════════════════════════════════════════════════════════════
# COUNTRY SHOP CATALOG
# ══════════════════════════════════════════════════════════════════════════════

COUNTRY_SHOP = {
    "usa": {
        "air": [
            si("A-10 Thunderbolt II","Ground Attack",1_800,145,140,180,1),
            si("F/A-18 Super Hornet","Multi-Role",2_200,165,150,195,1),
            si("F-15C Eagle","Air Superiority",3_000,185,160,215,2),
            si("F-15E Strike Eagle","Strike",3_500,190,162,210,2),
            si("F-35A Lightning II","Stealth",5_000,200,170,220,2),
            si("F-22 Raptor","Stealth",8_000,220,180,240,3),
            si("B-2 Spirit","Stealth Bomber",10_000,230,155,190,3),
            si("B-21 Raider","Stealth Bomber",14_000,245,160,200,4),
        ],
        "tanks": [
            si("M60A3 Patton","MBT",800,120,140,55,1),
            si("M1 Abrams","MBT",1_500,150,170,65,1),
            si("M1A1 Abrams","MBT",2_500,165,185,68,2),
            si("M1A2 Abrams","MBT",4_000,180,200,70,2),
            si("M1A2 SEPv3","MBT",6_000,192,215,72,3),
            si("M10 Booker","Light Tank",3_500,158,168,65,2),
            si("Stryker MGS","Mobile Gun",1_000,100,110,72,1),
            si("M2 Bradley","IFV",1_200,110,120,62,1),
        ],
        "infantry": [
            si("Rifle Platoon","Light Infantry",200,40,30,60,1),
            si("Airborne (82nd)","Airborne",800,70,65,85,1),
            si("Ranger Team","Spec-Ops",500,65,50,80,1),
            si("Marine Raider","MARSOC",1_500,100,80,95,2),
            si("Green Beret","Special Forces",1_800,110,85,92,2),
            si("Delta Force","Tier-1 Ops",2_500,125,95,110,3),
            si("SEAL Team","Maritime SOF",2_500,125,95,110,3),
            si("JSOC Task Force","Joint SOF",4_500,145,110,115,4),
        ],
        "navy": [
            si("Oliver Hazard Perry FFG","Frigate",3_000,140,145,75,1),
            si("Ticonderoga CG","Cruiser",6_000,185,195,80,2),
            si("Arleigh Burke DDG","Destroyer",8_000,200,205,90,2),
            si("Zumwalt DDG-1000","Stealth Destroyer",12_000,220,215,85,3),
            si("Los Angeles SSN","Attack Sub",9_000,230,172,78,2),
            si("Seawolf SSN","Attack Sub",13_000,250,185,80,3),
            si("Ohio SSBN","Nuclear Sub",16_000,275,198,55,3),
            si("Gerald R. Ford CVN","Supercarrier",25_000,320,360,55,4),
        ],
        "missiles": [
            si("Javelin ATGM","Anti-Tank",500,140,5,200,1),
            si("Stinger MANPAD","Anti-Air",400,110,5,250,1),
            si("Hellfire AGM-114","Air-Ground",1_200,155,10,300,1),
            si("Tomahawk BGM-109","Cruise",3_000,210,20,250,2),
            si("JASSM-ER","Stealth Cruise",4_500,198,20,235,2),
            si("ATACMS M39","Ballistic",5_500,205,15,280,2),
            si("Hypersonic AGM-183A","Hypersonic",13_000,240,10,350,3),
            si("Minuteman III ICBM","ICBM",16_000,280,10,310,4),
        ],
        "air_defense": [
            si("M167 VADS","Close-In AA",800,50,160,90,1),
            si("Avenger SHORAD","Short SAM",1_200,55,185,100,1),
            si("Hawk PIP III","Med SAM",3_000,60,220,130,2),
            si("Patriot PAC-2","SAM",7_000,55,248,150,2),
            si("Patriot PAC-3","SAM",10_000,52,262,155,3),
            si("THAAD","BMD",15_000,32,288,200,3),
            si("Aegis Ashore","BMD",13_000,65,268,180,3),
            si("HELIOS Laser","Directed Energy",11_000,42,272,252,4),
        ],
    },
    "russia": {
        "air": [
            si("Su-25 Frogfoot","Ground Attack",1_200,115,108,178,1),
            si("Su-27 Flanker","Air Superiority",2_500,168,148,222,2),
            si("Su-30SM","Multi-Role",3_500,182,155,218,2),
            si("Su-34 Fullback","Strike",4_000,185,158,210,2),
            si("Su-35S","Air Superiority",5_500,190,165,225,3),
            si("Su-57 Felon","Stealth",9_000,210,175,235,3),
            si("MiG-31BM","Interceptor",4_500,168,142,252,2),
            si("Tu-160 Blackjack","Strategic Bomber",12_000,235,150,195,3),
        ],
        "tanks": [
            si("T-72B3","MBT",1_500,142,162,65,1),
            si("T-80BVM","MBT",2_800,158,178,70,2),
            si("T-90M Proryv","MBT",4_500,175,195,65,2),
            si("T-14 Armata","Next-Gen MBT",8_000,192,218,72,3),
            si("BMP-2","IFV",1_000,95,108,65,1),
            si("BMP-3","IFV",1_800,115,125,65,2),
            si("BTR-82A","APC",800,80,98,78,1),
            si("Terminator BMPT","Tank Support",3_500,160,165,60,2),
        ],
        "infantry": [
            si("Motor Rifle Unit","Infantry",200,38,32,58,1),
            si("VDV Airborne","Airborne",900,72,62,88,1),
            si("Spetsnaz GRU","Spec-Ops",2_000,118,92,122,2),
            si("Alpha Group FSB","Counter-Terror",2_500,125,98,118,2),
            si("Vympel Group","Covert Ops",3_000,130,102,122,3),
            si("Naval Infantry","Marines",1_000,80,70,80,1),
            si("OSN Vityaz","SWAT Unit",2_200,115,90,110,3),
            si("PMC Wagner Assault","PMC Assault",3_500,140,108,105,3),
        ],
        "navy": [
            si("Admiral Grigorovich","Frigate",4_000,158,165,78,2),
            si("Slava Cruiser","Cruiser",7_000,215,235,60,2),
            si("Kilo-class Sub","Diesel Sub",5_000,185,158,42,2),
            si("Yasen SSN","Attack Sub",11_000,248,188,52,3),
            si("Borei SSBN","Nuclear Sub",15_000,285,205,50,3),
            si("Kirov Battlecruiser","Cruiser",13_000,228,248,60,3),
            si("Kuznetsov Carrier","Carrier",18_000,258,308,45,4),
            si("Gepard Frigate","Frigate",2_800,138,142,72,1),
        ],
        "missiles": [
            si("9M133 Kornet ATGM","Anti-Tank",500,135,5,195,1),
            si("Igla MANPAD","Anti-Air",400,108,5,245,1),
            si("Iskander-M","Ballistic",5_000,225,10,245,2),
            si("Kalibr 3M-54","Cruise",4_000,215,15,260,2),
            si("Kinzhal","Hypersonic",10_000,245,10,360,3),
            si("Avangard HGV","Hypersonic Glide",18_000,290,10,420,4),
            si("Sarmat ICBM","Heavy ICBM",20_000,305,10,320,4),
            si("Zircon","Hypersonic Cruise",12_000,252,10,378,3),
        ],
        "air_defense": [
            si("ZSU-23-4 Shilka","SPAAG",800,58,155,78,1),
            si("Tor-M2","Short SAM",2_000,62,215,118,1),
            si("Buk-M3","Med SAM",4_000,65,245,135,2),
            si("Pantsir-S1","SHORAD",3_500,85,205,125,2),
            si("S-400 Triumf","Long SAM",10_000,62,282,162,3),
            si("S-500 Prometey","Strategic",18_000,52,308,188,4),
            si("S-350 Poliment","Med SAM",7_000,60,258,148,2),
            si("Pantsir-SM","Advanced SHORAD",6_000,88,225,135,3),
        ],
    },
    "china": {
        "air": [
            si("J-11B","Air Superiority",2_500,165,148,218,2),
            si("J-10C","Multi-Role",3_000,155,135,205,2),
            si("J-16","Multi-Role Strike",4_500,180,155,215,2),
            si("J-20 Mighty Dragon","Stealth",9_000,205,170,230,3),
            si("J-35 Carrier Fighter","Stealth",8_000,198,165,225,3),
            si("H-6K Bomber","Strategic Bomber",6_000,205,135,190,2),
            si("JH-7A","Strike",2_200,148,132,198,2),
            si("J-7G","Fighter",600,98,88,192,1),
        ],
        "tanks": [
            si("Type 96A","MBT",2_500,148,162,60,2),
            si("Type 99","MBT",3_500,165,182,68,2),
            si("Type 99A","MBT",5_000,170,190,70,3),
            si("Type 15 Light Tank","Light Tank",2_000,135,148,72,2),
            si("ZBD-04A IFV","IFV",1_800,112,125,65,2),
            si("PLZ-05 SPH","SPG",2_500,165,75,55,2),
            si("Type 59","MBT",500,95,108,50,1),
            si("Type 88 MBT","MBT",1_200,120,138,58,1),
        ],
        "infantry": [
            si("PLA Infantry Unit","Infantry",200,38,30,55,1),
            si("Marine Corps Unit","Marines",800,68,62,78,1),
            si("Airborne 15th Corps","Airborne",900,70,62,88,1),
            si("Snow Leopard Commando","Counter-Terror",2_000,112,90,108,2),
            si("SOF Falcon Unit","Spec-Ops",2_500,122,95,115,2),
            si("PLA Special Recon","LRRP",1_800,108,85,110,2),
            si("Night Tiger Unit","Spec-Ops",2_200,115,88,112,2),
            si("Rocket Force Ground","PLARF Ground",4_000,138,105,100,3),
        ],
        "navy": [
            si("Type 054A Frigate","Frigate",3_500,152,162,78,1),
            si("Type 052C Destroyer","Destroyer",5_000,178,188,85,2),
            si("Type 055 Destroyer","Cruiser",9_000,195,215,85,2),
            si("Type 093 SSN","Attack Sub",8_000,248,185,52,2),
            si("Type 094A SSBN","Nuclear Sub",14_000,265,195,55,3),
            si("Type 003 Carrier","Carrier",22_000,275,325,48,4),
            si("Type 075 LHD","Amphib Ship",8_500,178,195,42,2),
            si("Type 056A Corvette","Corvette",2_500,132,142,80,1),
        ],
        "missiles": [
            si("HJ-10 ATGM","Anti-Tank",500,135,5,195,1),
            si("QW-18 MANPAD","Anti-Air",400,105,5,242,1),
            si("DF-11 SRBM","Ballistic",3_000,185,10,255,2),
            si("DF-21D ASBM","Anti-Ship BM",6_000,235,10,285,2),
            si("DF-26 IRBM","Ballistic",9_000,248,10,292,3),
            si("DF-17 HGV","Hypersonic",11_000,255,10,345,3),
            si("DF-41 ICBM","ICBM",18_000,285,10,305,4),
            si("CJ-10 Cruise","Cruise",4_500,205,15,255,2),
        ],
        "air_defense": [
            si("PGZ-09 SPAAG","SPAAG",800,85,192,112,1),
            si("HQ-7B","Short SAM",1_800,58,208,118,1),
            si("HQ-16","Med SAM",4_500,55,248,138,2),
            si("HQ-9B","Long SAM",9_000,55,265,155,3),
            si("HQ-19","BMD SAM",15_000,48,298,180,3),
            si("FD-2000","Export SAM",7_000,55,258,148,2),
            si("HQ-22","Med SAM",5_000,58,252,142,2),
            si("Type 1130 CIWS","Close-In",2_500,80,215,118,2),
        ],
    },
    "iran": {
        "air": [
            si("MiG-29 Fulcrum","Fighter",1_200,142,128,210,1),
            si("F-7M Airguard","Fighter",800,105,95,192,1),
            si("Saeqeh-2","Domestic Fighter",1_500,128,108,195,1),
            si("Kowsar","Domestic",2_000,130,110,190,2),
            si("F-14 Tomcat upgraded","Interceptor",3_500,158,142,212,2),
            si("Su-24MK Fencer","Strike",2_500,145,125,195,2),
            si("Qaher-313","Prototype",4_000,138,118,200,3),
            si("Shafaq UCAV","Armed Drone",2_000,108,58,165,2),
        ],
        "tanks": [
            si("T-55","MBT",400,88,105,48,1),
            si("T-72S","MBT",1_500,130,150,60,1),
            si("Zulfiqar-1","MBT",2_000,142,152,58,2),
            si("Zulfiqar-3","MBT",3_000,152,162,60,2),
            si("Karrar MBT","MBT",4_500,162,175,62,3),
            si("BMP-2","IFV",900,88,105,62,1),
            si("Boragh IFV","Domestic IFV",1_200,95,112,60,1),
            si("Tosan Light Tank","Light Tank",800,82,98,68,1),
        ],
        "infantry": [
            si("IRGC Infantry","Guard Corps",200,42,35,55,1),
            si("Basij Militia","Militia",100,30,22,45,1),
            si("Saberin Brigade","Spec-Ops",1_500,105,82,108,2),
            si("IRGC Airborne","Airborne",900,72,62,85,1),
            si("Quds Force Operatives","Covert Ops",2_500,128,102,115,2),
            si("65th Airborne","Spec-Ops",1_800,108,88,108,2),
            si("IRGC Naval Infantry","Marines",800,68,60,78,1),
            si("Hazrat-Abbas Brigade","Elite Guard",3_000,135,108,110,3),
        ],
        "navy": [
            si("Sina-class Patrol","Patrol Boat",500,80,78,105,1),
            si("Houdong Missile Boat","Fast Attack",800,108,88,115,1),
            si("Moudge Frigate","Frigate",3_000,160,160,70,2),
            si("Ghadir-class Sub","Midget Sub",1_800,178,148,38,2),
            si("Kilo-class Sub","Diesel Sub",5_000,200,170,45,3),
            si("Fateh Sub","Domestic Sub",3_500,178,155,40,2),
            si("Shahid Darvishi Sub","Domestic Sub",4_000,182,158,42,3),
            si("Makran Support Ship","Forward Base",2_000,80,108,30,2),
        ],
        "missiles": [
            si("Toophan ATGM","Anti-Tank",400,128,5,195,1),
            si("Misagh-3 MANPAD","Anti-Air",350,105,5,248,1),
            si("Fateh-110","SRBM",2_500,170,10,235,1),
            si("Zolfaghar","Ballistic",3_500,185,10,240,2),
            si("Shahab-3","MRBM",4_500,190,10,225,2),
            si("Sejjil-2","MRBM",6_000,205,10,238,2),
            si("Haj Qasem","Ballistic",5_000,195,10,242,2),
            si("Paveh CM","Long-Range Cruise",5_500,198,12,245,3),
        ],
        "air_defense": [
            si("ZU-23-2 AA Gun","Anti-Aircraft",400,52,148,88,1),
            si("Tor-M1","Short SAM",2_500,55,215,110,2),
            si("Raad SAM","Med SAM",3_500,58,228,122,2),
            si("Khordad-15","Long SAM",6_000,60,230,125,3),
            si("Bavar-373","Long SAM",10_000,52,258,145,3),
            si("3rd Khordad","Mobile SAM",7_000,58,238,130,3),
            si("Sayyad-4B","Advanced SAM",8_500,55,248,138,3),
            si("Herz-9 SAM","Short SAM",1_500,55,208,115,1),
        ],
    },
    "uk": {
        "air": [
            si("Tornado GR4","Strike",2_000,155,135,200,1),
            si("Typhoon FGR4","Multi-Role",4_500,195,165,225,2),
            si("F-35B Lightning","Stealth STOVL",7_000,195,168,218,2),
            si("Protector RG1","Armed UAV",2_500,90,42,180,2),
            si("P-8 Poseidon","Maritime Patrol",3_000,78,52,185,2),
            si("Taranis UCAV","Stealth UCAV",9_000,185,145,215,3),
            si("Hawk T2","Trainer/Light",800,90,85,192,1),
            si("RC-135 Rivet Joint","SIGINT",2_000,52,38,192,2),
        ],
        "tanks": [
            si("Warrior IFV","IFV",1_200,110,120,65,1),
            si("Challenger 2","MBT",3_500,165,195,60,2),
            si("Challenger 2 TES","Uparmored MBT",5_000,172,210,60,2),
            si("Challenger 3","Upgraded MBT",7_000,178,218,62,3),
            si("Ajax Scout Vehicle","Scout IFV",2_500,112,132,68,2),
            si("Mastiff PPV","Protected Patrol",900,75,110,65,1),
            si("AS-90 Braveheart","SPG",2_000,155,70,45,2),
            si("FV101 Scorpion","Light Tank",700,88,98,72,1),
        ],
        "infantry": [
            si("Royal Marines","Marines",900,75,65,82,1),
            si("Parachute Regiment","Airborne",1_200,88,72,88,1),
            si("SAS Squadron","Spec-Ops",2_500,128,98,115,2),
            si("SBS Unit","Maritime SOF",2_500,128,98,115,2),
            si("SFSG Unit","Support Group",2_000,115,90,110,2),
            si("Gurkha Rifles","Elite Light",1_000,82,70,85,1),
            si("E Squadron","Classified",4_000,148,112,120,4),
            si("Regular Infantry","Infantry",200,40,32,58,1),
        ],
        "navy": [
            si("Type 23 Frigate","Frigate",4_000,158,165,78,2),
            si("Type 31 Frigate","Frigate",5_000,165,172,82,2),
            si("Type 26 City Frigate","ASW Frigate",8_000,182,192,85,2),
            si("Type 45 Destroyer","Destroyer",9_000,190,200,88,3),
            si("Astute SSN","Attack Sub",12_000,240,175,55,3),
            si("Vanguard SSBN","Nuclear Sub",16_000,278,195,50,3),
            si("HMS Queen Elizabeth","Carrier",22_000,265,315,46,4),
            si("River-class OPV","Patrol Vessel",1_000,75,82,78,1),
        ],
        "missiles": [
            si("Javelin ATGM","Anti-Tank",500,138,5,200,1),
            si("Starstreak SHORAD","Anti-Air",600,115,5,252,1),
            si("Brimstone 2","Air-Ground",2_000,155,10,265,1),
            si("Storm Shadow","Cruise",4_000,195,15,245,2),
            si("Harpoon AShM","Anti-Ship",3_000,175,10,248,2),
            si("Trident II D5","SLBM",18_000,295,10,315,4),
            si("SPEAR 3","Miniature Cruise",3_500,178,12,255,2),
            si("Sea Venom","Air-Launched Anti-Ship",2_500,165,10,252,2),
        ],
        "air_defense": [
            si("Starstreak HVM","SHORAD",1_000,58,195,112,1),
            si("Rapier FSC","Short SAM",2_000,60,215,130,1),
            si("Sky Sabre CAMM","Med SAM",5_000,55,255,155,2),
            si("Sea Ceptor CAMM-M","Naval SAM",4_500,58,248,150,2),
            si("Type 45 Aster 30","Naval SAM",7_000,65,245,165,3),
            si("TLVS UK","Future SAM",10_000,52,262,158,3),
            si("Jernas SHORAD","Mobile SAM",3_000,58,222,125,2),
            si("Sea Viper Aster 45","Advanced Naval",9_000,62,265,168,3),
        ],
    },
    "israel": {
        "air": [
            si("F-16C Barak","Multi-Role",2_500,155,138,205,1),
            si("F-15D Baz","Air Superiority",3_500,182,158,218,2),
            si("F-15I Ra'am","Strike",5_000,198,165,220,2),
            si("F-16I Sufa","Multi-Role",3_000,162,142,206,2),
            si("F-35I Adir","Stealth",9_000,210,178,220,3),
            si("Heron TP MALE","Armed UAV",2_000,95,45,165,2),
            si("Harop UCAV","Loitering",1_500,112,38,155,2),
            si("Kfir C10","Fighter",1_500,138,122,205,1),
        ],
        "tanks": [
            si("Merkava Mk1","MBT",1_800,142,175,58,1),
            si("Merkava Mk2","MBT",2_500,155,188,60,2),
            si("Merkava Mk3","MBT",3_500,165,200,62,2),
            si("Merkava Mk4M Windbreaker","MBT+APS",5_500,175,215,62,3),
            si("Namer IFV","Heavy IFV",3_000,120,150,58,2),
            si("Eitan 8x8","Wheeled IFV",2_500,115,138,72,2),
            si("Achzarit APC","Heavy APC",1_200,85,128,50,1),
            si("M48A5 Magach","MBT",700,105,122,55,1),
        ],
        "infantry": [
            si("Golani Brigade","Infantry",300,48,38,60,1),
            si("Paratroopers 35th","Airborne",1_000,80,68,88,1),
            si("Sayeret Matkal","Tier-1 SOF",3_000,138,110,125,2),
            si("Shayetet 13","Naval SOF",3_000,138,110,125,2),
            si("Shaldag Unit","Air Commando",2_800,132,105,122,2),
            si("Duvdevan Unit","Counter-Terror",2_500,128,100,118,2),
            si("Maglan Unit","Deep Recon",2_200,118,95,118,3),
            si("Unit 669","Combat SAR",1_800,105,88,108,2),
        ],
        "navy": [
            si("Super Dvora Mk3","Fast Patrol",500,90,80,115,1),
            si("Sa'ar 4.5 Missile","Missile Boat",1_800,138,138,92,1),
            si("Sa'ar 5 Corvette","Corvette",3_500,158,165,82,2),
            si("Sa'ar 6 Corvette","Air-Defense Corvette",5_000,170,178,82,2),
            si("Dolphin II Sub","Sub",8_000,215,170,45,2),
            si("Rahav Sub","Advanced Sub",9_500,225,178,48,3),
            si("Seagull MUSV","Unmanned Vessel",3_000,105,92,95,3),
            si("Saar 72 OPV","OPV",2_000,118,125,78,2),
        ],
        "missiles": [
            si("Spike ATGM","Anti-Tank",600,142,5,205,1),
            si("Python-5 AAM","Air-to-Air",1_500,158,8,295,2),
            si("Delilah","Loitering",3_000,175,10,255,2),
            si("Popeye Turbo","Stand-Off",4_000,185,10,245,2),
            si("Gabriel AShM","Anti-Ship",2_500,168,10,252,2),
            si("Jericho III","ICBM",16_000,275,10,295,4),
            si("LORA Ballistic","Ballistic",5_000,198,10,258,3),
            si("Rampage Missile","Ballistic Strike",5_500,205,10,262,3),
        ],
        "air_defense": [
            si("Iron Dome Battery","Rocket Intercept",4_000,30,275,185,1),
            si("Spyder SR SAM","Short SAM",3_000,60,228,135,2),
            si("David's Sling Battery","Med SAM",8_000,42,292,178,2),
            si("Patriot PAC-3 IDF","Long SAM",9_000,52,262,155,3),
            si("Arrow 2 Battery","BMD",10_000,38,295,198,3),
            si("Arrow 3 Battery","Exo-Atm",14_000,35,308,205,4),
            si("Iron Beam Laser","Laser Intercept",12_000,45,285,255,3),
            si("C-Dome Naval","Naval Iron Dome",7_000,32,278,188,3),
        ],
    },
    "north_korea": {
        "air": [
            si("MiG-21 Fishbed","Fighter",600,95,88,192,1),
            si("MiG-23 Flogger","Fighter",900,108,98,198,1),
            si("MiG-29 Fulcrum","Fighter",2_000,148,132,212,1),
            si("Su-25 Frogfoot","Ground Attack",1_200,122,112,180,1),
            si("Il-28 Beagle","Tactical Bomber",800,95,88,185,1),
            si("Paektusan-1","Domestic Fighter",2_500,132,115,200,2),
            si("Tactical UAS","Armed Drone",1_500,92,42,152,2),
            si("An-2 Colt modified","Infiltration",400,55,48,145,1),
        ],
        "tanks": [
            si("T-54/55","MBT",400,88,105,48,1),
            si("T-62","MBT",700,102,118,52,1),
            si("Chonma-ho","MBT",1_200,122,135,55,1),
            si("Pokpung-ho","MBT",2_500,145,155,55,2),
            si("M-2020 Songun","Next-Gen MBT",4_000,158,168,58,3),
            si("VTT-323 IFV","IFV",600,78,92,58,1),
            si("M-1992 APC","APC",500,68,85,60,1),
            si("M-1981 SPG","SPG",800,135,48,28,1),
        ],
        "infantry": [
            si("KPA Infantry","Regular",200,38,28,52,1),
            si("Storm Corps","Shock Troops",900,72,60,80,1),
            si("Sniper Brigade","Elite",1_200,88,70,85,2),
            si("Reconnaissance Bureau","SOF",2_000,108,85,108,2),
            si("Special Operation Force","Spec-Ops",1_800,105,82,108,2),
            si("Light Infantry Division","LID",600,55,48,75,1),
            si("Parachute Corps","Airborne",1_000,78,65,88,1),
            si("Asymm Warfare Group","Guerrilla",1_500,92,72,90,2),
        ],
        "navy": [
            si("Chaho Patrol","Patrol Boat",300,68,65,95,1),
            si("Osa Missile Boat","Missile Boat",700,102,88,112,1),
            si("Najin Frigate","Frigate",1_500,132,142,55,1),
            si("Romeo-class Sub","Diesel Sub",2_000,152,132,30,1),
            si("Sang-O Sub","Midget Sub",1_200,138,118,32,1),
            si("Sinpo SSBA","Ballistic Sub",4_500,185,148,35,2),
            si("Gorae SSBN","Nuclear Sub",8_000,215,162,38,3),
            si("Yugo-class Sub","Midget Sub",800,115,102,28,1),
        ],
        "missiles": [
            si("AT-3 Sagger ATGM","Anti-Tank",300,112,5,188,1),
            si("Hwasong-5 SRBM","SRBM",2_000,168,10,245,1),
            si("KN-23 SRBM","Quasi-Ballistic",3_500,200,10,275,2),
            si("Hwasong-12 IRBM","IRBM",6_000,218,10,258,2),
            si("Pukkuksong-2 MRBM","MRBM",5_000,230,10,265,2),
            si("Hwasong-15 ICBM","ICBM",10_000,272,10,295,3),
            si("Hwasong-17 ICBM","Heavy ICBM",14_000,295,10,305,4),
            si("Hwasal-2 CM","Cruise",4_000,188,10,248,2),
        ],
        "air_defense": [
            si("ZSU-57-2","SPAAG",600,55,158,80,1),
            si("KN-06 SAM","Long SAM",3_000,50,242,135,2),
            si("S-200 Volga","Long SAM",4_500,48,215,122,2),
            si("Strela-10M","Short SAM",1_500,55,188,105,1),
            si("Buk-M1 Acquired","Med SAM",3_500,62,235,132,2),
            si("Pyongae-5","Domestic SAM",5_000,52,248,138,3),
            si("Pongae-5 VSHORAD","Short SAM",2_000,58,208,115,2),
            si("ZPU-4 AA Gun","AA Gun",300,48,145,88,1),
        ],
    },
    "germany": {
        "air": [
            si("Tornado IDS","Strike",2_000,150,130,196,1),
            si("Tornado ECR","SEAD",2_500,142,122,192,2),
            si("Typhoon Tranche 1","Multi-Role",3_000,175,155,220,1),
            si("Typhoon Tranche 3","Multi-Role",5_000,195,165,225,2),
            si("F-35A Ordered","Stealth",8_000,200,170,220,3),
            si("Heron MALE UAV","Armed UAV",2_000,78,38,162,2),
            si("EURODRONE Future","Stealth MALE",5_000,92,48,175,3),
            si("Alpha Jet A","Light Attack",900,95,88,192,1),
        ],
        "tanks": [
            si("Leopard 1A5","MBT",1_200,118,142,60,1),
            si("Leopard 2A4","MBT",2_500,152,178,65,2),
            si("Leopard 2A5","MBT",3_500,162,190,66,2),
            si("Leopard 2A6","MBT",4_500,168,198,68,2),
            si("Leopard 2A7+","MBT",6_500,178,208,68,3),
            si("Lynx KF41 IFV","IFV",3_000,128,142,70,2),
            si("Puma IFV","IFV",4_000,130,145,70,2),
            si("PzH 2000 SPH","SPG",3_000,168,78,55,2),
        ],
        "infantry": [
            si("Heer Infantry","Infantry",200,40,32,58,1),
            si("Fallschirmjäger","Airborne",1_000,80,68,88,1),
            si("KSK Commando","Tier-1 SOF",3_000,135,108,120,2),
            si("KSM Maritime","Maritime SOF",2_800,130,105,118,2),
            si("EGB Cyber Space","Cyber Unit",2_500,88,95,100,2),
            si("Panzergrenadier","Armored Infantry",800,68,62,65,1),
            si("Gebirgsjäger","Mountain Troops",900,75,68,72,1),
            si("Special Recon Co.","LRRP",2_000,112,88,115,2),
        ],
        "navy": [
            si("K130 Braunschweig","Corvette",2_500,142,148,85,1),
            si("F125 Frigate","Frigate",5_000,175,188,80,2),
            si("F124 Frigate","AAW Frigate",6_000,182,195,82,2),
            si("Type 212A Sub","AIP Sub",8_000,212,172,45,2),
            si("Type 212CD Sub","Collab Sub",10_000,225,182,48,3),
            si("Future F126 Frigate","Advanced Frigate",9_000,195,208,85,3),
            si("F127 AAW Future","Air Defense Frigate",12_000,188,225,85,4),
            si("EGV Supply Ship","Logistics",1_500,35,55,40,1),
        ],
        "missiles": [
            si("MELLS ATGM","Anti-Tank",600,138,5,198,1),
            si("IRIS-T SL AAM","Air-to-Air",1_200,142,8,252,1),
            si("Meteor AAM","BVR AAM",2_500,168,8,295,2),
            si("Taurus KEPD 350","Cruise",5_000,202,15,238,2),
            si("RBS-15 AShM","Anti-Ship",3_500,178,10,252,2),
            si("Panzerfaust 3-T","Anti-Tank Rocket",300,125,5,202,1),
            si("Milan 3 ATGM","Anti-Tank",500,132,5,198,1),
            si("FC/ASW Future","Hypersonic",15_000,248,10,350,4),
        ],
        "air_defense": [
            si("Gepard SPAAG","SPAAG",1_200,65,168,85,1),
            si("LeFlaSys Ozelot","SHORAD",2_000,68,202,118,1),
            si("IRIS-T SLS","Short SAM",3_000,58,225,135,2),
            si("IRIS-T SLM","Med SAM",5_500,55,258,152,2),
            si("IRIS-T SLX","Long SAM",9_000,52,272,160,3),
            si("Patriot PAC-2","SAM",7_000,55,248,150,2),
            si("Patriot PAC-3 MSE","SAM",11_000,52,262,158,3),
            si("TLVS Next-Gen","Next-Gen",15_000,50,278,165,4),
        ],
    },
    "turkey": {
        "air": [
            si("F-16C Block 30","Fighter",2_000,155,138,205,1),
            si("F-16C Block 70","Fighter",3_500,168,148,212,2),
            si("Bayraktar TB2","UCAV",2_000,122,62,152,1),
            si("Akinci UCAV","Heavy UCAV",5_000,135,65,165,2),
            si("KAAN TAI TF-X","Domestic Stealth",12_000,188,155,218,3),
            si("Bayraktar TB3","Naval UCAV",3_500,128,58,158,2),
            si("Hürkuş-C","Light Attack",1_000,88,80,185,1),
            si("F-5 Freedom Fighter","Fighter",600,92,85,190,1),
        ],
        "tanks": [
            si("M60T Sabra","Upgraded MBT",1_500,118,138,58,1),
            si("Leopard 2A4","MBT",2_500,152,178,65,2),
            si("Altay MBT","Domestic MBT",5_500,168,188,65,3),
            si("KAPLAN MT","Medium Tank",2_000,138,148,70,2),
            si("ACV-15 IFV","IFV",1_200,108,122,65,1),
            si("PARS 6x6 IFV","Wheeled IFV",1_800,112,128,72,2),
            si("T-155 Firtina","SPG",2_500,162,72,50,2),
            si("M60A1 Sabra","Upgraded MBT",800,105,122,55,1),
        ],
        "infantry": [
            si("TSK Infantry","Infantry",200,40,32,58,1),
            si("Özel Kuvvetler","Spec-Ops",2_000,110,88,110,2),
            si("Bordo Bereliler","SOF",2_500,125,98,115,2),
            si("JÖH Unit","Gendarmerie SOF",2_000,112,88,108,2),
            si("Komando Tugayı","Commando",1_200,88,72,85,1),
            si("Dağ Komando","Mountain",1_000,80,70,78,1),
            si("Deniz Piyade","Marines",900,72,65,80,1),
            si("SAT/SAS SEAL","Naval SOF",2_800,128,100,118,2),
        ],
        "navy": [
            si("Milgem Corvette","Corvette",3_000,148,158,82,1),
            si("Barbaros Frigate","Frigate",3_500,162,168,75,2),
            si("TF-100 Frigate","Advanced Frigate",6_000,175,182,80,2),
            si("Type 209 Sub","Diesel Sub",4_000,185,155,42,2),
            si("Type 214 Sub","AIP Sub",7_000,208,168,45,2),
            si("TCG Anadolu LHD","LHD",10_000,182,192,40,3),
            si("MILGEM Block II","Extended Corvette",4_500,155,165,82,2),
            si("MRTP Patrol","Patrol Boat",400,72,68,115,1),
        ],
        "missiles": [
            si("OMTAS ATGM","Anti-Tank",500,132,5,200,1),
            si("Sungur MANPAD","Anti-Air",400,108,5,248,1),
            si("Roketsan SOM-J","Cruise",3_500,188,15,242,2),
            si("BORA Ballistic","SRBM",4_000,198,10,252,2),
            si("Atmaca AShM","Anti-Ship",3_500,178,10,252,2),
            si("Gezgin CM","Long-Range Cruise",6_000,202,12,248,3),
            si("L-UMTAS ATGM","Laser ATGM",1_000,142,5,205,1),
            si("HISAR Missile","SAM Missile",2_000,55,245,142,2),
        ],
        "air_defense": [
            si("Atilgan SHORAD","SHORAD",1_200,58,195,110,1),
            si("HISAR-A","Short SAM",2_500,55,228,132,2),
            si("HISAR-O+","Extended SAM",5_500,55,248,142,2),
            si("S-400 Triumf","Long SAM",11_000,62,272,158,3),
            si("Hawk PIP III","Med SAM",3_000,52,218,122,2),
            si("SİPER Future","Next-Gen SAM",13_000,52,278,162,4),
            si("Korkut SPAAG","SPAAG",1_800,68,205,108,1),
            si("ZOKA AA","AA Gun",500,52,152,88,1),
        ],
    },
    "france": {
        "air": [
            si("Mirage 2000C","Fighter",2_500,162,140,208,1),
            si("Mirage 2000-5","Multi-Role",3_500,172,148,210,2),
            si("Mirage 2000D","Strike",3_000,155,135,198,2),
            si("Rafale B","Multi-Role",5_500,192,165,220,2),
            si("Rafale F4","Advanced",7_000,198,168,222,3),
            si("Reaper MQ-9 France","Armed UAV",2_500,90,42,180,2),
            si("Neuron UCAV","Stealth UCAV",9_000,185,145,215,3),
            si("Alpha Jet E","Light Attack",900,92,85,190,1),
        ],
        "tanks": [
            si("AMX-10RC","Wheeled Tank",1_200,118,128,72,1),
            si("Leclerc","MBT",4_000,172,198,68,2),
            si("Leclerc XLR","Upgraded MBT",6_000,178,205,68,3),
            si("VBCI IFV","IFV",2_500,118,128,68,2),
            si("AMX-10P IFV","IFV",1_000,92,108,62,1),
            si("VAB APC","APC",800,72,98,82,1),
            si("Caesar SPH","Wheeled SPG",2_500,162,72,75,2),
            si("VBMR Griffon","Protected Vehicle",1_800,105,125,78,2),
        ],
        "infantry": [
            si("Légion Étrangère","Foreign Legion",900,78,65,80,1),
            si("Chasseurs Alpins","Mountain",800,72,68,75,1),
            si("Troupes de Marine","Marines",900,75,65,80,1),
            si("1er RPIMa","SOF",2_500,125,98,115,2),
            si("CPA 10","Air Force Commando",2_500,125,98,115,2),
            si("GIGN","Counter-Terror",2_000,115,92,112,2),
            si("Commandos Marine","Naval SOF",2_800,128,102,118,2),
            si("Regular Infantry","Infantry",200,40,32,58,1),
        ],
        "navy": [
            si("La Fayette Frigate","Stealth Frigate",4_000,162,172,80,2),
            si("FREMM Frigate","Multi-Mission",7_000,188,198,82,2),
            si("Rubis SSN","Attack Sub",7_000,228,165,52,2),
            si("Barracuda SSN","Advanced Sub",12_000,242,178,55,3),
            si("Le Triomphant SSBN","Nuclear Sub",16_000,275,198,48,3),
            si("Charles de Gaulle","Carrier",20_000,262,312,47,4),
            si("Mistral LHD","LHD",8_000,172,185,40,2),
            si("Floréal Frigate","Light Frigate",2_500,142,148,78,1),
        ],
        "missiles": [
            si("Milan 3 ATGM","Anti-Tank",500,132,5,195,1),
            si("Mistral MANPAD","Anti-Air",500,112,5,248,1),
            si("Exocet AM39","Anti-Ship",3_000,170,10,250,2),
            si("Scalp EG","Cruise",4_500,192,15,240,2),
            si("ASMP-A","Nuclear Cruise",10_000,235,10,295,3),
            si("MdCN Naval Cruise","Naval Cruise",5_000,195,15,245,2),
            si("Hammer AASM","Powered Bomb",2_500,178,10,252,2),
            si("MICA EM AAM","BVR AAM",2_000,162,8,292,2),
        ],
        "air_defense": [
            si("Crotale NG","Short SAM",3_000,60,218,128,2),
            si("VL Mica SAM","Short SAM",3_500,62,228,135,2),
            si("Mistral SHORAD","SHORAD",1_200,58,198,112,1),
            si("Aster 15 SAAM","Naval SAM",5_000,60,248,152,2),
            si("Aster 30 SAMP/T","Long SAM",9_000,55,262,158,3),
            si("SAMP/T NG Mamba","Next-Gen SAM",13_000,52,278,165,4),
            si("Rapid Fire CIWS","Naval CIWS",2_500,78,215,112,2),
            si("Roland SAM","Short SAM",1_500,58,208,118,1),
        ],
    },
    "japan": {
        "air": [
            si("F-15J Eagle","Air Superiority",3_000,188,162,220,1),
            si("F-2A Viper Zero","Fighter",2_500,155,138,205,2),
            si("F-35A Lightning II","Stealth",7_000,200,170,220,2),
            si("F-35B STOVL","Carrier Stealth",7_500,198,168,215,3),
            si("F-15JSI Upgraded","Advanced",5_000,195,168,222,2),
            si("RQ-4 Global Hawk","ISR Drone",3_000,62,42,188,2),
            si("P-1 Maritime Patrol","Patrol",2_500,72,48,188,2),
            si("T-4 Blue Impulse","Trainer",500,55,48,188,1),
        ],
        "tanks": [
            si("Type 74","MBT",1_000,112,135,55,1),
            si("Type 90","MBT",2_500,158,185,65,2),
            si("Type 10","MBT",5_000,172,202,70,2),
            si("Type 16 Maneuver","Wheeled Tank",3_000,148,162,82,2),
            si("Type 89 IFV","IFV",2_000,118,132,68,2),
            si("Type 96 APC","APC",800,72,98,68,1),
            si("Type 99 SPH","SPG",3_000,165,78,58,2),
            si("Type 87 Recon","Scout",1_200,105,118,72,1),
        ],
        "infantry": [
            si("JGSDF Infantry","Regular",200,40,32,58,1),
            si("1st Airborne Brigade","Airborne",1_000,80,68,88,1),
            si("Special Forces Group","SOF",2_500,125,98,115,2),
            si("Counter-Terror Unit","Tier-2",2_000,115,90,110,2),
            si("JMSDF Special Boarding","Naval SOF",2_800,128,102,118,2),
            si("Ranger Unit","Ranger",1_500,100,82,100,2),
            si("NBC Defense Unit","CBRN",1_200,68,88,72,2),
            si("DIH Cyber","Cyber Defense",2_500,80,90,95,2),
        ],
        "navy": [
            si("Mogami FFM","Multi-Mission",5_000,168,178,82,2),
            si("Atago DDG","Aegis Destroyer",8_000,192,208,88,2),
            si("Maya DDG","Advanced Aegis",10_000,198,215,88,3),
            si("Oyashio SSK","AIP Sub",5_000,205,168,48,2),
            si("Soryu SSK","AIP Sub",7_000,218,172,48,2),
            si("Taigei SSK","Advanced AIP",9_000,228,178,50,3),
            si("Izumo DDH","Carrier-Capable",12_000,252,295,48,3),
            si("Hayabusa Fast Attack","Fast Attack",1_000,102,95,118,1),
        ],
        "missiles": [
            si("Type 01 LMAT","Anti-Tank",500,130,5,198,1),
            si("91 Kai MANPAD","Anti-Air",500,108,5,248,1),
            si("Type 12 SSM","Anti-Ship",3_000,175,10,260,2),
            si("Type 12 Extended","Long-Range Anti-Ship",5_500,188,10,268,2),
            si("ASM-3 Supersonic","Supersonic Anti-Ship",5_000,198,10,290,2),
            si("Island Defense Missile","Stand-Off",7_000,215,10,275,3),
            si("Tomahawk Acquired","Cruise",4_000,210,20,250,3),
            si("HyperVelocity Missile","Hypersonic",12_000,242,10,348,4),
        ],
        "air_defense": [
            si("Type 87 SPAAG","SPAAG",1_200,62,165,85,1),
            si("Type 93 SHORAD","Short SAM",1_800,58,205,115,1),
            si("Type 03 SAM","Med SAM",5_000,55,248,145,2),
            si("PAC-3 Patriot","SAM",9_000,52,260,155,2),
            si("PAC-3 MSE","Advanced SAM",12_000,52,272,158,3),
            si("SM-3 Block IIA","BMD",15_000,38,295,205,3),
            si("SM-6 Aegis","Naval ABM",14_000,42,285,200,3),
            si("JNAAM Future","Meteor-Based",8_000,60,265,172,3),
        ],
    },
    "india": {
        "air": [
            si("MiG-29UPG","Air Superiority",2_500,162,142,218,1),
            si("Mirage 2000H","Multi-Role",3_000,168,145,208,2),
            si("Su-30MKI","Air Superiority",5_000,188,160,222,2),
            si("Rafale","Multi-Role",7_000,192,165,220,2),
            si("Tejas Mk1A","Light Fighter",3_000,152,132,200,2),
            si("Tejas Mk2","Med Fighter",6_000,172,148,208,3),
            si("AMCA Future","Stealth",15_000,208,172,228,4),
            si("Jaguar IS DARIN","Strike",1_200,122,108,188,1),
        ],
        "tanks": [
            si("T-72M1 Ajeya","MBT",1_200,130,148,62,1),
            si("T-90S Bhishma","MBT",3_000,158,180,65,2),
            si("T-90MS Bhishma 2","MBT",4_000,162,185,66,2),
            si("Arjun Mk1","MBT",3_500,155,178,56,2),
            si("Arjun Mk2","MBT",5_500,168,192,58,3),
            si("BMP-2 Sarath","IFV",1_000,112,122,62,1),
            si("K9 Vajra SPH","SPG",3_500,162,72,55,2),
            si("T-55","MBT",400,88,105,48,1),
        ],
        "infantry": [
            si("Regular Infantry","Infantry",200,40,32,58,1),
            si("Parachute Regiment","Airborne",1_000,80,68,88,1),
            si("NSG Black Cat","Counter-Terror",2_500,128,100,118,2),
            si("Para SF","Special Forces",2_500,128,100,118,2),
            si("MARCOS","Naval SOF",2_800,132,105,120,2),
            si("Rashtriya Rifles","Counter-Insurgency",800,68,60,75,1),
            si("Sikh Regiment","Elite Infantry",500,55,45,60,1),
            si("SFQR Future","Advanced SOF",4_000,148,115,122,3),
        ],
        "navy": [
            si("Kamorta ASW","Corvette",2_500,140,148,78,1),
            si("Shivalik Frigate","Stealth Frigate",4_500,162,172,80,2),
            si("Kolkata DDG","Destroyer",7_500,188,205,85,2),
            si("Visakhapatnam DDG","Advanced Destroyer",9_000,195,212,85,3),
            si("Kalvari SSK","Scorpene-based",6_000,212,168,48,2),
            si("Arihant SSBN","Nuclear Sub",14_000,268,195,50,3),
            si("INS Vikrant","Carrier",18_000,268,318,48,4),
            si("INS Vikramaditya","Carrier",16_000,258,308,48,3),
        ],
        "missiles": [
            si("Milan ATGM","Anti-Tank",500,130,5,195,1),
            si("Igla-S MANPAD","Anti-Air",500,108,5,245,1),
            si("BrahMos Block I","Supersonic Cruise",6_000,215,10,290,2),
            si("BrahMos-ER","Extended Cruise",8_000,222,10,295,3),
            si("BrahMos-II Hypersonic","Hypersonic",14_000,248,10,350,4),
            si("Agni-IV IRBM","IRBM",9_000,262,10,285,3),
            si("Agni-V ICBM","ICBM",14_000,278,10,300,4),
            si("Nirbhay Cruise","Sub-Sonic Cruise",4_500,192,12,242,2),
        ],
        "air_defense": [
            si("ZSU-23-4 Shilka","SPAAG",800,58,155,78,1),
            si("Akash Mk1","Med SAM",4_000,55,238,138,2),
            si("Akash NG","Advanced Med SAM",7_000,55,252,145,2),
            si("Barak-8 LRSAM","Long SAM",8_500,52,242,142,2),
            si("S-400 Triumf","Long SAM",12_000,60,278,158,3),
            si("AAD Endo BMD","BMD",10_000,42,282,188,3),
            si("PDV Exo BMD","Exo-Atm BMD",14_000,38,295,200,4),
            si("QRSAM Future","Quick SAM",5_500,58,245,142,3),
        ],
    },
    "pakistan": {
        "air": [
            si("JF-17 Thunder I","Fighter",2_000,145,128,205,1),
            si("JF-17 Block II","Fighter",2_800,152,132,206,2),
            si("JF-17 Block III","Advanced",3_500,158,138,208,2),
            si("F-16A/B MLU","Multi-Role",2_500,150,135,205,1),
            si("F-16C/D Block 52","Multi-Role",4_000,162,142,208,2),
            si("Mirage III ROSE","Fighter",1_000,115,102,192,1),
            si("Mirage V ROSE 3","Strike",1_200,125,112,195,1),
            si("F-7P Skybolt","Fighter",600,95,88,192,1),
        ],
        "tanks": [
            si("T-80UD","MBT",2_500,148,168,65,2),
            si("Al-Zarrar","Upgraded MBT",2_000,140,158,62,1),
            si("Al-Khalid MBT-2000","MBT",3_500,162,175,65,2),
            si("Al-Khalid II","Improved",5_000,168,182,66,3),
            si("VT-4 Acquired","MBT",4_000,165,185,68,2),
            si("APC Talha","Domestic APC",700,72,98,68,1),
            si("T-59 Type 59","MBT",400,90,108,50,1),
            si("APC M113","APC",400,62,85,62,1),
        ],
        "infantry": [
            si("PA Infantry","Regular",200,40,32,58,1),
            si("Special Services Group","Tier-1 SOF",2_500,128,100,118,2),
            si("Zarrar Company","Counter-Terror",2_000,115,90,110,2),
            si("Special Mission Unit","SMU",3_000,135,108,120,2),
            si("Frontier Corps","Paramilitary",500,48,40,62,1),
            si("Baluch Regiment","Elite Infantry",600,58,48,62,1),
            si("9 Commando Battalion","Airborne Ranger",1_500,98,80,100,2),
            si("Mehran Force","Naval SF",2_000,112,88,110,2),
        ],
        "navy": [
            si("Azmat Fast Attack","Fast Attack Missile",900,110,95,118,1),
            si("PNS Tariq Frigate","Frigate",2_500,148,155,72,1),
            si("PNS Alamgir Frigate","Frigate",3_000,152,158,72,2),
            si("PNS Zulfiquar","Type 054 Frigate",4_500,162,172,78,2),
            si("PNS Tughril","Type 054AP",5_500,172,182,80,2),
            si("Agosta 90B Sub","AIP Sub",5_000,198,162,42,2),
            si("Hangor II SSK","Future Sub",8_000,215,172,45,3),
            si("Agosta 70 Sub","Diesel Sub",2_500,175,148,38,1),
        ],
        "missiles": [
            si("Baktar-Shikan ATGM","Anti-Tank",400,128,5,195,1),
            si("Anza Mk3 MANPAD","Anti-Air",350,105,5,245,1),
            si("Babur-1B Cruise","Ground Cruise",4_000,188,10,245,2),
            si("Nasr Battlefield","SRBM",2_500,185,10,258,2),
            si("Abdali SRBM","SRBM",3_000,188,10,250,2),
            si("Ghaznavi SRBM","SRBM",4_000,198,10,255,2),
            si("Shaheen-III MRBM","MRBM",7_000,228,10,262,3),
            si("Ra'ad ALCM","Air-Launched Cruise",3_500,185,10,245,2),
        ],
        "air_defense": [
            si("ZSU-23-4 Shilka","SPAAG",800,58,155,78,1),
            si("Anza SHORAD","SHORAD",700,52,185,108,1),
            si("LY-60 SAM","Short SAM",2_000,55,215,118,1),
            si("HQ-9/P","Long SAM",7_000,55,258,148,2),
            si("FM-90 SAM","Short SAM",2_500,58,212,118,2),
            si("LY-80 HQ-16","Med SAM",4_500,55,248,138,2),
            si("HQ-9B Upgraded","Long SAM",9_000,55,265,155,3),
            si("Sky Dragon 50","Med SAM",5_500,55,255,145,2),
        ],
    },
    "south_korea": {
        "air": [
            si("FA-50 Fighting Eagle","Light Fighter",2_000,138,122,200,1),
            si("F-16C Block 52+","Fighter",3_000,158,142,208,2),
            si("F-15K Slam Eagle","Strike",5_500,192,162,218,2),
            si("F-35A Lightning II","Stealth",8_000,200,170,220,2),
            si("KF-21 Boramae Blk 1","Stealth Fighter",10_000,198,168,225,3),
            si("KF-21 Boramae Blk 2","Full Stealth",14_000,208,175,228,4),
            si("Global Hawk RQ-4","ISR Drone",3_000,62,42,188,2),
            si("T-50 Golden Eagle","Light Attack",1_200,102,95,195,1),
        ],
        "tanks": [
            si("M48A5K Patton","MBT",700,102,118,52,1),
            si("K1 Type 88","MBT",2_000,148,172,65,2),
            si("K1A2","MBT",3_000,158,182,66,2),
            si("K2 Black Panther","MBT",7_000,178,210,70,3),
            si("K21 IFV","IFV",3_500,125,140,68,2),
            si("K200A1 IFV","IFV",1_200,95,112,65,1),
            si("K9 Thunder SPH","SPG",3_500,168,80,60,2),
            si("K30 Biho Missile","SHORAD",2_500,62,215,88,2),
        ],
        "infantry": [
            si("ROKA Infantry","Regular",200,40,32,58,1),
            si("UDT/SEAL","Naval SOF",2_800,128,102,118,2),
            si("707th SMB","Counter-Terror",3_000,135,108,120,2),
            si("ROK Special Forces","SOF",2_500,125,98,115,2),
            si("1st Airborne","Airborne",1_000,80,68,88,1),
            si("Marine Force Recon","Marine SOF",2_200,118,92,112,2),
            si("Cyber Command Unit","Cyber Ops",2_500,80,90,95,2),
            si("819th Special Ops","Deep Penetration",3_500,140,110,120,3),
        ],
        "navy": [
            si("Incheon FFX-I","Frigate",4_000,155,165,80,2),
            si("Daegu FFX-II","Frigate",5_500,165,175,82,2),
            si("KDX-II Destroyer","Destroyer",6_500,178,188,86,2),
            si("Sejong the Great DDG","Aegis Destroyer",10_000,198,215,88,3),
            si("KSS-II SSK","AIP Sub",6_000,205,168,48,2),
            si("KSS-III SSBN","Nuclear-capable Sub",13_000,272,200,52,3),
            si("ROKS Marado LHD","Carrier-Capable LHD",10_000,178,192,42,3),
            si("PKX-B Fast Attack","Missile Patrol",1_000,108,98,118,1),
        ],
        "missiles": [
            si("Spike ATGM ROK","Anti-Tank",500,135,5,200,1),
            si("Cheongung MANPAD","Anti-Air",600,112,5,248,1),
            si("Hyunmoo-2 SRBM","SRBM",4_000,198,10,255,2),
            si("Hyunmoo-3 Cruise","Cruise",4_500,205,10,248,2),
            si("Hyunmoo-4 Ballistic","Heavy BM",6_000,238,10,268,2),
            si("Taurus KEPD 350","Cruise",5_500,202,15,238,2),
            si("Spike NLOS","Long-Range AT",2_000,155,10,250,2),
            si("Hyunmoo-5 Future","Massive BM",12_000,265,10,275,4),
        ],
        "air_defense": [
            si("Biho SPAAG","SPAAG",2_000,68,195,85,1),
            si("Cheongung KM-SAM","Med SAM",5_000,60,252,148,2),
            si("Cheongung-II","Advanced Med SAM",7_000,62,258,150,2),
            si("Patriot PAC-2","SAM",7_000,55,248,150,2),
            si("Patriot PAC-3","SAM",10_000,52,262,155,3),
            si("L-SAM","BMD",14_000,42,288,175,3),
            si("SM-3 Aegis ROK","BMD",15_000,38,295,205,3),
            si("Hawk PIP III","Med SAM",3_000,52,218,122,1),
        ],
    },
}

# ══════════════════════════════════════════════════════════════════════════════
# IN-MEMORY STORAGE
# ══════════════════════════════════════════════════════════════════════════════

# ── Session-only state (not persisted) ───────────────────────────────────────
pending_lang  = {}   # uid -> "en"/"fa"  (before player created)
waiting_input = {}   # uid -> {"type": str, ...}

# ── Admin config ──────────────────────────────────────────────────────────────
ADMIN_ID = 6698535917

# ══════════════════════════════════════════════════════════════════════════════
# SQLITE DATABASE LAYER
# ══════════════════════════════════════════════════════════════════════════════

DB_PATH = "game.db"

def get_db():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn

def init_db():
    with get_db() as conn:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            user_id       INTEGER PRIMARY KEY,
            username      TEXT    NOT NULL DEFAULT '',
            country       TEXT,
            money         INTEGER NOT NULL DEFAULT 10000,
            banks         INTEGER NOT NULL DEFAULT 0,
            factories     INTEGER NOT NULL DEFAULT 0,
            industry      INTEGER NOT NULL DEFAULT 1,
            language      TEXT    NOT NULL DEFAULT 'en',
            wins          INTEGER NOT NULL DEFAULT 0,
            losses        INTEGER NOT NULL DEFAULT 0,
            last_income_time REAL NOT NULL DEFAULT 0,
            alliance_name TEXT
        );

        CREATE TABLE IF NOT EXISTS military (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id   INTEGER NOT NULL,
            branch    TEXT    NOT NULL,
            unit_name TEXT    NOT NULL,
            unit_type TEXT    NOT NULL DEFAULT '',
            attack    INTEGER NOT NULL DEFAULT 0,
            defense   INTEGER NOT NULL DEFAULT 0,
            speed     INTEGER NOT NULL DEFAULT 0,
            quantity  INTEGER NOT NULL DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS alliances (
            name      TEXT PRIMARY KEY,
            leader_id INTEGER NOT NULL
        );

        CREATE TABLE IF NOT EXISTS alliance_members (
            alliance_name TEXT NOT NULL,
            user_id       INTEGER NOT NULL,
            PRIMARY KEY (alliance_name, user_id)
        );

        CREATE TABLE IF NOT EXISTS bans (
            user_id   INTEGER PRIMARY KEY,
            reason    TEXT NOT NULL DEFAULT '',
            timestamp REAL NOT NULL
        );

        CREATE TABLE IF NOT EXISTS suspensions (
            user_id    INTEGER PRIMARY KEY,
            reason     TEXT NOT NULL DEFAULT '',
            expires_at REAL
        );

        CREATE TABLE IF NOT EXISTS admin_log_entries (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp REAL    NOT NULL,
            action    TEXT    NOT NULL,
            admin_id  INTEGER NOT NULL,
            target_id INTEGER,
            detail    TEXT    NOT NULL DEFAULT ''
        );

        CREATE TABLE IF NOT EXISTS attack_cooldowns (
            att_id    INTEGER NOT NULL,
            def_id    INTEGER NOT NULL,
            timestamp REAL    NOT NULL,
            PRIMARY KEY (att_id, def_id)
        );
        """)
    print("[DB] SQLite database initialised →", DB_PATH)

# ── Player DB helpers ─────────────────────────────────────────────────────────

def _row_to_player(row, mil_rows):
    p = dict(row)
    p["lang"]     = p.pop("language")
    p["alliance"] = p.pop("alliance_name", None)
    p["military"] = {b: [] for b in BRANCHES}
    for m in mil_rows:
        if m["quantity"] > 0:
            p["military"][m["branch"]].append({
                "name":    m["unit_name"],
                "type":    m["unit_type"],
                "attack":  m["attack"],
                "defense": m["defense"],
                "speed":   m["speed"],
                "count":   m["quantity"],
            })
    return p

def get_player(uid):
    with get_db() as conn:
        row = conn.execute("SELECT * FROM users WHERE user_id=?", (uid,)).fetchone()
        if not row:
            return None
        mil = conn.execute("SELECT * FROM military WHERE user_id=?", (uid,)).fetchall()
        return _row_to_player(row, mil)

def get_all_players():
    """Return dict uid→player for all registered players (military loaded)."""
    with get_db() as conn:
        rows = conn.execute("SELECT * FROM users").fetchall()
        if not rows:
            return {}
        uids = [r["user_id"] for r in rows]
        mil_all = conn.execute(
            f"SELECT * FROM military WHERE user_id IN ({','.join('?'*len(uids))})",
            uids
        ).fetchall()
    mil_map = {}
    for m in mil_all:
        mil_map.setdefault(m["user_id"], []).append(m)
    result = {}
    for row in rows:
        uid = row["user_id"]
        result[uid] = _row_to_player(row, mil_map.get(uid, []))
    return result

def save_player(p):
    uid = p["user_id"]
    with get_db() as conn:
        conn.execute("""
            INSERT INTO users
              (user_id, username, country, money, banks, factories, industry,
               language, wins, losses, last_income_time, alliance_name)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
            ON CONFLICT(user_id) DO UPDATE SET
              username=excluded.username,         country=excluded.country,
              money=excluded.money,               banks=excluded.banks,
              factories=excluded.factories,       industry=excluded.industry,
              language=excluded.language,         wins=excluded.wins,
              losses=excluded.losses,             last_income_time=excluded.last_income_time,
              alliance_name=excluded.alliance_name
        """, (uid, p.get("username",""), p.get("country"),
              p.get("money", STARTING_MONEY), p.get("banks",0),
              p.get("factories",0), p.get("industry",1),
              p.get("lang","en"), p.get("wins",0), p.get("losses",0),
              p.get("last_income_time", time.time()), p.get("alliance")))
        # Rebuild military rows
        conn.execute("DELETE FROM military WHERE user_id=?", (uid,))
        for branch, units in p.get("military",{}).items():
            for u in units:
                if u.get("count",0) > 0:
                    conn.execute("""
                        INSERT INTO military
                          (user_id, branch, unit_name, unit_type, attack, defense, speed, quantity)
                        VALUES (?,?,?,?,?,?,?,?)
                    """, (uid, branch, u["name"], u.get("type",""),
                          u.get("attack",0), u.get("defense",0),
                          u.get("speed",0), u["count"]))

def create_player(uid, username, country_key, lang="en"):
    p = {
        "user_id":         uid,
        "username":        username or f"Player{uid}",
        "country":         country_key,
        "lang":            lang,
        "money":           STARTING_MONEY,
        "banks":           0,
        "factories":       0,
        "industry":        1,
        "last_income_time": time.time(),
        "military":        copy.deepcopy(COUNTRY_MILITARY_TEMPLATES[country_key]),
        "alliance":        None,
        "wins":            0,
        "losses":          0,
    }
    save_player(p)
    return p

# ── Alliance DB helpers ───────────────────────────────────────────────────────

def get_alliance(name):
    with get_db() as conn:
        al = conn.execute("SELECT * FROM alliances WHERE name=?", (name,)).fetchone()
        if not al:
            return None
        members = [r["user_id"] for r in
                   conn.execute("SELECT user_id FROM alliance_members WHERE alliance_name=?", (name,)).fetchall()]
        return {"name": name, "leader": al["leader_id"], "members": members}

def get_all_alliances():
    with get_db() as conn:
        als = conn.execute("SELECT * FROM alliances").fetchall()
        result = {}
        for al in als:
            members = [r["user_id"] for r in
                       conn.execute("SELECT user_id FROM alliance_members WHERE alliance_name=?",
                                    (al["name"],)).fetchall()]
            result[al["name"]] = {"name": al["name"], "leader": al["leader_id"], "members": members}
        return result

def save_alliance(name, al):
    with get_db() as conn:
        conn.execute("INSERT OR REPLACE INTO alliances (name, leader_id) VALUES (?,?)",
                     (name, al["leader"]))
        conn.execute("DELETE FROM alliance_members WHERE alliance_name=?", (name,))
        for uid in al["members"]:
            conn.execute("INSERT OR IGNORE INTO alliance_members (alliance_name, user_id) VALUES (?,?)",
                         (name, uid))

def delete_alliance(name):
    with get_db() as conn:
        members = [r["user_id"] for r in
                   conn.execute("SELECT user_id FROM alliance_members WHERE alliance_name=?", (name,)).fetchall()]
        conn.execute("DELETE FROM alliances WHERE name=?", (name,))
        conn.execute("DELETE FROM alliance_members WHERE alliance_name=?", (name,))
    return members

# ── Ban / Suspension DB helpers ───────────────────────────────────────────────

def is_banned(uid):
    with get_db() as conn:
        return conn.execute("SELECT 1 FROM bans WHERE user_id=?", (uid,)).fetchone() is not None

def get_ban(uid):
    with get_db() as conn:
        row = conn.execute("SELECT * FROM bans WHERE user_id=?", (uid,)).fetchone()
        return dict(row) if row else None

def get_all_bans():
    with get_db() as conn:
        return {r["user_id"]: {"reason": r["reason"], "date": r["timestamp"]}
                for r in conn.execute("SELECT * FROM bans").fetchall()}

def ban_player(uid, reason):
    with get_db() as conn:
        conn.execute("INSERT OR REPLACE INTO bans (user_id, reason, timestamp) VALUES (?,?,?)",
                     (uid, reason, time.time()))

def unban_player(uid):
    with get_db() as conn:
        conn.execute("DELETE FROM bans WHERE user_id=?", (uid,))

def is_suspended(uid):
    with get_db() as conn:
        row = conn.execute("SELECT * FROM suspensions WHERE user_id=?", (uid,)).fetchone()
        if not row:
            return False
        if row["expires_at"] and time.time() > row["expires_at"]:
            conn.execute("DELETE FROM suspensions WHERE user_id=?", (uid,))
            return False
        return True

def get_suspension(uid):
    with get_db() as conn:
        row = conn.execute("SELECT * FROM suspensions WHERE user_id=?", (uid,)).fetchone()
        return dict(row) if row else None

def get_all_suspensions():
    with get_db() as conn:
        return {r["user_id"]: {"reason": r["reason"], "expiry": r["expires_at"]}
                for r in conn.execute("SELECT * FROM suspensions").fetchall()}

def suspend_player_db(uid, reason, expires_at=None):
    with get_db() as conn:
        conn.execute("INSERT OR REPLACE INTO suspensions (user_id, reason, expires_at) VALUES (?,?,?)",
                     (uid, reason, expires_at))

def unsuspend_player(uid):
    with get_db() as conn:
        conn.execute("DELETE FROM suspensions WHERE user_id=?", (uid,))

# ── Admin log DB helpers ──────────────────────────────────────────────────────

def log_admin(action, admin_id, target_uid=None, detail=""):
    with get_db() as conn:
        conn.execute("INSERT INTO admin_log_entries (timestamp, action, admin_id, target_id, detail) VALUES (?,?,?,?,?)",
                     (time.time(), action, admin_id, target_uid, detail or ""))
    print(f"[ADMIN LOG] {action} | admin={admin_id} | target={target_uid} | {detail}")

def get_admin_log(limit=20):
    with get_db() as conn:
        rows = conn.execute(
            "SELECT * FROM admin_log_entries ORDER BY timestamp DESC LIMIT ?", (limit,)
        ).fetchall()
    return [dict(r) for r in reversed(rows)]

# ── Attack cooldown DB helpers ────────────────────────────────────────────────

def get_attack_cooldown(att_id, def_id):
    with get_db() as conn:
        row = conn.execute(
            "SELECT timestamp FROM attack_cooldowns WHERE att_id=? AND def_id=?",
            (att_id, def_id)
        ).fetchone()
        return row["timestamp"] if row else 0

def set_attack_cooldown(att_id, def_id):
    with get_db() as conn:
        conn.execute(
            "INSERT OR REPLACE INTO attack_cooldowns (att_id, def_id, timestamp) VALUES (?,?,?)",
            (att_id, def_id, time.time())
        )

# ══════════════════════════════════════════════════════════════════════════════
# MILITARY HELPERS
# ══════════════════════════════════════════════════════════════════════════════

def unit_cv(un):
    return un["attack"] * 0.5 + un["defense"] * 0.3 + un["speed"] * 0.2

def branch_power(units):
    return sum(unit_cv(u) * u["count"] for u in units)

def military_power_total(player):
    return int(sum(branch_power(v) for v in player["military"].values()))

def apply_losses(player, pct):
    for units in player["military"].values():
        for u in units:
            u["count"] = max(0, int(u["count"] * (1 - pct)))

def add_unit_to_military(player, branch, item):
    for ex in player["military"][branch]:
        if ex["name"] == item["name"]:
            ex["count"] += 1
            return
    player["military"][branch].append({
        "name": item["name"], "type": item["type"],
        "attack": item["attack"], "defense": item["defense"],
        "speed": item["speed"], "count": 1,
    })

# ══════════════════════════════════════════════════════════════════════════════
# PLAYER / ADMIN HELPERS  (DB-backed)
# ══════════════════════════════════════════════════════════════════════════════

def collect_income(player):
    now    = time.time()
    hrs    = (now - player["last_income_time"]) / 3600
    earned = int(player["banks"] * BANK_INCOME_PER_HOUR * hrs)
    if earned > 0:
        player["money"]           += earned
        player["last_income_time"] = now
        with get_db() as conn:
            conn.execute("UPDATE users SET money=?, last_income_time=? WHERE user_id=?",
                         (player["money"], player["last_income_time"], player["user_id"]))
    return earned

def factory_cost(player):
    return FACTORY_BASE_COST + player["factories"] * 2_000

def is_admin(uid):
    return uid == ADMIN_ID

async def send_ban_message(message_or_query, uid):
    ban    = get_ban(uid)
    reason = ban["reason"] if ban else "No reason given"
    text   = f"🚫 *You are banned from World Domination.*\nReason: _{reason}_"
    if hasattr(message_or_query, "reply_text"):
        await message_or_query.reply_text(text, parse_mode="Markdown")
    else:
        await message_or_query.answer("You are banned!", show_alert=True)

def player_display(uid, p):
    return f"{COUNTRY_LABELS.get(p['country'],'?')} — {p['username']} (id:{uid})"

# ══════════════════════════════════════════════════════════════════════════════
# BATTLE ENGINE
# ══════════════════════════════════════════════════════════════════════════════

def battle(attacker, defender):
    ap  = military_power_total(attacker) + attacker["money"] * 0.01
    dp  = military_power_total(defender) + defender["money"] * 0.01
    ar  = ap * random.uniform(0.75, 1.25)
    dr  = dp * random.uniform(0.75, 1.25)
    won = ar > dr
    w, l = (attacker, defender) if won else (defender, attacker)
    apply_losses(attacker, random.uniform(0.10, 0.25))
    apply_losses(defender, random.uniform(0.10, 0.25))
    plunder      = int(l["money"] * 0.15)
    l["money"]   = max(0, l["money"] - plunder)
    w["money"]  += plunder
    w["wins"]    = w.get("wins",   0) + 1
    l["losses"]  = l.get("losses", 0) + 1
    return won, plunder, int(ar), int(dr)

# ══════════════════════════════════════════════════════════════════════════════
# KEYBOARDS
# ══════════════════════════════════════════════════════════════════════════════

MENU_KEYS = ["btn_profile","btn_economy","btn_military","btn_market",
             "btn_banks","btn_factories","btn_alliance","btn_war",
             "btn_leaderboard","btn_settings"]

# Build reverse-lookup: button label → action key
_MENU_REVERSE = {}
for _lang, _strs in STRINGS.items():
    for _k, _v in _strs.items():
        if _k.startswith("btn_"):
            _MENU_REVERSE[_v] = _k[4:]   # e.g. "👤 Profile" → "profile"

def make_main_menu(lang):
    L = pl(lang)
    rows = [
        [t(L,"btn_profile"),    t(L,"btn_economy")],
        [t(L,"btn_military"),   t(L,"btn_market")],
        [t(L,"btn_banks"),      t(L,"btn_factories")],
        [t(L,"btn_alliance"),   t(L,"btn_war")],
        [t(L,"btn_leaderboard"),t(L,"btn_settings")],
    ]
    return ReplyKeyboardMarkup(rows, resize_keyboard=True)

def make_lang_keyboard():
    return InlineKeyboardMarkup([[
        InlineKeyboardButton("🇮🇷 فارسی",  callback_data="lang:fa"),
        InlineKeyboardButton("🇬🇧 English", callback_data="lang:en"),
    ]])

def make_country_keyboard(lang="en"):
    with get_db() as conn:
        taken = {r["country"] for r in conn.execute("SELECT country FROM users WHERE country IS NOT NULL").fetchall()}
    buttons, row = [], []
    for label, key in COUNTRIES.items():
        if key in taken:
            btn = InlineKeyboardButton(f"❌ {label}", callback_data=f"ct:{key}")
        else:
            btn = InlineKeyboardButton(label, callback_data=f"cc:{key}")
        row.append(btn)
        if len(row) == 2:
            buttons.append(row)
            row = []
    if row:
        buttons.append(row)
    return InlineKeyboardMarkup(buttons)

def make_attack_keyboard(uid):
    with get_db() as conn:
        rows = conn.execute("SELECT user_id, username, country FROM users WHERE user_id!=? AND country IS NOT NULL", (uid,)).fetchall()
    buttons = [
        [InlineKeyboardButton(
            f"{COUNTRY_LABELS.get(r['country'],'?')} ({r['username']})",
            callback_data=f"do_attack:{r['user_id']}"
        )]
        for r in rows
    ]
    return InlineKeyboardMarkup(buttons) if buttons else None

def make_alliance_join_keyboard(lang="en"):
    with get_db() as conn:
        als = [r["name"] for r in conn.execute("SELECT name FROM alliances").fetchall()]
    buttons = [[InlineKeyboardButton(n, callback_data=f"join_alliance:{n}")] for n in als]
    buttons.append([InlineKeyboardButton(t(lang,"alliance_cancel_btn"), callback_data="alliance_cancel")])
    return InlineKeyboardMarkup(buttons) if len(buttons) > 1 else None

def make_military_branch_keyboard(uid, lang="en"):
    branch_keys = ["branch_ground","branch_air","branch_missile",
                   "branch_air_defense","branch_navy","branch_intelligence"]
    branches_   = ["ground","air","missile","air_defense","navy","intelligence"]
    return InlineKeyboardMarkup([
        [InlineKeyboardButton(t(lang, bk), callback_data=f"mil_branch:{uid}:{br}")]
        for bk, br in zip(branch_keys, branches_)
    ])

def make_shop_main_keyboard(lang="en"):
    cat_keys = ["scat_air","scat_tanks","scat_infantry","scat_navy","scat_missiles","scat_air_defense"]
    cats_    = ["air","tanks","infantry","navy","missiles","air_defense"]
    return InlineKeyboardMarkup([
        [InlineKeyboardButton(t(lang, ck), callback_data=f"sc:{c}")]
        for ck, c in zip(cat_keys, cats_)
    ])

def make_shop_items_keyboard(country, cat, player_industry, lang="en"):
    items   = COUNTRY_SHOP.get(country, {}).get(cat, [])
    buttons = []
    for i, item in enumerate(items):
        if player_industry < item["industry_req"]:
            lbl = f"🔒 {item['name']} (Lv.{item['industry_req']})"
            btn = InlineKeyboardButton(lbl, callback_data="shop_locked")
        else:
            lbl = f"💰 {item['name']} — ${item['cost']:,}"
            btn = InlineKeyboardButton(lbl, callback_data=f"si:{cat}:{i}")
        buttons.append([btn])
    buttons.append([InlineKeyboardButton(t(lang,"back_btn"), callback_data="shop_back")])
    return InlineKeyboardMarkup(buttons)

def make_shop_confirm_keyboard(cat, idx, lang="en"):
    return InlineKeyboardMarkup([[
        InlineKeyboardButton(t(lang,"shop_confirm_btn"), callback_data=f"sb:{cat}:{idx}"),
        InlineKeyboardButton(t(lang,"shop_cancel_btn"),  callback_data="shop_back"),
    ]])

def make_economy_keyboard(lang, p):
    collect_income(p)
    return InlineKeyboardMarkup([
        [InlineKeyboardButton(t(lang,"banks_build_btn",cost=BANK_COST),
                              callback_data="do_build_bank")],
        [InlineKeyboardButton(t(lang,"factories_build_btn",cost=factory_cost(p)),
                              callback_data="do_build_factory")],
    ])

def make_banks_keyboard(lang, p):
    return InlineKeyboardMarkup([[
        InlineKeyboardButton(t(lang,"banks_build_btn",cost=BANK_COST),
                              callback_data="do_build_bank")
    ]])

def make_factories_keyboard(lang, p):
    return InlineKeyboardMarkup([[
        InlineKeyboardButton(t(lang,"factories_build_btn",cost=factory_cost(p)),
                              callback_data="do_build_factory")
    ]])

def make_alliance_action_keyboard(lang):
    return InlineKeyboardMarkup([
        [InlineKeyboardButton(t(lang,"alliance_create_btn"), callback_data="alliance_create")],
        [InlineKeyboardButton(t(lang,"alliance_join_btn"),   callback_data="alliance_join")],
    ])

def make_settings_keyboard(lang):
    return InlineKeyboardMarkup([[
        InlineKeyboardButton(t(lang,"settings_lang_btn"), callback_data="settings_lang")
    ]])

# ── Admin keyboards ───────────────────────────────────────────────────────────

def make_admin_panel_keyboard():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("👥 View Players",          callback_data="adm:view_players"),
         InlineKeyboardButton("🌍 View Countries",        callback_data="adm:view_countries")],
        [InlineKeyboardButton("💰 Give Money",            callback_data="adm:give_money"),
         InlineKeyboardButton("💸 Remove Money",          callback_data="adm:rm_money")],
        [InlineKeyboardButton("🏦 Give Banks",            callback_data="adm:give_banks"),
         InlineKeyboardButton("🏦 Remove Banks",          callback_data="adm:rm_banks")],
        [InlineKeyboardButton("🏭 Give Factories",        callback_data="adm:give_factories"),
         InlineKeyboardButton("🏭 Remove Factories",      callback_data="adm:rm_factories")],
        [InlineKeyboardButton("🪖 Give Military Units",   callback_data="adm:give_units"),
         InlineKeyboardButton("🗑 Remove Military Units", callback_data="adm:rm_units")],
        [InlineKeyboardButton("🌍 Change Country",        callback_data="adm:ch_country"),
         InlineKeyboardButton("❌ Remove Country",        callback_data="adm:rm_country")],
        [InlineKeyboardButton("🚫 Ban Player",            callback_data="adm:ban"),
         InlineKeyboardButton("✅ Unban Player",          callback_data="adm:unban")],
        [InlineKeyboardButton("⏸ Suspend Player",        callback_data="adm:suspend"),
         InlineKeyboardButton("▶️ Unsuspend Player",      callback_data="adm:unsuspend")],
        [InlineKeyboardButton("📢 Global Announcement",   callback_data="adm:announce")],
        [InlineKeyboardButton("🤝 View Alliances",        callback_data="adm:view_alliances"),
         InlineKeyboardButton("🗑 Delete Alliance",       callback_data="adm:del_alliance")],
        [InlineKeyboardButton("📊 Economy Statistics",    callback_data="adm:economy_stats")],
        [InlineKeyboardButton("📋 View Admin Log",        callback_data="adm:view_log")],
    ])

def make_admin_player_keyboard(action, skip_uid=None):
    """List all players as inline buttons for admin to pick."""
    all_players = get_all_players()
    all_bans    = get_all_bans()
    buttons = []
    for uid, p in all_players.items():
        if skip_uid and uid == skip_uid:
            continue
        label = f"{COUNTRY_LABELS.get(p['country'],'?')} — {p['username']}"
        if uid in all_bans:
            label = "🚫 " + label
        elif is_suspended(uid):
            label = "⏸ " + label
        buttons.append([InlineKeyboardButton(label, callback_data=f"adm_p:{action}:{uid}")])
    buttons.append([InlineKeyboardButton("❌ Cancel", callback_data="adm:panel")])
    return InlineKeyboardMarkup(buttons)

def make_admin_banned_keyboard(action):
    all_bans = get_all_bans()
    buttons  = []
    for uid in all_bans:
        tp = get_player(uid)
        label = f"{tp['username']} (id:{uid})" if tp else f"id:{uid}"
        buttons.append([InlineKeyboardButton(label, callback_data=f"adm_p:{action}:{uid}")])
    buttons.append([InlineKeyboardButton("❌ Cancel", callback_data="adm:panel")])
    return InlineKeyboardMarkup(buttons)

def make_admin_suspended_keyboard(action):
    all_sus = get_all_suspensions()
    buttons = []
    for uid in all_sus:
        tp = get_player(uid)
        label = f"{tp['username']} (id:{uid})" if tp else f"id:{uid}"
        buttons.append([InlineKeyboardButton(label, callback_data=f"adm_p:{action}:{uid}")])
    buttons.append([InlineKeyboardButton("❌ Cancel", callback_data="adm:panel")])
    return InlineKeyboardMarkup(buttons)

def make_admin_country_keyboard(action, player_uid):
    with get_db() as conn:
        taken = {r["country"] for r in
                 conn.execute("SELECT country FROM users WHERE user_id!=? AND country IS NOT NULL",
                              (player_uid,)).fetchall()}
    buttons = []
    for label, key in COUNTRIES.items():
        mark = "❌ " if key in taken else ""
        buttons.append([InlineKeyboardButton(f"{mark}{label}", callback_data=f"adm_ch:{player_uid}:{key}")])
    buttons.append([InlineKeyboardButton("❌ Cancel", callback_data="adm:panel")])
    return InlineKeyboardMarkup(buttons)

def make_admin_branch_keyboard(action, target_uid):
    branches = ["ground","air","missile","air_defense","navy","intelligence"]
    labels   = ["🪖 Ground","✈️ Air","🚀 Missile","🛡 Air Defense","🚢 Navy","🕵️ Intelligence"]
    return InlineKeyboardMarkup([
        [InlineKeyboardButton(lbl, callback_data=f"adm_br:{action}:{target_uid}:{br}")]
        for lbl, br in zip(labels, branches)
    ] + [[InlineKeyboardButton("❌ Cancel", callback_data="adm:panel")]])

def make_admin_unit_keyboard(action, target_uid, branch):
    p     = get_player(target_uid)
    units = p["military"][branch] if p else []
    return InlineKeyboardMarkup([
        [InlineKeyboardButton(f"{u['name']} ×{u['count']}",
                              callback_data=f"adm_unit:{action}:{target_uid}:{branch}:{i}")]
        for i, u in enumerate(units)
    ] + [[InlineKeyboardButton("❌ Cancel", callback_data="adm:panel")]])

def make_admin_alliance_keyboard(action):
    with get_db() as conn:
        names = [r["name"] for r in conn.execute("SELECT name FROM alliances").fetchall()]
    buttons = [[InlineKeyboardButton(name, callback_data=f"adm_al:{action}:{name}")] for name in names]
    buttons.append([InlineKeyboardButton("❌ Cancel", callback_data="adm:panel")])
    return InlineKeyboardMarkup(buttons)

# ══════════════════════════════════════════════════════════════════════════════
# TEXT BUILDERS
# ══════════════════════════════════════════════════════════════════════════════

def branch_label(lang, branch):
    return t(lang, f"branch_{branch}")

def profile_text(p):
    lang  = pl(p)
    total = military_power_total(p)
    al    = p.get("alliance") or t(lang,"profile_none")
    bl    = ""
    branch_map = {
        "ground":       "branch_ground",
        "air":          "branch_air",
        "missile":      "branch_missile",
        "air_defense":  "branch_air_defense",
        "navy":         "branch_navy",
        "intelligence": "branch_intelligence",
    }
    for br, bk in branch_map.items():
        bp    = int(branch_power(p["military"][br]))
        alive = sum(u["count"] for u in p["military"][br])
        bl   += t(lang,"profile_branch",branch=t(lang,bk),units=alive,power=bp) + "\n"
    inc = p["banks"] * BANK_INCOME_PER_HOUR
    return (
        f"{t(lang,'profile_header',country=COUNTRY_LABELS[p['country']],username=p['username'])}\n"
        f"━━━━━━━━━━━━━━━━━━━\n"
        f"{t(lang,'profile_money',money=p['money'])}\n"
        f"{t(lang,'profile_banks',banks=p['banks'],income=inc)}\n"
        f"{t(lang,'profile_factories',factories=p['factories'],industry=p['industry'])}\n"
        f"{t(lang,'profile_power',power=total)}\n"
        f"━━━━━━━━━━━━━━━━━━━\n"
        f"{bl}"
        f"━━━━━━━━━━━━━━━━━━━\n"
        f"{t(lang,'profile_alliance',alliance=al)}\n"
        f"{t(lang,'profile_record',wins=p['wins'],losses=p['losses'])}\n\n"
        f"{t(lang,'profile_footer')}"
    )

def branch_detail_text(p, branch):
    lang  = pl(p)
    units = p["military"][branch]
    bp    = int(branch_power(units))
    bname = branch_label(lang, branch)
    lines = [
        f"*{COUNTRY_LABELS[p['country']]} — {bname}*",
        t(lang,"branch_power_line",power=bp) + "\n"
    ]
    for un in units:
        cv  = int(unit_cv(un))
        ico = "✅" if un["count"] > 0 else "❌"
        lines.append(t(lang,"unit_line",
                       icon=ico, name=un["name"], count=un["count"],
                       type=un["type"], atk=un["attack"],
                       df=un["defense"], spd=un["speed"], cv=cv))
    return "\n".join(lines)

def economy_text(p):
    lang = pl(p)
    collect_income(p)
    inc  = p["banks"] * BANK_INCOME_PER_HOUR
    return (
        f"{t(lang,'economy_title',country=COUNTRY_LABELS[p['country']])}\n"
        f"━━━━━━━━━━━━━━━━━━━\n"
        f"{t(lang,'economy_money',money=p['money'])}\n"
        f"{t(lang,'economy_banks',banks=p['banks'],income=inc)}\n"
        f"{t(lang,'economy_factories',factories=p['factories'],industry=p['industry'])}\n"
        f"{t(lang,'economy_power',power=military_power_total(p))}\n"
        f"━━━━━━━━━━━━━━━━━━━\n"
        f"_{t(lang,'economy_income_note')}_"
    )

def banks_text(p):
    lang = pl(p)
    collect_income(p)
    inc  = p["banks"] * BANK_INCOME_PER_HOUR
    return (
        f"{t(lang,'banks_title',country=COUNTRY_LABELS[p['country']])}\n"
        f"━━━━━━━━━━━━━━━━━━━\n"
        f"{t(lang,'banks_current',banks=p['banks'],income=inc,money=p['money'])}"
    )

def factories_text(p):
    lang = pl(p)
    return (
        f"{t(lang,'factories_title',country=COUNTRY_LABELS[p['country']])}\n"
        f"━━━━━━━━━━━━━━━━━━━\n"
        f"{t(lang,'factories_current',factories=p['factories'],industry=p['industry'])}"
    )

# ══════════════════════════════════════════════════════════════════════════════
# SHOW MAIN MENU (helper used throughout)
# ══════════════════════════════════════════════════════════════════════════════

async def show_menu(msg_or_query, p, text):
    """Send text with persistent Reply Keyboard."""
    lang = pl(p)
    if hasattr(msg_or_query, "message"):      # CallbackQuery
        await msg_or_query.message.reply_text(text, parse_mode="Markdown",
                                              reply_markup=make_main_menu(lang))
    else:                                     # Message
        await msg_or_query.reply_text(text, parse_mode="Markdown",
                                      reply_markup=make_main_menu(lang))

# ══════════════════════════════════════════════════════════════════════════════
# /start COMMAND
# ══════════════════════════════════════════════════════════════════════════════

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    p   = get_player(uid)
    if p:
        lang   = pl(p)
        earned = collect_income(p)
        text   = t(lang,"already_playing",country=COUNTRY_LABELS[p["country"]])
        if earned:
            text += t(lang,"income_note",amount=earned)
        await update.message.reply_text(text, parse_mode="Markdown",
                                        reply_markup=make_main_menu(lang))
        return
    # Show language selection
    await update.message.reply_text(
        t("en","select_lang"),
        parse_mode="Markdown",
        reply_markup=make_lang_keyboard()
    )

# ══════════════════════════════════════════════════════════════════════════════
# LANGUAGE SELECTION CALLBACK
# ══════════════════════════════════════════════════════════════════════════════

async def lang_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q    = update.callback_query
    uid  = q.from_user.id
    lang = q.data.split(":")[1]
    await q.answer(t(lang,"lang_set"))

    p = get_player(uid)
    if p:
        p["lang"] = lang
        save_player(p)
        await q.edit_message_text(t(lang,"already_playing",country=COUNTRY_LABELS[p["country"]]),
                                   parse_mode="Markdown")
        await q.message.reply_text("✅", reply_markup=make_main_menu(lang))
        return

    pending_lang[uid] = lang
    await q.edit_message_text(
        t(lang,"choose_country"),
        parse_mode="Markdown",
        reply_markup=make_country_keyboard(lang)
    )

# ══════════════════════════════════════════════════════════════════════════════
# COUNTRY SELECTION CALLBACKS
# ══════════════════════════════════════════════════════════════════════════════

async def cc_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q        = update.callback_query
    uid      = q.from_user.id
    username = q.from_user.username or q.from_user.first_name
    lang     = pending_lang.get(uid, "en")

    if get_player(uid):
        await q.answer()
        await q.edit_message_text(t(lang,"already_playing",
                                    country=COUNTRY_LABELS[get_player(uid)["country"]]),
                                   parse_mode="Markdown")
        return

    key   = q.data.split(":")[1]
    with get_db() as conn:
        row = conn.execute("SELECT username FROM users WHERE country=?", (key,)).fetchone()
    taken = row["username"] if row else None
    if taken:
        await q.answer(t(lang,"country_taken_alert",
                          country=COUNTRY_LABELS[key], player=taken), show_alert=True)
        await q.edit_message_text(
            t(lang,"country_taken_text",country=COUNTRY_LABELS[key],player=taken),
            parse_mode="Markdown",
            reply_markup=make_country_keyboard(lang)
        )
        return

    await q.answer()
    p       = create_player(uid, username, key, lang)
    pending_lang.pop(uid, None)
    af      = p["military"]["air"]
    fighters= ", ".join(f"{u['name']} ×{u['count']}" for u in af)

    await q.edit_message_text(
        t(lang,"welcome_ingame",country=COUNTRY_LABELS[key],
          money=STARTING_MONEY, fighters=fighters),
        parse_mode="Markdown"
    )
    await q.message.reply_text("🎮", reply_markup=make_main_menu(lang))

async def ct_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q    = update.callback_query
    key  = q.data.split(":")[1]
    uid  = q.from_user.id
    lang = pending_lang.get(uid, "en")
    with get_db() as conn:
        row = conn.execute("SELECT username FROM users WHERE country=?", (key,)).fetchone()
    taken = row["username"] if row else "someone"
    await q.answer(t(lang,"country_taken_alert",
                      country=COUNTRY_LABELS[key],player=taken), show_alert=True)

# ══════════════════════════════════════════════════════════════════════════════
# MENU TEXT MESSAGE ROUTER
# ══════════════════════════════════════════════════════════════════════════════

async def menu_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid  = update.effective_user.id
    text = update.message.text or ""
    p    = get_player(uid)

    # ── Ban check ────────────────────────────────────────────────────────────
    if is_banned(uid):
        await send_ban_message(update.message, uid)
        return

    # ── Pending text input (admin multi-step OR alliance name) ───────────────
    if uid in waiting_input:
        state = waiting_input.pop(uid)
        st    = state["type"]
        if st == "create_alliance":
            await _do_create_alliance(update, p, text.strip())
        elif st == "admin_give_money":
            await _adm_apply_money(update, context, state["target"], text, "give")
        elif st == "admin_rm_money":
            await _adm_apply_money(update, context, state["target"], text, "remove")
        elif st == "admin_give_banks":
            await _adm_apply_banks(update, context, state["target"], text, "give")
        elif st == "admin_rm_banks":
            await _adm_apply_banks(update, context, state["target"], text, "remove")
        elif st == "admin_give_factories":
            await _adm_apply_factories(update, context, state["target"], text, "give")
        elif st == "admin_rm_factories":
            await _adm_apply_factories(update, context, state["target"], text, "remove")
        elif st == "admin_give_units":
            await _adm_apply_units(update, context, state["target"], state["branch"], text, "give")
        elif st == "admin_rm_units":
            await _adm_apply_units(update, context, state["target"], state["branch"], text, "remove")
        elif st == "admin_ban":
            await _adm_apply_ban(update, context, state["target"], text)
        elif st == "admin_suspend":
            await _adm_apply_suspend(update, context, state["target"], text)
        elif st == "admin_announce":
            await _adm_apply_announce(update, context, text)
        return

    if not p:
        await update.message.reply_text(t("en","not_started"))
        return

    lang   = pl(p)
    action = _MENU_REVERSE.get(text)

    # ── Suspension check (profile still allowed) ─────────────────────────────
    suspended_actions = {"economy","military","market","banks","factories","alliance","war"}
    if is_suspended(uid) and action in suspended_actions:
        sus = get_suspension(uid)
        reason  = sus["reason"] if sus else "No reason given"
        expiry  = sus["expires_at"] if sus else None
        exp_str = f" until {time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime(expiry))}" if expiry else " indefinitely"
        await update.message.reply_text(
            f"⏸ *You are suspended{exp_str}.*\nReason: _{reason}_\n\nYou can still view your profile.",
            parse_mode="Markdown"
        )
        return

    if   action == "profile":     await _show_profile(update, p)
    elif action == "economy":     await _show_economy(update, p)
    elif action == "military":    await _show_military(update, p)
    elif action == "market":      await _show_shop(update, p)
    elif action == "banks":       await _show_banks(update, p)
    elif action == "factories":   await _show_factories(update, p)
    elif action == "alliance":    await _show_alliance(update, p)
    elif action == "war":         await _show_war(update, p)
    elif action == "leaderboard": await _show_leaderboard(update, p)
    elif action == "settings":    await _show_settings(update, p)
    # else: silently ignore unknown text (could be other bot messages)

# ──────────────────────────────────────────────
# Section handlers (called from menu_handler)
# ──────────────────────────────────────────────

async def _show_profile(msg, p):
    lang   = pl(p)
    earned = collect_income(p)
    text   = profile_text(p)
    if earned:
        text += t(lang,"income_note",amount=earned)
    await msg.message.reply_text(text, parse_mode="Markdown",
                                  reply_markup=make_main_menu(lang))

async def _show_economy(msg, p):
    lang = pl(p)
    await msg.message.reply_text(economy_text(p), parse_mode="Markdown",
                                  reply_markup=make_economy_keyboard(lang,p))

async def _show_banks(msg, p):
    lang = pl(p)
    collect_income(p)
    await msg.message.reply_text(banks_text(p), parse_mode="Markdown",
                                  reply_markup=make_banks_keyboard(lang,p))

async def _show_factories(msg, p):
    lang = pl(p)
    await msg.message.reply_text(factories_text(p), parse_mode="Markdown",
                                  reply_markup=make_factories_keyboard(lang,p))

async def _show_military(msg, p):
    lang = pl(p)
    await msg.message.reply_text(
        t(lang,"military_title",country=COUNTRY_LABELS[p["country"]]),
        parse_mode="Markdown",
        reply_markup=make_military_branch_keyboard(p["user_id"],lang)
    )

async def _show_shop(msg, p):
    lang = pl(p)
    collect_income(p)
    await msg.message.reply_text(
        f"{t(lang,'shop_title',country=COUNTRY_LABELS[p['country']])}\n\n"
        f"{t(lang,'shop_sub',money=p['money'],industry=p['industry'])}",
        parse_mode="Markdown",
        reply_markup=make_shop_main_keyboard(lang)
    )

async def _show_war(msg, p):
    lang = pl(p)
    kb   = make_attack_keyboard(p["user_id"])
    if not kb:
        await msg.message.reply_text(t(lang,"war_no_targets"))
        return
    await msg.message.reply_text(t(lang,"war_title"), parse_mode="Markdown", reply_markup=kb)

async def _show_alliance(msg, p):
    lang = pl(p)
    if p.get("alliance"):
        al   = get_alliance(p["alliance"]) or {}
        lead_p = get_player(al.get("leader",0)) if al else None
        lead = lead_p["username"] if lead_p else "?"
        text = (f"{t(lang,'alliance_title')}\n\n"
                f"{t(lang,'alliance_yours',name=p['alliance'],count=len(al.get('members',[])),leader=lead)}")
        await msg.message.reply_text(text, parse_mode="Markdown")
    else:
        await msg.message.reply_text(
            f"{t(lang,'alliance_title')}\n\n{t(lang,'alliance_none')}",
            parse_mode="Markdown",
            reply_markup=make_alliance_action_keyboard(lang)
        )

async def _show_leaderboard(msg, p):
    lang       = pl(p)
    all_players = get_all_players()
    if not all_players:
        await msg.message.reply_text(t(lang,"lb_empty"))
        return
    scored = []
    for uid, pp in all_players.items():
        hrs   = (time.time() - pp["last_income_time"]) / 3600
        est   = pp["money"] + int(pp["banks"] * BANK_INCOME_PER_HOUR * hrs)
        score = est + military_power_total(pp) * 10
        scored.append((score, pp))
    scored.sort(reverse=True)
    medals = ["🥇","🥈","🥉"]
    lines  = [f"{t(lang,'lb_title')}\n"]
    for i, (_, pp) in enumerate(scored[:10]):
        medal = medals[i] if i < 3 else f"{i+1}."
        lines.append(t(lang,"lb_row",
                       medal=medal, country=COUNTRY_LABELS.get(pp["country"],"?"),
                       player=pp["username"], money=pp["money"],
                       power=military_power_total(pp),
                       industry=pp["industry"],
                       wins=pp["wins"], losses=pp["losses"]))
    await msg.message.reply_text("\n".join(lines), parse_mode="Markdown")

async def _show_settings(msg, p):
    lang = pl(p)
    await msg.message.reply_text(
        f"{t(lang,'settings_title')}\n\n{t(lang,'settings_sub')}",
        parse_mode="Markdown",
        reply_markup=make_settings_keyboard(lang)
    )

async def _do_create_alliance(update, p, name):
    lang = pl(p)
    if not name:
        await update.message.reply_text(t(lang,"alliance_ask_name"))
        waiting_input[p["user_id"]] = {"type":"create_alliance"}
        return
    if len(name) > 30:
        name = name[:30]
    if get_alliance(name):
        await update.message.reply_text(t(lang,"alliance_exists",name=name),
                                         parse_mode="Markdown")
        return
    save_alliance(name, {"name": name, "leader": p["user_id"], "members": [p["user_id"]]})
    p["alliance"] = name
    save_player(p)
    await update.message.reply_text(t(lang,"alliance_created",name=name),
                                     parse_mode="Markdown")

# ══════════════════════════════════════════════════════════════════════════════
# INLINE BUTTON CALLBACKS
# ══════════════════════════════════════════════════════════════════════════════

# ── Military branch ──────────────────────────────────────────────────────────

async def mil_branch_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q   = update.callback_query
    await q.answer()
    _, uid_s, branch = q.data.split(":")
    uid = int(uid_s)
    p   = get_player(uid)
    if not p:
        await q.edit_message_text("Player not found.")
        return
    lang = pl(p)
    back = InlineKeyboardMarkup([[InlineKeyboardButton(
        t(lang,"back_btn"), callback_data=f"mil_back:{uid}")]])
    await q.edit_message_text(branch_detail_text(p,branch),
                               parse_mode="Markdown", reply_markup=back)

async def mil_back_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q   = update.callback_query
    await q.answer()
    uid = int(q.data.split(":")[1])
    p   = get_player(uid)
    if not p:
        await q.edit_message_text("Player not found.")
        return
    lang = pl(p)
    await q.edit_message_text(
        t(lang,"military_title",country=COUNTRY_LABELS[p["country"]]),
        parse_mode="Markdown",
        reply_markup=make_military_branch_keyboard(uid,lang)
    )

# ── Economy inline buttons ────────────────────────────────────────────────────

async def do_build_bank_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q   = update.callback_query
    await q.answer()
    uid = q.from_user.id
    p   = get_player(uid)
    if not p:
        return
    lang = pl(p)
    collect_income(p)
    if p["money"] < BANK_COST:
        await q.answer(t(lang,"not_enough",need=BANK_COST,have=p["money"]),show_alert=True)
        return
    p["money"] -= BANK_COST
    p["banks"] += 1
    save_player(p)
    inc = p["banks"] * BANK_INCOME_PER_HOUR
    await q.edit_message_text(
        t(lang,"bank_built",num=p["banks"],banks=p["banks"],income=inc,money=p["money"]),
        parse_mode="Markdown",
        reply_markup=make_banks_keyboard(lang,p)
    )

async def do_build_factory_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q   = update.callback_query
    await q.answer()
    uid = q.from_user.id
    p   = get_player(uid)
    if not p:
        return
    lang = pl(p)
    collect_income(p)
    cost = factory_cost(p)
    if p["money"] < cost:
        await q.answer(t(lang,"not_enough",need=cost,have=p["money"]),show_alert=True)
        return
    p["money"]     -= cost
    p["factories"] += 1
    p["industry"]   = 1 + p["factories"]
    save_player(p)
    nc = factory_cost(p)
    await q.edit_message_text(
        t(lang,"factory_built",num=p["factories"],industry=p["industry"],
          money=p["money"],next_cost=nc),
        parse_mode="Markdown",
        reply_markup=make_factories_keyboard(lang,p)
    )

# ── Shop ──────────────────────────────────────────────────────────────────────

async def shop_cat_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q   = update.callback_query
    await q.answer()
    uid = q.from_user.id
    p   = get_player(uid)
    if not p:
        return
    lang = pl(p)
    cat  = q.data.split(":")[1]
    # map cat → label key
    cat_key_map = {"air":"scat_air","tanks":"scat_tanks","infantry":"scat_infantry",
                   "navy":"scat_navy","missiles":"scat_missiles","air_defense":"scat_air_defense"}
    cat_label   = t(lang, cat_key_map.get(cat, cat))
    items = COUNTRY_SHOP.get(p["country"],{}).get(cat,[])
    if not items:
        await q.answer(t(lang,"no_items"), show_alert=True)
        return
    await q.edit_message_text(
        t(lang,"shop_cat_title",cat=cat_label,
          country=COUNTRY_LABELS[p["country"]],
          money=p["money"], industry=p["industry"]),
        parse_mode="Markdown",
        reply_markup=make_shop_items_keyboard(p["country"],cat,p["industry"],lang)
    )

async def shop_item_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q   = update.callback_query
    uid = q.from_user.id
    p   = get_player(uid)
    if not p:
        await q.answer()
        return
    lang = pl(p)
    _, cat, idx_s = q.data.split(":")
    idx   = int(idx_s)
    items = COUNTRY_SHOP.get(p["country"],{}).get(cat,[])
    if idx >= len(items):
        await q.answer()
        return
    item = items[idx]
    if p["industry"] < item["industry_req"]:
        await q.answer(t(lang,"shop_locked_alert"), show_alert=True)
        return
    await q.answer()
    cv = int(item["attack"]*0.5 + item["defense"]*0.3 + item["speed"]*0.2)
    await q.edit_message_text(
        t(lang,"shop_item_detail",name=item["name"],type=item["type"],
          atk=item["attack"],df=item["defense"],spd=item["speed"],
          cv=cv,cost=item["cost"],ir=item["industry_req"]),
        parse_mode="Markdown",
        reply_markup=make_shop_confirm_keyboard(cat,idx,lang)
    )

async def shop_buy_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q   = update.callback_query
    uid = q.from_user.id
    p   = get_player(uid)
    if not p:
        await q.answer()
        return
    lang = pl(p)
    _, cat, idx_s = q.data.split(":")
    idx   = int(idx_s)
    items = COUNTRY_SHOP.get(p["country"],{}).get(cat,[])
    if idx >= len(items):
        await q.answer()
        return
    item = items[idx]
    if p["industry"] < item["industry_req"]:
        await q.answer(t(lang,"shop_locked_alert"), show_alert=True)
        return
    collect_income(p)
    if p["money"] < item["cost"]:
        await q.answer(t(lang,"shop_not_enough",need=item["cost"],have=p["money"]),show_alert=True)
        return
    p["money"] -= item["cost"]
    branch = SHOP_TO_BRANCH[cat]
    add_unit_to_military(p, branch, item)
    save_player(p)
    cv  = int(item["attack"]*0.5 + item["defense"]*0.3 + item["speed"]*0.2)
    bname = branch_label(lang, branch)
    await q.answer()
    await q.edit_message_text(
        t(lang,"shop_bought",name=item["name"],branch=bname,
          cv=cv,money=p["money"],power=military_power_total(p)),
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton(t(lang,"shop_keep"),    callback_data=f"sc:{cat}")],
            [InlineKeyboardButton(t(lang,"shop_profile"), callback_data="profile_btn")],
        ])
    )

async def shop_back_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q   = update.callback_query
    await q.answer()
    uid = q.from_user.id
    p   = get_player(uid)
    if not p:
        return
    lang = pl(p)
    await q.edit_message_text(
        f"{t(lang,'shop_title',country=COUNTRY_LABELS[p['country']])}\n\n"
        f"{t(lang,'shop_sub',money=p['money'],industry=p['industry'])}",
        parse_mode="Markdown",
        reply_markup=make_shop_main_keyboard(lang)
    )

async def shop_locked_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q    = update.callback_query
    uid  = q.from_user.id
    p    = get_player(uid)
    lang = pl(p) if p else "en"
    await q.answer(t(lang,"shop_locked_alert"), show_alert=True)

async def profile_btn_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q   = update.callback_query
    await q.answer()
    uid = q.from_user.id
    p   = get_player(uid)
    if not p:
        return
    lang   = pl(p)
    earned = collect_income(p)
    text   = profile_text(p)
    if earned:
        text += t(lang,"income_note",amount=earned)
    await q.edit_message_text(text, parse_mode="Markdown")

# ── War ───────────────────────────────────────────────────────────────────────

async def do_attack_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q      = update.callback_query
    await q.answer()
    att_id = q.from_user.id
    def_id = int(q.data.split(":")[1])
    att    = get_player(att_id)
    dfn    = get_player(def_id)
    if not att or not dfn:
        await q.edit_message_text("Player not found.")
        return
    lang = pl(att)
    last = get_attack_cooldown(att_id, def_id)
    if time.time() - last < 3600:
        mins = int((3600-(time.time()-last))/60)
        await q.edit_message_text(
            t(lang,"war_cooldown",player=dfn["username"],mins=mins),
            parse_mode="Markdown"
        )
        return
    collect_income(att)
    collect_income(dfn)
    ac  = COUNTRY_LABELS[att["country"]]
    dc  = COUNTRY_LABELS[dfn["country"]]
    won, plunder, ar, dr = battle(att, dfn)
    set_attack_cooldown(att_id, def_id)
    save_player(att)
    save_player(dfn)
    ap_after = military_power_total(att)
    dp_after = military_power_total(dfn)
    if won:
        txt = t(lang,"battle_victory",attacker=ac,defender=dc,
                 ar=ar,dr=dr,plunder=plunder,power=ap_after)
    else:
        txt = t(lang,"battle_defeat",attacker=ac,defender=dc,
                 ar=ar,dr=dr,plunder=plunder,power=ap_after)
    await q.edit_message_text(txt, parse_mode="Markdown")
    # Notify defender
    def_lang = pl(dfn)
    try:
        if won:
            ntxt = t(def_lang,"notif_lost",attacker=ac,ar=ar,dr=dr,
                      plunder=plunder,power=dp_after)
        else:
            ntxt = t(def_lang,"notif_defended",attacker=ac,ar=ar,dr=dr,power=dp_after)
        await context.bot.send_message(chat_id=def_id, text=ntxt, parse_mode="Markdown")
    except Exception:
        pass

# ── Alliance inline buttons ───────────────────────────────────────────────────

async def alliance_create_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q   = update.callback_query
    await q.answer()
    uid = q.from_user.id
    p   = get_player(uid)
    if not p:
        return
    lang = pl(p)
    if p.get("alliance"):
        await q.answer(t(lang,"alliance_already_in",name=p["alliance"]),show_alert=True)
        return
    waiting_input[uid] = {"type":"create_alliance"}
    await q.edit_message_text(t(lang,"alliance_ask_name"), parse_mode="Markdown")

async def alliance_join_callback_btn(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q   = update.callback_query
    await q.answer()
    uid = q.from_user.id
    p   = get_player(uid)
    if not p:
        return
    lang = pl(p)
    if p.get("alliance"):
        await q.answer(t(lang,"alliance_already_in",name=p["alliance"]),show_alert=True)
        return
    with get_db() as conn:
        has_alliances = conn.execute("SELECT 1 FROM alliances LIMIT 1").fetchone() is not None
    if not has_alliances:
        await q.answer(t(lang,"alliance_none_exist"),show_alert=True)
        return
    kb = make_alliance_join_keyboard(lang)
    await q.edit_message_text(t(lang,"alliance_pick"),parse_mode="Markdown",reply_markup=kb)

async def join_alliance_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q    = update.callback_query
    await q.answer()
    uid  = q.from_user.id
    p    = get_player(uid)
    if not p:
        return
    lang = pl(p)
    if p.get("alliance"):
        await q.answer(t(lang,"alliance_already_in",name=p["alliance"]),show_alert=True)
        return
    name = q.data.split(":",1)[1]
    al   = get_alliance(name)
    if not al:
        await q.edit_message_text(t(lang,"alliance_not_found",name=name),parse_mode="Markdown")
        return
    if uid not in al["members"]:
        al["members"].append(uid)
    save_alliance(name, al)
    p["alliance"] = name
    save_player(p)
    await q.edit_message_text(
        t(lang,"alliance_joined",name=name,count=len(al["members"])),
        parse_mode="Markdown"
    )

async def alliance_cancel_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q   = update.callback_query
    await q.answer()
    uid = q.from_user.id
    p   = get_player(uid)
    if not p:
        return
    lang = pl(p)
    await q.edit_message_text(
        f"{t(lang,'alliance_title')}\n\n{t(lang,'alliance_none')}",
        parse_mode="Markdown",
        reply_markup=make_alliance_action_keyboard(lang)
    )

# ── Settings ──────────────────────────────────────────────────────────────────

async def settings_lang_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q   = update.callback_query
    await q.answer()
    uid = q.from_user.id
    p   = get_player(uid)
    if p:
        new_lang = "fa" if p.get("lang","en") == "en" else "en"
        p["lang"] = new_lang
        save_player(p)
        await q.edit_message_text(
            f"{t(new_lang,'settings_title')}\n\n{t(new_lang,'settings_sub')}",
            parse_mode="Markdown",
            reply_markup=make_settings_keyboard(new_lang)
        )
        await q.message.reply_text("✅", reply_markup=make_main_menu(new_lang))
    else:
        # Show language selection for non-players
        await q.edit_message_text(t("en","select_lang"),
                                   parse_mode="Markdown",
                                   reply_markup=make_lang_keyboard())

# ══════════════════════════════════════════════════════════════════════════════
# ADMIN COMMAND & CALLBACKS
# ══════════════════════════════════════════════════════════════════════════════

async def cmd_admin(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    if not is_admin(uid):
        await update.message.reply_text("❌ Access denied.")
        return
    await update.message.reply_text(
        "🛡 *Admin Panel — World Domination*\n\nSelect an action:",
        parse_mode="Markdown",
        reply_markup=make_admin_panel_keyboard()
    )

async def adm_main_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q   = update.callback_query
    uid = q.from_user.id
    if not is_admin(uid):
        await q.answer("Access denied.", show_alert=True)
        return
    await q.answer()
    action = q.data.split(":",1)[1]

    # ── View panels that don't need player selection ──────────────────────────
    if action == "panel":
        await q.edit_message_text("🛡 *Admin Panel*\nSelect an action:",
                                   parse_mode="Markdown",
                                   reply_markup=make_admin_panel_keyboard())
        return

    if action == "view_players":
        all_players = get_all_players()
        if not all_players:
            await q.edit_message_text("No players yet.", reply_markup=make_admin_panel_keyboard())
            return
        lines = ["👥 *All Players:*\n"]
        for puid, p in all_players.items():
            status = "🚫" if is_banned(puid) else ("⏸" if is_suspended(puid) else "✅")
            lines.append(
                f"{status} *{p['username']}* (id:`{puid}`)\n"
                f"   {COUNTRY_LABELS.get(p['country'],'?')} | "
                f"💰${p['money']:,} | 🏦{p['banks']} | 🏭{p['factories']} | "
                f"⚔️{military_power_total(p):,} | {p['wins']}W/{p['losses']}L"
            )
        await q.edit_message_text("\n".join(lines), parse_mode="Markdown",
                                   reply_markup=make_admin_panel_keyboard())
        return

    if action == "view_countries":
        with get_db() as conn:
            taken = {r["country"]: r["username"] for r in
                     conn.execute("SELECT country, username FROM users WHERE country IS NOT NULL").fetchall()}
        lines = ["🌍 *Country Occupancy:*\n"]
        for label, key in COUNTRIES.items():
            if key in taken:
                lines.append(f"✅ {label} — {taken[key]}")
            else:
                lines.append(f"⬜ {label} — _(free)_")
        await q.edit_message_text("\n".join(lines), parse_mode="Markdown",
                                   reply_markup=make_admin_panel_keyboard())
        return

    if action == "view_alliances":
        all_als = get_all_alliances()
        if not all_als:
            await q.edit_message_text("No alliances.", reply_markup=make_admin_panel_keyboard())
            return
        lines = ["🤝 *Alliances:*\n"]
        for name, al in all_als.items():
            leader_p = get_player(al["leader"])
            leader   = leader_p["username"] if leader_p else "?"
            lines.append(f"*{name}* — Leader: {leader} | Members: {len(al['members'])}")
        await q.edit_message_text("\n".join(lines), parse_mode="Markdown",
                                   reply_markup=make_admin_panel_keyboard())
        return

    if action == "economy_stats":
        with get_db() as conn:
            stats = conn.execute(
                "SELECT COUNT(*) as cnt, SUM(money) as tm, SUM(banks) as tb, SUM(factories) as tf FROM users"
            ).fetchone()
        all_players = get_all_players()
        if not stats or not stats["cnt"]:
            await q.edit_message_text("No players.", reply_markup=make_admin_panel_keyboard())
            return
        total_income = (stats["tb"] or 0) * BANK_INCOME_PER_HOUR
        richest      = max(all_players.items(), key=lambda x: x[1]["money"]) if all_players else None
        strongest    = max(all_players.items(), key=lambda x: military_power_total(x[1])) if all_players else None
        with get_db() as conn:
            al_cnt = conn.execute("SELECT COUNT(*) as c FROM alliances").fetchone()["c"]
        text = (
            f"📊 *Economy Statistics*\n\n"
            f"👥 Total players: {stats['cnt']}\n"
            f"💰 Total treasury: ${stats['tm'] or 0:,}\n"
            f"🏦 Total banks: {stats['tb'] or 0} (${total_income:,}/hr income)\n"
            f"🏭 Total factories: {stats['tf'] or 0}\n"
            f"🤝 Total alliances: {al_cnt}\n\n"
        )
        if richest:
            text += f"🏆 Richest: *{richest[1]['username']}* — ${richest[1]['money']:,}\n"
        if strongest:
            text += f"⚔️ Most powerful: *{strongest[1]['username']}* — {military_power_total(strongest[1]):,}"
        await q.edit_message_text(text, parse_mode="Markdown",
                                   reply_markup=make_admin_panel_keyboard())
        return

    if action == "view_log":
        entries = get_admin_log(20)
        if not entries:
            await q.edit_message_text("No admin actions logged yet.",
                                       reply_markup=make_admin_panel_keyboard())
            return
        lines = ["📋 *Recent Admin Log (last 20):*\n"]
        for entry in entries:
            ts  = time.strftime("%m/%d %H:%M", time.gmtime(entry["timestamp"]))
            tgt = f"→ id:{entry['target_id']}" if entry["target_id"] else ""
            lines.append(f"`{ts}` *{entry['action']}* {tgt}\n   {entry['detail']}")
        await q.edit_message_text("\n".join(lines), parse_mode="Markdown",
                                   reply_markup=make_admin_panel_keyboard())
        return

    if action == "announce":
        waiting_input[uid] = {"type": "admin_announce"}
        await q.edit_message_text(
            "📢 *Global Announcement*\nType your message to send to all players:"
        )
        return

    # ── Actions requiring player selection ────────────────────────────────────
    if action == "unban":
        if not get_all_bans():
            await q.answer("No banned players.", show_alert=True)
            return
        await q.edit_message_text("✅ *Unban Player* — select player:",
                                   parse_mode="Markdown",
                                   reply_markup=make_admin_banned_keyboard("unban"))
        return

    if action == "unsuspend":
        if not get_all_suspensions():
            await q.answer("No suspended players.", show_alert=True)
            return
        await q.edit_message_text("▶️ *Unsuspend Player* — select player:",
                                   parse_mode="Markdown",
                                   reply_markup=make_admin_suspended_keyboard("unsuspend"))
        return

    if action == "del_alliance":
        with get_db() as conn:
            has_al = conn.execute("SELECT 1 FROM alliances LIMIT 1").fetchone()
        if not has_al:
            await q.answer("No alliances.", show_alert=True)
            return
        await q.edit_message_text("🗑 *Delete Alliance* — select alliance:",
                                   parse_mode="Markdown",
                                   reply_markup=make_admin_alliance_keyboard("del"))
        return

    with get_db() as conn:
        has_players = conn.execute("SELECT 1 FROM users LIMIT 1").fetchone()
    if not has_players:
        await q.answer("No players in game yet.", show_alert=True)
        return

    prompts = {
        "give_money":      "💰 *Give Money* — select player:",
        "rm_money":        "💸 *Remove Money* — select player:",
        "give_banks":      "🏦 *Give Banks* — select player:",
        "rm_banks":        "🏦 *Remove Banks* — select player:",
        "give_factories":  "🏭 *Give Factories* — select player:",
        "rm_factories":    "🏭 *Remove Factories* — select player:",
        "give_units":      "🪖 *Give Military Units* — select player:",
        "rm_units":        "🗑 *Remove Units* — select player:",
        "ch_country":      "🌍 *Change Country* — select player:",
        "rm_country":      "❌ *Remove Country (Reset)* — select player:",
        "ban":             "🚫 *Ban Player* — select player:",
        "suspend":         "⏸ *Suspend Player* — select player:",
    }
    prompt = prompts.get(action, f"Select player for: {action}")
    await q.edit_message_text(prompt, parse_mode="Markdown",
                               reply_markup=make_admin_player_keyboard(action))

async def adm_player_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Admin has selected a player. adm_p:<action>:<uid>"""
    q      = update.callback_query
    adm_id = q.from_user.id
    if not is_admin(adm_id):
        await q.answer("Access denied.", show_alert=True)
        return
    await q.answer()
    _, action, uid_s = q.data.split(":")
    target_uid = int(uid_s)
    tp = get_player(target_uid)

    if action == "unban":
        if is_banned(target_uid):
            unban_player(target_uid)
            log_admin("unban", adm_id, target_uid, detail=f"user={tp['username'] if tp else target_uid}")
            await q.edit_message_text(f"✅ Player `{target_uid}` unbanned.", parse_mode="Markdown",
                                       reply_markup=make_admin_panel_keyboard())
        else:
            await q.edit_message_text("Player is not banned.", reply_markup=make_admin_panel_keyboard())
        return

    if action == "unsuspend":
        if is_suspended(target_uid):
            unsuspend_player(target_uid)
            log_admin("unsuspend", adm_id, target_uid, detail=f"user={tp['username'] if tp else target_uid}")
            await q.edit_message_text(f"▶️ Player `{target_uid}` unsuspended.", parse_mode="Markdown",
                                       reply_markup=make_admin_panel_keyboard())
        else:
            await q.edit_message_text("Player is not suspended.", reply_markup=make_admin_panel_keyboard())
        return

    if not tp:
        await q.edit_message_text("❌ Player not found.", reply_markup=make_admin_panel_keyboard())
        return

    # Actions requiring text input
    text_input_actions = {
        "give_money":     ("admin_give_money",    f"💰 Give money to *{tp['username']}*. Enter amount (e.g. 5000):"),
        "rm_money":       ("admin_rm_money",      f"💸 Remove money from *{tp['username']}*. Enter amount:"),
        "give_banks":     ("admin_give_banks",    f"🏦 Give banks to *{tp['username']}*. Enter count:"),
        "rm_banks":       ("admin_rm_banks",      f"🏦 Remove banks from *{tp['username']}*. Enter count:"),
        "give_factories": ("admin_give_factories",f"🏭 Give factories to *{tp['username']}*. Enter count:"),
        "rm_factories":   ("admin_rm_factories",  f"🏭 Remove factories from *{tp['username']}*. Enter count:"),
        "ban":            ("admin_ban",           f"🚫 Ban *{tp['username']}*. Enter ban reason:"),
        "suspend":        ("admin_suspend",       f"⏸ Suspend *{tp['username']}*. Enter: reason|hours (e.g. 'spamming|24' or 'cheating|0' for permanent):"),
    }

    if action in text_input_actions:
        wtype, prompt = text_input_actions[action]
        waiting_input[adm_id] = {"type": wtype, "target": target_uid}
        await q.edit_message_text(prompt, parse_mode="Markdown")
        return

    if action in ("give_units", "rm_units"):
        await q.edit_message_text(
            f"{'🪖 Give' if action=='give_units' else '🗑 Remove'} units — *{tp['username']}*\nSelect branch:",
            parse_mode="Markdown",
            reply_markup=make_admin_branch_keyboard(action, target_uid)
        )
        return

    if action == "ch_country":
        await q.edit_message_text(
            f"🌍 Change country for *{tp['username']}*\nSelect new country:",
            parse_mode="Markdown",
            reply_markup=make_admin_country_keyboard(action, target_uid)
        )
        return

    if action == "rm_country":
        old_country = tp.get("country","?")
        uname = tp["username"]
        tp["country"]   = None
        tp["military"]  = {b: [] for b in BRANCHES}
        tp["banks"]     = 0
        tp["factories"] = 0
        tp["industry"]  = 1
        tp["money"]     = STARTING_MONEY
        tp["wins"]      = 0
        tp["losses"]    = 0
        tp["alliance"]  = None
        save_player(tp)
        log_admin("rm_country", adm_id, target_uid,
                   detail=f"reset {uname} from {old_country}")
        try:
            await context.bot.send_message(
                chat_id=target_uid,
                text="⚠️ An admin has reset your progress. Please use /start to choose a new country."
            )
        except Exception:
            pass
        await q.edit_message_text(
            f"✅ *{uname}* reset. Country removed and progress cleared.",
            parse_mode="Markdown", reply_markup=make_admin_panel_keyboard()
        )
        return

async def adm_branch_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Admin selected a branch for give/remove units. adm_br:<action>:<uid>:<branch>"""
    q      = update.callback_query
    adm_id = q.from_user.id
    if not is_admin(adm_id):
        await q.answer("Access denied.", show_alert=True)
        return
    await q.answer()
    _, action, uid_s, branch = q.data.split(":")
    target_uid = int(uid_s)
    tp = get_player(target_uid)
    if not tp:
        await q.edit_message_text("❌ Player not found.", reply_markup=make_admin_panel_keyboard())
        return
    if action == "give_units":
        waiting_input[adm_id] = {"type":"admin_give_units","target":target_uid,"branch":branch}
        await q.edit_message_text(
            f"🪖 Give units to *{tp['username']}* — *{branch}* branch.\n"
            f"Enter: `unit_name|count` (e.g. `T-90M Proryv|3`)\n"
            f"Use any military equipment name. Stats will be auto-set to defaults.",
            parse_mode="Markdown"
        )
    else:
        if not tp["military"].get(branch):
            await q.edit_message_text("No units in this branch.", reply_markup=make_admin_panel_keyboard())
            return
        await q.edit_message_text(
            f"🗑 Remove units from *{tp['username']}* — *{branch}* branch.\nSelect unit:",
            parse_mode="Markdown",
            reply_markup=make_admin_unit_keyboard(action, target_uid, branch)
        )

async def adm_unit_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Admin selected specific unit to remove. adm_unit:<action>:<uid>:<branch>:<idx>"""
    q      = update.callback_query
    adm_id = q.from_user.id
    if not is_admin(adm_id):
        await q.answer("Access denied.", show_alert=True)
        return
    await q.answer()
    _, action, uid_s, branch, idx_s = q.data.split(":")
    target_uid = int(uid_s)
    idx        = int(idx_s)
    tp = get_player(target_uid)
    if not tp or idx >= len(tp["military"][branch]):
        await q.edit_message_text("❌ Unit not found.", reply_markup=make_admin_panel_keyboard())
        return
    waiting_input[adm_id] = {"type":"admin_rm_units","target":target_uid,
                              "branch":branch,"unit_idx":idx}
    unit = tp["military"][branch][idx]
    await q.edit_message_text(
        f"🗑 Remove *{unit['name']}* (×{unit['count']}) from *{tp['username']}*.\n"
        f"Enter count to remove (or 'all' to remove all):",
        parse_mode="Markdown"
    )

async def adm_country_change_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Admin selected country for player. adm_ch:<player_uid>:<country_key>"""
    q      = update.callback_query
    adm_id = q.from_user.id
    if not is_admin(adm_id):
        await q.answer("Access denied.", show_alert=True)
        return
    await q.answer()
    _, player_uid_s, country_key = q.data.split(":")
    player_uid = int(player_uid_s)
    tp         = get_player(player_uid)
    if not tp:
        await q.edit_message_text("❌ Player not found.", reply_markup=make_admin_panel_keyboard())
        return
    with get_db() as conn:
        row = conn.execute(
            "SELECT username FROM users WHERE country=? AND user_id!=?",
            (country_key, player_uid)
        ).fetchone()
    if row:
        await q.answer(f"{COUNTRY_LABELS[country_key]} is taken by {row['username']}!", show_alert=True)
        return
    old = tp.get("country","?")
    tp["country"]  = country_key
    tp["military"] = copy.deepcopy(COUNTRY_MILITARY_TEMPLATES[country_key])
    save_player(tp)
    log_admin("ch_country", adm_id, player_uid, detail=f"{old} → {country_key}")
    try:
        await context.bot.send_message(
            chat_id=player_uid,
            text=f"🌍 An admin has changed your country to *{COUNTRY_LABELS[country_key]}*.",
            parse_mode="Markdown"
        )
    except Exception:
        pass
    await q.edit_message_text(
        f"✅ *{tp['username']}* now plays as *{COUNTRY_LABELS[country_key]}*.",
        parse_mode="Markdown", reply_markup=make_admin_panel_keyboard()
    )

async def adm_alliance_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Admin action on alliance. adm_al:<action>:<name>"""
    q      = update.callback_query
    adm_id = q.from_user.id
    if not is_admin(adm_id):
        await q.answer("Access denied.", show_alert=True)
        return
    await q.answer()
    parts  = q.data.split(":",2)
    action = parts[1]
    name   = parts[2]
    if action == "del":
        if get_alliance(name):
            members = delete_alliance(name)
            for mid in members:
                mp = get_player(mid)
                if mp:
                    mp["alliance"] = None
                    save_player(mp)
            log_admin("del_alliance", adm_id, detail=f"deleted alliance '{name}'")
            await q.edit_message_text(f"✅ Alliance *{name}* deleted.", parse_mode="Markdown",
                                       reply_markup=make_admin_panel_keyboard())
        else:
            await q.edit_message_text("Alliance not found.", reply_markup=make_admin_panel_keyboard())

# ── Admin input handlers (called from menu_handler waiting_input dispatch) ────

async def _adm_apply_money(update, context, target_uid, text, mode):
    adm_id = update.effective_user.id
    tp = get_player(target_uid)
    if not tp:
        await update.message.reply_text("❌ Player not found.")
        return
    try:
        amount = int(text.strip().replace(",","").replace("$",""))
    except ValueError:
        await update.message.reply_text("❌ Invalid amount. Please enter a number.")
        return
    if mode == "give":
        tp["money"] += amount
        save_player(tp)
        log_admin("give_money", adm_id, target_uid, detail=f"+${amount:,} → {tp['username']}")
        try:
            await context.bot.send_message(chat_id=target_uid,
                text=f"💰 *Admin gave you ${amount:,}!* New balance: ${tp['money']:,}",
                parse_mode="Markdown")
        except Exception:
            pass
        await update.message.reply_text(
            f"✅ Gave *${amount:,}* to *{tp['username']}*.\nNew balance: ${tp['money']:,}",
            parse_mode="Markdown", reply_markup=make_admin_panel_keyboard()
        )
    else:
        removed = min(amount, tp["money"])
        tp["money"] -= removed
        save_player(tp)
        log_admin("rm_money", adm_id, target_uid, detail=f"-${removed:,} from {tp['username']}")
        try:
            await context.bot.send_message(chat_id=target_uid,
                text=f"💸 *Admin removed ${removed:,} from your account.* Balance: ${tp['money']:,}",
                parse_mode="Markdown")
        except Exception:
            pass
        await update.message.reply_text(
            f"✅ Removed *${removed:,}* from *{tp['username']}*.\nNew balance: ${tp['money']:,}",
            parse_mode="Markdown", reply_markup=make_admin_panel_keyboard()
        )

async def _adm_apply_banks(update, context, target_uid, text, mode):
    adm_id = update.effective_user.id
    tp = get_player(target_uid)
    if not tp:
        await update.message.reply_text("❌ Player not found.")
        return
    try:
        count = int(text.strip())
    except ValueError:
        await update.message.reply_text("❌ Enter a valid number.")
        return
    if mode == "give":
        tp["banks"] += count
        save_player(tp)
        log_admin("give_banks", adm_id, target_uid, detail=f"+{count} banks → {tp['username']}")
        try:
            await context.bot.send_message(chat_id=target_uid,
                text=f"🏦 *Admin gave you {count} bank(s)!* Total: {tp['banks']}",
                parse_mode="Markdown")
        except Exception:
            pass
        await update.message.reply_text(
            f"✅ Gave *{count}* bank(s) to *{tp['username']}*. Total: {tp['banks']}",
            parse_mode="Markdown", reply_markup=make_admin_panel_keyboard()
        )
    else:
        removed = min(count, tp["banks"])
        tp["banks"] = max(0, tp["banks"] - count)
        save_player(tp)
        log_admin("rm_banks", adm_id, target_uid, detail=f"-{removed} banks from {tp['username']}")
        await update.message.reply_text(
            f"✅ Removed *{removed}* bank(s) from *{tp['username']}*. Total: {tp['banks']}",
            parse_mode="Markdown", reply_markup=make_admin_panel_keyboard()
        )

async def _adm_apply_factories(update, context, target_uid, text, mode):
    adm_id = update.effective_user.id
    tp = get_player(target_uid)
    if not tp:
        await update.message.reply_text("❌ Player not found.")
        return
    try:
        count = int(text.strip())
    except ValueError:
        await update.message.reply_text("❌ Enter a valid number.")
        return
    if mode == "give":
        tp["factories"] += count
        tp["industry"]   = 1 + tp["factories"]
        save_player(tp)
        log_admin("give_factories", adm_id, target_uid,
                   detail=f"+{count} factories → {tp['username']}, Lv.{tp['industry']}")
        try:
            await context.bot.send_message(chat_id=target_uid,
                text=f"🏭 *Admin gave you {count} factory/factories!* Industry: Lv.{tp['industry']}",
                parse_mode="Markdown")
        except Exception:
            pass
        await update.message.reply_text(
            f"✅ Gave *{count}* factory/factories to *{tp['username']}*. Industry: Lv.{tp['industry']}",
            parse_mode="Markdown", reply_markup=make_admin_panel_keyboard()
        )
    else:
        tp["factories"] = max(0, tp["factories"] - count)
        tp["industry"]  = 1 + tp["factories"]
        save_player(tp)
        log_admin("rm_factories", adm_id, target_uid,
                   detail=f"-{count} factories from {tp['username']}, Lv.{tp['industry']}")
        await update.message.reply_text(
            f"✅ Updated *{tp['username']}*: {tp['factories']} factories, Lv.{tp['industry']}",
            parse_mode="Markdown", reply_markup=make_admin_panel_keyboard()
        )

async def _adm_apply_units(update, context, target_uid, branch, text, mode):
    adm_id = update.effective_user.id
    tp = get_player(target_uid)
    if not tp:
        await update.message.reply_text("❌ Player not found.")
        return
    if mode == "give":
        # Format: unit_name|count
        try:
            parts = text.strip().split("|")
            unit_name = parts[0].strip()
            count     = int(parts[1].strip()) if len(parts) > 1 else 1
        except Exception:
            await update.message.reply_text("❌ Format: `unit_name|count` e.g. `T-90M Proryv|3`")
            return
        found = next((un for un in tp["military"][branch] if un["name"].lower() == unit_name.lower()), None)
        if found:
            found["count"] += count
        else:
            tp["military"][branch].append({
                "name": unit_name, "type": "Admin-Given",
                "attack": 100, "defense": 100, "speed": 100, "count": count
            })
        save_player(tp)
        log_admin("give_units", adm_id, target_uid,
                   detail=f"+{count}x {unit_name} ({branch}) → {tp['username']}")
        try:
            await context.bot.send_message(chat_id=target_uid,
                text=f"🪖 *Admin gave you {count}x {unit_name}!*",
                parse_mode="Markdown")
        except Exception:
            pass
        await update.message.reply_text(
            f"✅ Added *{count}×{unit_name}* to *{tp['username']}* ({branch}).",
            parse_mode="Markdown", reply_markup=make_admin_panel_keyboard()
        )
    else:
        try:
            count = int(text.strip()) if text.strip().lower() != "all" else 99999
        except Exception:
            count = 99999 if text.strip().lower() == "all" else 1
        units = tp["military"][branch]
        if not units:
            await update.message.reply_text("No units in this branch.")
            return
        unit    = units[0]
        removed = min(count, unit["count"])
        unit["count"] -= removed
        if unit["count"] <= 0:
            tp["military"][branch].remove(unit)
        save_player(tp)
        log_admin("rm_units", adm_id, target_uid,
                   detail=f"-{removed}x {unit['name']} ({branch}) from {tp['username']}")
        await update.message.reply_text(
            f"✅ Removed *{removed}×{unit['name']}* from *{tp['username']}* ({branch}).",
            parse_mode="Markdown", reply_markup=make_admin_panel_keyboard()
        )

async def _adm_apply_ban(update, context, target_uid, reason):
    adm_id = update.effective_user.id
    tp = get_player(target_uid)
    if not tp:
        await update.message.reply_text("❌ Player not found.")
        return
    ban_player(target_uid, reason.strip())
    log_admin("ban", adm_id, target_uid, detail=f"ban {tp['username']}: {reason}")
    try:
        await context.bot.send_message(
            chat_id=target_uid,
            text=f"🚫 *You have been banned from World Domination.*\nReason: _{reason}_",
            parse_mode="Markdown"
        )
    except Exception:
        pass
    await update.message.reply_text(
        f"✅ *{tp['username']}* banned.\nReason: {reason}",
        parse_mode="Markdown", reply_markup=make_admin_panel_keyboard()
    )

async def _adm_apply_suspend(update, context, target_uid, text):
    adm_id = update.effective_user.id
    tp = get_player(target_uid)
    if not tp:
        await update.message.reply_text("❌ Player not found.")
        return
    parts  = text.strip().split("|")
    reason = parts[0].strip()
    try:
        hours = float(parts[1].strip()) if len(parts) > 1 else 0
    except Exception:
        hours = 0
    expiry = (time.time() + hours * 3600) if hours > 0 else None
    suspend_player_db(target_uid, reason, expiry)
    exp_str = f"{hours:.0f}h" if hours > 0 else "permanent"
    log_admin("suspend", adm_id, target_uid, detail=f"suspend {tp['username']} ({exp_str}): {reason}")
    try:
        exp_msg = f" for {exp_str}" if hours > 0 else " permanently"
        await context.bot.send_message(
            chat_id=target_uid,
            text=f"⏸ *You have been suspended{exp_msg}.*\nReason: _{reason}_\n\nYou can still view your profile.",
            parse_mode="Markdown"
        )
    except Exception:
        pass
    await update.message.reply_text(
        f"✅ *{tp['username']}* suspended {exp_str}.\nReason: {reason}",
        parse_mode="Markdown", reply_markup=make_admin_panel_keyboard()
    )

async def _adm_apply_announce(update, context, text):
    adm_id = update.effective_user.id
    msg    = text.strip()
    if not msg:
        await update.message.reply_text("❌ Empty message.")
        return
    with get_db() as conn:
        all_uids = [r["user_id"] for r in conn.execute("SELECT user_id FROM users").fetchall()]
    sent, failed = 0, 0
    for puid in all_uids:
        try:
            await context.bot.send_message(
                chat_id=puid,
                text=f"📢 *Global Announcement from Admin:*\n\n{msg}",
                parse_mode="Markdown"
            )
            sent += 1
        except Exception:
            failed += 1
    log_admin("announce", adm_id, detail=f"sent to {sent} players: {msg[:60]}")
    await update.message.reply_text(
        f"📢 Announcement sent to *{sent}* player(s). Failed: {failed}.",
        parse_mode="Markdown", reply_markup=make_admin_panel_keyboard()
    )

# SLASH COMMANDS (admin/debug — kept working)
# ══════════════════════════════════════════════════════════════════════════════

async def cmd_profile(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    p   = get_player(uid)
    if not p:
        await update.message.reply_text(t("en","not_started"))
        return
    await _show_profile(update, p)

async def cmd_military(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    p   = get_player(uid)
    if not p:
        await update.message.reply_text(t("en","not_started"))
        return
    await _show_military(update, p)

async def cmd_shop(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    p   = get_player(uid)
    if not p:
        await update.message.reply_text(t("en","not_started"))
        return
    await _show_shop(update, p)

async def cmd_build_bank(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    p   = get_player(uid)
    if not p:
        await update.message.reply_text(t("en","not_started"))
        return
    await _show_banks(update, p)

async def cmd_build_factory(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    p   = get_player(uid)
    if not p:
        await update.message.reply_text(t("en","not_started"))
        return
    await _show_factories(update, p)

async def cmd_attack(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    p   = get_player(uid)
    if not p:
        await update.message.reply_text(t("en","not_started"))
        return
    await _show_war(update, p)

async def cmd_leaderboard(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    p   = get_player(uid)
    if not p:
        await update.message.reply_text(t("en","not_started"))
        return
    await _show_leaderboard(update, p)

async def cmd_alliance(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    p   = get_player(uid)
    if not p:
        await update.message.reply_text(t("en","not_started"))
        return
    await _show_alliance(update, p)

async def cmd_help(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid  = update.effective_user.id
    p    = get_player(uid)
    lang = pl(p) if p else "en"
    text = (
        "🌍 *World Domination*\n\n"
        "Use the menu buttons to navigate.\n\n"
        "*Slash commands (admin):*\n"
        "/start /profile /military /shop\n"
        "/build_bank /build_factory\n"
        "/attack /alliance /leaderboard /help"
    )
    await update.message.reply_text(text, parse_mode="Markdown",
                                    reply_markup=make_main_menu(lang) if p else None)

async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE):
    print(f"[ERROR] {context.error}")

# ══════════════════════════════════════════════════════════════════════════════
# MAIN
# ══════════════════════════════════════════════════════════════════════════════

def main():
    init_db()

    token = os.environ.get("TELEGRAM_BOT_TOKEN")
    if not token:
        raise ValueError("TELEGRAM_BOT_TOKEN not set!")

    app = Application.builder().token(token).build()

    # Admin command
    app.add_handler(CommandHandler("admin",          cmd_admin))

    # Commands
    app.add_handler(CommandHandler("start",          start))
    app.add_handler(CommandHandler("profile",        cmd_profile))
    app.add_handler(CommandHandler("military",       cmd_military))
    app.add_handler(CommandHandler("shop",           cmd_shop))
    app.add_handler(CommandHandler("build_bank",     cmd_build_bank))
    app.add_handler(CommandHandler("build_factory",  cmd_build_factory))
    app.add_handler(CommandHandler("attack",         cmd_attack))
    app.add_handler(CommandHandler("alliance",       cmd_alliance))
    app.add_handler(CommandHandler("leaderboard",    cmd_leaderboard))
    app.add_handler(CommandHandler("help",           cmd_help))

    # Inline callbacks
    app.add_handler(CallbackQueryHandler(lang_callback,             pattern=r"^lang:"))
    app.add_handler(CallbackQueryHandler(cc_callback,               pattern=r"^cc:"))
    app.add_handler(CallbackQueryHandler(ct_callback,               pattern=r"^ct:"))
    app.add_handler(CallbackQueryHandler(do_attack_callback,        pattern=r"^do_attack:"))
    app.add_handler(CallbackQueryHandler(mil_branch_callback,       pattern=r"^mil_branch:"))
    app.add_handler(CallbackQueryHandler(mil_back_callback,         pattern=r"^mil_back:"))
    app.add_handler(CallbackQueryHandler(shop_cat_callback,         pattern=r"^sc:"))
    app.add_handler(CallbackQueryHandler(shop_item_callback,        pattern=r"^si:"))
    app.add_handler(CallbackQueryHandler(shop_buy_callback,         pattern=r"^sb:"))
    app.add_handler(CallbackQueryHandler(shop_back_callback,        pattern=r"^shop_back$"))
    app.add_handler(CallbackQueryHandler(shop_locked_callback,      pattern=r"^shop_locked$"))
    app.add_handler(CallbackQueryHandler(profile_btn_callback,      pattern=r"^profile_btn$"))
    app.add_handler(CallbackQueryHandler(do_build_bank_callback,    pattern=r"^do_build_bank$"))
    app.add_handler(CallbackQueryHandler(do_build_factory_callback, pattern=r"^do_build_factory$"))
    app.add_handler(CallbackQueryHandler(alliance_create_callback,  pattern=r"^alliance_create$"))
    app.add_handler(CallbackQueryHandler(alliance_join_callback_btn,pattern=r"^alliance_join$"))
    app.add_handler(CallbackQueryHandler(join_alliance_callback,    pattern=r"^join_alliance:"))
    app.add_handler(CallbackQueryHandler(alliance_cancel_callback,  pattern=r"^alliance_cancel$"))
    app.add_handler(CallbackQueryHandler(settings_lang_callback,    pattern=r"^settings_lang$"))

    # Admin callbacks
    app.add_handler(CallbackQueryHandler(adm_main_callback,           pattern=r"^adm:"))
    app.add_handler(CallbackQueryHandler(adm_player_callback,         pattern=r"^adm_p:"))
    app.add_handler(CallbackQueryHandler(adm_branch_callback,         pattern=r"^adm_br:"))
    app.add_handler(CallbackQueryHandler(adm_unit_callback,           pattern=r"^adm_unit:"))
    app.add_handler(CallbackQueryHandler(adm_country_change_callback, pattern=r"^adm_ch:"))
    app.add_handler(CallbackQueryHandler(adm_alliance_callback,       pattern=r"^adm_al:"))

    # Menu button text handler (must be last)
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, menu_handler))

    app.add_error_handler(error_handler)

    print("🌍 World Domination — bilingual EN/FA, button navigation active...")
    app.run_polling(drop_pending_updates=True)

if __name__ == "__main__":
    main()
