import logging
import os
import asyncio
from dotenv import load_dotenv
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, CallbackQueryHandler,
    ContextTypes, MessageHandler, filters
)
from database import Database

load_dotenv()
logging.basicConfig(level=logging.INFO)
TOKEN = os.getenv("BOT_TOKEN")
BOT_USERNAME = os.getenv("BOT_USERNAME")
OWNER_ID = int(os.getenv("OWNER_ID", "0"))
db = Database()

def is_admin(user_id, chat_admins):
    return any(a.user.id == user_id for a in chat_admins)

def get_required_channel():
    return os.getenv("REQUIRED_CHANNEL", "").strip()

async def check_subscription(bot, user_id):
    channel = get_required_channel()
    if not channel:
        return True
    try:
        member = await bot.get_chat_member(chat_id=channel, user_id=user_id)
        return member.status not in ["left", "kicked"]
    except Exception:
        return True

def owner_main_keyboard():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("📢 Majburiy kanal", callback_data="owner_channel")],
        [InlineKeyboardButton("❌ Yopish", callback_data="owner_close")]
    ])

def owner_channel_keyboard(has_channel):
    buttons = []
    if has_channel:
        buttons.append([InlineKeyboardButton("🗑 Kanalni o'chirish", callback_data="owner_del_channel")])
    buttons.append([InlineKeyboardButton("➕ Kanal qo'shish", callback_data="owner_add_channel")])
    buttons.append([InlineKeyboardButton("🔙 Orqaga", callback_data="owner_back")])
    return InlineKeyboardMarkup(buttons)

def build_game_text(chat_id):
    participants = db.get_participants(chat_id)
    scores = db.get_top(chat_id)
    score_map = {uid: cnt for uid, uname, name, cnt in scores}

    lines = ["🏆 <b>Musobaqa boshlandi!</b>\n"]
    lines.append("👇 Ishtirok etish uchun tugmani bosing\n\n📌 Guruhga qancha ko'p odam qo'shsang — shuncha yuqori o'rin!\n")

    if participants:
        lines.append(f"👥 <b>Qatnashuvchilar ({len(participants)}):</b>")
        for i, (uid, username, full_name) in enumerate(participants, 1):
            display = f"@{username}" if username else full_name
            count = score_map.get(uid, 0)
            if count > 0:
                lines.append(f"{i}. {display} — {count} ta")
            else:
                lines.append(f"{i}. {display}")
    else:
        lines.append("👥 <b>Hali hech kim qo'shilmagan</b>")

    return "\n".join(lines)

def game_keyboard(chat_id=None):
    url = f"https://t.me/{BOT_USERNAME}?start=join_{chat_id}" if chat_id else f"https://t.me/{BOT_USERNAME}?start=join"
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("✅ Ishtirok etish", url=url)]
    ])

async def update_game_message(ctx, chat_id):
    msg_id = db.get_game_message(chat_id)
    if not msg_id:
        return
    try:
        await ctx.bot.edit_message_text(
            chat_id=chat_id,
            message_id=msg_id,
            text=build_game_text(chat_id),
            reply_markup=game_keyboard(chat_id),
            parse_mode="HTML"
        )
    except Exception:
        pass

# ── /admin (faqat owner) ─────────────────────────
async def panel_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != OWNER_ID:
        return
    channel = get_required_channel()
    text = (
        "👑 <b>Owner Panel</b>\n\n"
        f"📢 Majburiy kanal: <b>{channel if channel else 'Yoq'}</b>"
    )
    await update.message.reply_text(text, reply_markup=owner_main_keyboard(), parse_mode="HTML")

# ── /start ───────────────────────────────────────
async def start_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    name = f"@{user.username}" if user.username else user.full_name

    # Majburiy kanal tekshiruvi
    channel = get_required_channel()
    if channel and not await check_subscription(ctx.bot, user.id):
        await update.message.reply_text(
            f"⚠️ Botdan foydalanish uchun avval kanalga obuna bo'ling:\n\n"
            f"👉 {channel}\n\n"
            "Obuna bo'lgach /start bosing.",
            parse_mode="HTML"
        )
        return

    # Agar guruhdan "Ishtirok etish" tugmasi bosilgan bo'lsa
    if ctx.args and ctx.args[0].startswith("join_"):
        try:
            chat_id = int(ctx.args[0].split("_")[1])
        except (IndexError, ValueError):
            chat_id = None

        if chat_id and db.get_game(chat_id):
            if db.is_participant(chat_id, user.id):
                await update.message.reply_text("✅ Siz allaqachon ishtirokchisiz!")
            else:
                db.add_participant(chat_id, user.id, user.username, user.full_name)
                await update.message.reply_text(
                    f"🎉 {name}, siz muvaffaqiyatli ishtirokchi bo'ldingiz!\n"
                    "Guruhga qaytib do'stlarni taklif qiling — qancha ko'p qo'shsang shuncha yuqori o'rin! 🚀"
                )
                await update_game_message(ctx, chat_id)
            return

    await update.message.reply_text(
        f"👋 Salom, {name}!\n\n"
        "🤖 <b>Men — Referral Bot!</b>\n\n"
        "Guruh adminlari /newgame buyrug'i bilan musobaqa boshlaydi.\n"
        "Ishtirokchilar ishtirok etadi va guruhga qancha odam qo'shsa — shuncha ball.\n\n"
        "📌 Admin uchun:\n"
        "/newgame — Musobaqa boshlash\n"
        "/endgame — Musobaqani tugatish",
        parse_mode="HTML"
    )

# ── /newgame ─────────────────────────────────────
async def newgame(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    chat = update.effective_chat
    user = update.effective_user
    if chat.type == "private":
        await update.message.reply_text("❌ Faqat guruhda ishlaydi.")
        return
    admins = await chat.get_administrators()
    if not is_admin(user.id, admins):
        await update.message.reply_text("❌ Faqat adminlar musobaqa boshlaydi.")
        return
    if db.get_game(chat.id):
        await update.message.reply_text("⚠️ Musobaqa allaqachon boshlangan!")
        return
    db.start_game(chat.id, user.id)
    msg = await update.message.reply_text(
        build_game_text(chat.id),
        reply_markup=game_keyboard(chat.id),
        parse_mode="HTML"
    )
    db.save_game_message(chat.id, msg.message_id)

# ── /endgame ─────────────────────────────────────
async def endgame(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    chat = update.effective_chat
    user = update.effective_user
    if chat.type == "private":
        await update.message.reply_text("❌ Faqat guruhda ishlaydi.")
        return
    admins = await chat.get_administrators()
    if not is_admin(user.id, admins):
        await update.message.reply_text("❌ Faqat adminlar musobaqani tugatadi.")
        return
    if not db.get_game(chat.id):
        await update.message.reply_text("⚠️ Hozir faol musobaqa yo'q.")
        return

    scores = db.get_top(chat.id)
    if scores:
        lines = ["🏁 <b>Musobaqa tugadi! Natijalar:</b>\n"]
        medals = ["🥇", "🥈", "🥉"]
        for i, (uid, username, name, count) in enumerate(scores):
            medal = medals[i] if i < 3 else f"{i+1}."
            display = f"@{username}" if username else name
            lines.append(f"{medal} {display} — <b>{count} ta</b>")
        result_text = "\n".join(lines)
    else:
        result_text = "🏁 <b>Musobaqa tugadi!</b>\nHech kim odam qo'shmadi."

    db.end_game(chat.id)
    await update.message.reply_text(result_text, parse_mode="HTML")

# ── CALLBACKS ────────────────────────────────────
async def button_handler(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    user = query.from_user
    chat = query.message.chat
    await query.answer()

    # ── OWNER PANEL ──
    if query.data.startswith("owner_") and user.id == OWNER_ID:
        channel = get_required_channel()

        if query.data == "owner_back":
            text = f"👑 <b>Owner Panel</b>\n\n📢 Majburiy kanal: <b>{channel if channel else 'Yoq'}</b>"
            await query.edit_message_text(text, reply_markup=owner_main_keyboard(), parse_mode="HTML")

        elif query.data == "owner_channel":
            text = (
                "📢 <b>Majburiy kanal sozlamalari</b>\n\n"
                "Hozirgi kanal: <b>{channel if channel else 'Yo'q'}</b>"
            )
            await query.edit_message_text(text, reply_markup=owner_channel_keyboard(bool(channel)), parse_mode="HTML")

        elif query.data == "owner_add_channel":
            ctx.user_data["waiting_channel"] = True
            await query.edit_message_text(
                "📢 Kanal username yoki ID yuboring:\n\n"
                "Masalan: <code>@mening_kanalim</code> yoki <code>-1001234567890</code>",
                parse_mode="HTML"
            )

        elif query.data == "owner_del_channel":
            env_path = ".env"
            if os.path.exists(env_path):
                with open(env_path, "r") as f:
                    lines = f.readlines()
                with open(env_path, "w") as f:
                    for line in lines:
                        if line.startswith("REQUIRED_CHANNEL"):
                            f.write("REQUIRED_CHANNEL=\n")
                        else:
                            f.write(line)
            os.environ["REQUIRED_CHANNEL"] = ""
            await query.edit_message_text(
                "✅ Majburiy kanal o'chirildi!",
                reply_markup=owner_channel_keyboard(False),
                parse_mode="HTML"
            )

        elif query.data == "owner_close":
            await query.message.delete()
        return

    # ── JOIN (eski callback — saqlab qolindi) ──
    if query.data == "join":
        if not db.get_game(chat.id):
            await query.answer("⚠️ Musobaqa tugagan.", show_alert=True)
            return
        if db.is_participant(chat.id, user.id):
            await query.answer("✅ Siz allaqachon ishtirokchisiz!", show_alert=True)
            return
        db.add_participant(chat.id, user.id, user.username, user.full_name)
        await update_game_message(ctx, chat.id)

# ── OWNER TEXT INPUT ─────────────────────────────
async def owner_text_handler(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if user.id != OWNER_ID:
        return
    if not ctx.user_data.get("waiting_channel"):
        return

    channel = update.message.text.strip()
    ctx.user_data["waiting_channel"] = False

    env_path = ".env"
    if os.path.exists(env_path):
        with open(env_path, "r") as f:
            lines = f.readlines()
        with open(env_path, "w") as f:
            found = False
            for line in lines:
                if line.startswith("REQUIRED_CHANNEL"):
                    f.write(f"REQUIRED_CHANNEL={channel}\n")
                    found = True
                else:
                    f.write(line)
            if not found:
                f.write(f"REQUIRED_CHANNEL={channel}\n")
    os.environ["REQUIRED_CHANNEL"] = channel

    await update.message.reply_text(
        f"✅ Majburiy kanal qo'shildi: <b>{channel}</b>\n\n"
        "/panel — panelga qaytish",
        parse_mode="HTML"
    )

# ── NEW MEMBER TRACKER ───────────────────────────
async def track_new_member(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    message = update.message
    chat = message.chat
    if not db.get_game(chat.id):
        return
    inviter = message.from_user
    if not inviter:
        return
    for new_member in message.new_chat_members:
        if new_member.id == inviter.id:
            continue
        if new_member.is_bot:
            continue
        if not db.is_participant(chat.id, inviter.id):
            continue
        db.increment_score(chat.id, inviter.id)
        await update_game_message(ctx, chat.id)

# ── MAIN ─────────────────────────────────────────
async def main():
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start_cmd))
    app.add_handler(CommandHandler("newgame", newgame))
    app.add_handler(CommandHandler("endgame", endgame))
    app.add_handler(CommandHandler("admin", panel_cmd))
    app.add_handler(CallbackQueryHandler(button_handler))
    app.add_handler(MessageHandler(filters.TEXT & filters.ChatType.PRIVATE & ~filters.COMMAND, owner_text_handler))
    app.add_handler(MessageHandler(filters.StatusUpdate.NEW_CHAT_MEMBERS, track_new_member))
    print("✅ Bot ishga tushdi!")
    async with app:
        await app.start()
        await app.updater.start_polling()
        await asyncio.Event().wait()

if __name__ == "__main__":
    asyncio.run(main())