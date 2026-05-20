#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# ====================================
#   Tatfollower Bot v2.0 - Advanced
#   @Tatfollowerbot
#   بوت تبادل المتابعين المتقدم
# ====================================

import logging
import json
import os
from datetime import datetime
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, User
from telegram.ext import (
    Application, CommandHandler, MessageHandler,
    CallbackQueryHandler, ContextTypes, filters, ConversationHandler
)

# ── الإعدادات ──
TOKEN = "8918094615:AAFRi7Uj5rF4GZXK5uUZHHEVB-nNrigisLI"
OWNER_INSTAGRAM = "q_lh1"
DB_FILE = "users.json"

# ── مراحل المحادثة ──
ASK_INSTAGRAM, ASK_CONFIRM = range(2)

logging.basicConfig(format="%(asctime)s - %(levelname)s - %(message)s", level=logging.INFO)
logger = logging.getLogger(__name__)

# ====================================
#   قاعدة البيانات (ملف JSON)
# ====================================
def load_db():
    """تحميل قاعدة البيانات"""
    if os.path.exists(DB_FILE):
        try:
            with open(DB_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except:
            return {"users": {}, "stats": {"total_follows": 0, "total_users": 0}}
    return {"users": {}, "stats": {"total_follows": 0, "total_users": 0}}

def save_db(db):
    """حفظ قاعدة البيانات"""
    try:
        with open(DB_FILE, "w", encoding="utf-8") as f:
            json.dump(db, f, ensure_ascii=False, indent=2)
    except Exception as e:
        logger.error(f"خطأ في حفظ قاعدة البيانات: {e}")

def get_user(db, user_id):
    """الحصول على بيانات المستخدم"""
    return db["users"].get(str(user_id))

def save_user(db, user_id, data):
    """حفظ بيانات المستخدم"""
    db["users"][str(user_id)] = data
    db["stats"]["total_users"] = len(db["users"])
    save_db(db)

# ====================================
#   /start
# ====================================
async def start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """الصفحة الرئيسية"""
    user = update.effective_user
    db = load_db()
    existing = get_user(db, user.id)

    welcome = (
        f"⚡ *أهلاً بك في Tatfollower!*\n\n"
        f"🔄 *بوت تبادل المتابعين على Instagram*\n\n"
        f"هنا تتعرف على مستخدمين آخرين وتتابعون بعضكم طوعاً!\n\n"
        f"━━━━━━━━━━━━━━━━━━━━━━\n"
        f"📊 *الإحصائيات:*\n"
        f"👥 المستخدمين: {db['stats']['total_users']}\n"
        f"━━━━━━━━━━━━━━━━━━━━━━\n\n"
        f"📋 *الأوامر:*\n"
        f"• /register — سجّل حسابك\n"
        f"• /browse — تصفح المستخدمين\n"
        f"• /profile — ملفك الشخصي\n"
        f"• /stats — الإحصائيات\n"
        f"• /help — المساعدة\n"
        f"━━━━━━━━━━━━━━━━━━━━━━\n\n"
        f"⚠️ *شرط الاستخدام:* متابعة @{OWNER_INSTAGRAM}"
    )

    keyboard = [[
        InlineKeyboardButton("📝 سجّل الآن", callback_data="register"),
        InlineKeyboardButton("👥 تصفح", callback_data="browse"),
    ]]
    if existing:
        keyboard = [[
            InlineKeyboardButton("👥 تصفح المستخدمين", callback_data="browse"),
            InlineKeyboardButton("👤 ملفي", callback_data="profile"),
        ],[
            InlineKeyboardButton("📊 الإحصائيات", callback_data="stats"),
            InlineKeyboardButton("📢 شارك البوت", switch_inline_query="Tatfollower"),
        ]]

    await update.message.reply_text(
        welcome,
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(keyboard),
        disable_web_page_preview=True
    )

# ====================================
#   التسجيل
# ====================================
async def register_start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """بداية التسجيل"""
    query = update.callback_query
    if query:
        await query.answer()
        msg = query.message
        user_id = query.from_user.id
    else:
        msg = update.message
        user_id = update.effective_user.id

    db = load_db()
    existing = get_user(db, user_id)
    
    if existing:
        await msg.reply_text(
            f"✅ *أنت مسجل مسبقاً!*\n\n"
            f"📷 حسابك: @{existing['instagram']}\n"
            f"📅 تاريخ التسجيل: {existing['joined']}\n\n"
            f"استخدم /browse لتصفح المستخدمين",
            parse_mode="Markdown"
        )
        return ConversationHandler.END

    keyboard = [[InlineKeyboardButton(f"📷 تابع @{OWNER_INSTAGRAM}", url=f"https://instagram.com/{OWNER_INSTAGRAM}")]]
    await msg.reply_text(
        f"📝 *التسجيل في Tatfollower*\n\n"
        f"⚠️ *الشرط:* متابعة @{OWNER_INSTAGRAM} على Instagram\n\n"
        f"👇 بعد المتابعة، أرسل معرف Instagram الخاص بك",
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )
    return ASK_INSTAGRAM

async def ask_instagram(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """طلب معرف Instagram"""
    handle = update.message.text.strip().replace("@", "").replace("https://instagram.com/", "").replace("https://www.instagram.com/", "")

    if len(handle) < 2 or " " in handle or any(c in handle for c in "/@"):
        await update.message.reply_text("❌ معرف غير صحيح\n\nأرسل المعرف فقط مثل: username")
        return ASK_INSTAGRAM

    ctx.user_data["instagram"] = handle

    keyboard = [[
        InlineKeyboardButton("✅ نعم، قمت بالمتابعة", callback_data="confirm_follow"),
        InlineKeyboardButton("❌ لم أتابع بعد", callback_data="not_followed"),
    ]]

    await update.message.reply_text(
        f"📷 *معرفك: @{handle}*\n\n"
        f"هل قمت بمتابعة @{OWNER_INSTAGRAM} على Instagram؟",
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )
    return ASK_CONFIRM

async def confirm_follow(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """تأكيد المتابعة والتسجيل"""
    query = update.callback_query
    await query.answer()
    user = update.effective_user
    db = load_db()

    if query.data == "not_followed":
        keyboard = [[InlineKeyboardButton(f"📷 تابع @{OWNER_INSTAGRAM}", url=f"https://instagram.com/{OWNER_INSTAGRAM}")]]
        await query.message.reply_text(
            f"⚠️ يجب متابعة @{OWNER_INSTAGRAM} أولاً!",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
        return ASK_CONFIRM

    handle = ctx.user_data.get("instagram", "")
    user_data = {
        "id": user.id,
        "name": user.full_name or "مستخدم",
        "username": user.username or "",
        "instagram": handle,
        "joined": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "following_count": 0,
        "followers_count": 0,
    }
    save_user(db, user.id, user_data)

    keyboard = [[
        InlineKeyboardButton("👥 تصفح المستخدمين", callback_data="browse"),
        InlineKeyboardButton("👤 ملفي", callback_data="profile"),
    ]]

    await query.message.reply_text(
        f"🎉 *تم التسجيل بنجاح!*\n\n"
        f"👤 الاسم: {user.full_name or 'مستخدم'}\n"
        f"📷 Instagram: @{handle}\n"
        f"📅 التاريخ: {datetime.now().strftime('%Y-%m-%d')}\n\n"
        f"ابدأ الآن بتصفح المستخدمين! 🚀",
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )
    return ConversationHandler.END

# ====================================
#   تصفح المستخدمين
# ====================================
async def browse(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """تصفح المستخدمين"""
    query = update.callback_query
    if query:
        await query.answer()
        msg = query.message
        sender_id = query.from_user.id
    else:
        msg = update.message
        sender_id = update.effective_user.id

    db = load_db()
    users = list(db["users"].values())
    users = [u for u in users if int(u["id"]) != sender_id]

    if not users:
        await msg.reply_text(
            "😕 لا يوجد مستخدمون مسجلون بعد!\n\n"
            f"شارك البوت مع أصدقائك: t.me/Tatfollowerbot 🚀"
        )
        return

    # عرض آخر 10 مستخدمين
    text = "👥 *المستخدمون المتاحون:*\n\n"
    text += "━━━━━━━━━━━━━━━━━━━\n"
    
    for i, u in enumerate(users[-10:], 1):
        text += (
            f"*{i}.* 👤 {u['name']}\n"
            f"   📷 @{u['instagram']}\n"
            f"   🔗 [تابعه](https://instagram.com/{u['instagram']})\n"
            f"━━━━━━━━━━━━━━━━━━━\n"
        )

    text += f"\n✅ بعد المتابعة، أخبر المستخدم ليتابعك!"

    keyboard = [[
        InlineKeyboardButton("🔄 تحديث", callback_data="browse"),
        InlineKeyboardButton("👤 ملفي", callback_data="profile"),
    ]]

    await msg.reply_text(
        text,
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(keyboard),
        disable_web_page_preview=True
    )

# ====================================
#   الملف الشخصي
# ====================================
async def profile(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """عرض الملف الشخصي"""
    query = update.callback_query
    if query:
        await query.answer()
        msg = query.message
        user_id = query.from_user.id
    else:
        msg = update.message
        user_id = update.effective_user.id

    db = load_db()
    u = get_user(db, user_id)

    if not u:
        await msg.reply_text("❌ لم تسجل بعد!\n\nاستخدم /register")
        return

    text = (
        f"👤 *ملفك الشخصي*\n\n"
        f"━━━━━━━━━━━━━━━━━━━\n"
        f"👤 الاسم: {u['name']}\n"
        f"📷 Instagram: @{u['instagram']}\n"
        f"🔗 instagram.com/{u['instagram']}\n"
        f"📅 التسجيل: {u['joined']}\n"
        f"━━━━━━━━━━━━━━━━━━━\n"
    )

    keyboard = [[
        InlineKeyboardButton("👥 تصفح", callback_data="browse"),
        InlineKeyboardButton("📊 الإحصائيات", callback_data="stats"),
    ]]

    await msg.reply_text(
        text,
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(keyboard),
        disable_web_page_preview=True
    )

# ====================================
#   /stats — الإحصائيات
# ====================================
async def stats(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """عرض الإحصائيات"""
    query = update.callback_query
    if query:
        await query.answer()
        msg = query.message
    else:
        msg = update.message

    db = load_db()
    total = len(db["users"])

    text = (
        f"📊 *إحصائيات البوت*\n\n"
        f"━━━━━━━━━━━━━━━━━━━\n"
        f"👥 إجمالي المستخدمين: *{total}*\n"
        f"🤖 البوت: @Tatfollowerbot\n"
        f"━━━━━━━━━━━━━━━━━━━\n\n"
        f"🚀 شارك البوت مع أصدقائك!"
    )

    keyboard = [[
        InlineKeyboardButton("📢 شارك البوت", switch_inline_query="Tatfollower"),
        InlineKeyboardButton("👥 تصفح", callback_data="browse"),
    ]]

    await msg.reply_text(
        text,
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

# ====================================
#   /help
# ====================================
async def help_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """المساعدة"""
    await update.message.reply_text(
        "📖 *المساعدة*\n\n"
        "━━━━━━━━━━━━━━━━━━━\n"
        "❓ *كيف يعمل؟*\n\n"
        "1️⃣ سجّل وأدخل معرف Instagram الخاص بك\n"
        "2️⃣ تصفح المستخدمين الآخرين\n"
        "3️⃣ تابعهم على Instagram\n"
        "4️⃣ هم سيتابعونك في المقابل!\n\n"
        "━━━━━━━━━━━━━━━━━━━\n"
        "📋 *الأوامر:*\n"
        "/start — الرئيسية\n"
        "/register — التسجيل\n"
        "/browse — المستخدمون\n"
        "/profile — ملفي\n"
        "/stats — الإحصائيات\n"
        "/help — المساعدة\n"
        "/admin — لوحة التحكم\n"
        "━━━━━━━━━━━━━━━━━━━",
        parse_mode="Markdown"
    )

# ====================================
#   /admin — لوحة التحكم
# ====================================
async def admin(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """لوحة تحكم المالك"""
    db = load_db()
    u = get_user(db, update.effective_user.id)

    if not u or u.get("instagram") != OWNER_INSTAGRAM:
        await update.message.reply_text("❌ هذا الأمر للمالك فقط!")
        return

    total = len(db["users"])
    recent = list(db["users"].values())[-5:]
    recent_text = "\n".join([
        f"• {u['name']} | @{u['instagram']} | {u['joined']}"
        for u in recent
    ]) or "—"

    text = (
        f"👑 *لوحة تحكم المالك*\n\n"
        f"━━━━━━━━━━━━━━━━━━━\n"
        f"📊 إجمالي المستخدمين: *{total}*\n\n"
        f"👥 *آخر المسجلين:*\n{recent_text}\n"
        f"━━━━━━━━━━━━━━━━━━━"
    )

    await update.message.reply_text(
        text,
        parse_mode="Markdown"
    )

# ====================================
#   Callbacks
# ====================================
async def button_handler(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """معالج الأزرار"""
    query = update.callback_query
    data = query.data

    if data == "browse":
        await browse(update, ctx)
    elif data == "profile":
        await profile(update, ctx)
    elif data == "stats":
        await stats(update, ctx)
    elif data == "register":
        await register_start(update, ctx)

# ====================================
#   تشغيل البوت
# ====================================
def main():
    """تشغيل البوت"""
    app = Application.builder().token(TOKEN).build()

    # ConversationHandler للتسجيل
    conv = ConversationHandler(
        entry_points=[
            CommandHandler("register", register_start),
            CallbackQueryHandler(register_start, pattern="^register$"),
        ],
        states={
            ASK_INSTAGRAM: [MessageHandler(filters.TEXT & ~filters.COMMAND, ask_instagram)],
            ASK_CONFIRM: [CallbackQueryHandler(confirm_follow, pattern="^(confirm_follow|not_followed)$")],
        },
        fallbacks=[CommandHandler("start", start)],
    )

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("browse", browse))
    app.add_handler(CommandHandler("profile", profile))
    app.add_handler(CommandHandler("stats", stats))
    app.add_handler(CommandHandler("help", help_cmd))
    app.add_handler(CommandHandler("admin", admin))
    app.add_handler(conv)
    app.add_handler(CallbackQueryHandler(button_handler))

    print("=" * 40)
    print("✅ البوت يعمل الآن!")
    print("🤖 @Tatfollowerbot")
    print("=" * 40)
    
    app.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == "__main__":
    main()
