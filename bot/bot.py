import os
import csv
from pathlib import Path

from dotenv import load_dotenv
from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters, CallbackContext,
)

from bot.storage.db import init_db, save_lead, get_last_leads, get_all_leads
from bot.schemas.lead import Lead
from bot.services.parser import parse_lead
from bot.services.scoring import score_lead, lead_summary


load_dotenv()
TOKEN = os.getenv("BOT_TOKEN")
LEADS_CHANNEL = os.getenv("LEADS_CHANNEL")
#LEADS_CHANNEL_ID = int(LEADS_CHANNEL) if LEADS_CHANNEL else None
OWNER_CHAT_ID = int(os.getenv("OWNER_CHAT_ID", "0").strip())

def is_owner(update: Update) -> bool:
    return bool(update.effective_user) and update.effective_user.id == OWNER_CHAT_ID

# ---------- COMMANDS ----------
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(
        "Hi! Send me a client request and I will save it as a structured lead ✅\n\n"
        "Commands:\n"
        "/leads - show last leads\n"
        "/hot - show hot leads only\n"
        "/export_csv - export leads to CSV"
    )

async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message or not update.message.text:
        return
    #Process leads only in private chat with the bot
    if update.effective_chat.type != "private":
        return
    text = update.message.text or ""
    "we only accept application from private chat"
    if update.effective_chat.type != "private":
        return
    t = text.lower()
    keywords = ["budget", "deadline", "contact","eur","$","usd","€"]
    if not any(k in t for k in keywords):
        await update.message.reply_text(
            "Send lead like:\n"
            "Need wesite. Budget 5000. Deadline in 10 day. Contact @client"
        )
        return
    chat_id = update.message.chat_id
    print("MY CHAT ID:", update.message.chat_id)

    # 1) Parse user message into Lead
    lead = parse_lead(text)


    # 2) Score + summary (rule-based, deterministic)
    lead.score = score_lead(lead)          # "hot" / "warm" / "cold"
    lead.summary = lead_summary(lead)

    # 3) Save as JSON
    save_lead(chat_id, lead.model_dump_json())
    #LEADS_CHANNEL = os.getenv("LEADS_CHANNEL")


    if lead.score == "hot" and LEADS_CHANNEL:
        await context.bot.send_message(
            chat_id=(LEADS_CHANNEL),
            text=(
                "🔥 New HOT lead\n\n"
                f"Service: {lead.service or 'not detected'}\n"
                f"Budget: {lead.budget or 'not specified'}\n"
                f"Deadline: {lead.deadline or 'not specified'}\n"
                f"Contact: {lead.contact or 'not specified'}\n"
            ),
        )
    #if LEADS_CHANNEL:
    #   await context.bot.send_message(
    #      chat_id=(LEADS_CHANNEL),
     #     text=(
      #        "🔥 New HOT lead\n\n"
       #       f"Service: {lead.service or 'not detected'}\n"
        #      f"Budget: {lead.budget or 'not specified'}\n"
         #     f"Deadline: {lead.deadline or 'not specified'}\n"
          #    f"Contact: {lead.contact or 'not specified'}\n"

          #  )
       # )

    # 4) Reply to user
    await update.message.reply_text(
        "Lead saved successfully ✅\n\n"
        f"Type: {lead.type}\n"
        f"Service: {lead.service or 'not detected'}\n"
        f"Budget: {lead.budget or 'not specified'}\n"
        f"Deadline: {lead.deadline or 'not specified'}\n"
        f"Contact: {lead.contact or 'not specified'}\n\n"
        f"Score: {lead.score}\n"
        f"Summary: {lead.summary}"
    )


async def leads_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_owner(update):
        await update.message.reply_text("Access denied")
        return
    rows = get_last_leads(limit=5)

    if not rows:
        await update.message.reply_text("No leads yet.")
        return

    messages = []

    for lead_id, raw, created_at in rows:
        try:
            lead = Lead.model_validate_json(raw)
        except Exception:
            lead = Lead(text=raw)

        messages.append(
            f"#{lead_id} ({created_at})\n"
            f"Type: {getattr(lead, 'type', 'unknown')}\n"
            f"Service: {getattr(lead, 'service', None) or 'not detected'}\n"
            f"Budget: {getattr(lead, 'budget', None) or 'not specified'}\n"
            f"Deadline: {getattr(lead, 'deadline', None) or 'not specified'}\n"
            f"Score: {getattr(lead, 'score', None) or 'N/A'}"
        )

    await update.message.reply_text("\n\n".join(messages))


async def hot_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_owner(update):
        await update.message.reply_text("Access denied")
        return
    rows = get_all_leads(limit=200)
    hot_messages = []

    for lead_id, raw, created_at in rows:
        try:
            lead = Lead.model_validate_json(raw)
        except Exception:
            continue

        if lead.score != "hot":
            continue

        hot_messages.append(
            f"🔥 #{lead_id} ({created_at})\n"
            f"Service: {lead.service or 'not detected'}\n"
            f"Budget: {lead.budget or 'not specified'}\n"
            f"Deadline: {lead.deadline or 'not specified'}\n"
            f"Contact: {lead.contact or 'not specified'}\n"
            f"Summary: {lead.summary or ''}"
        )

    if not hot_messages:
        await update.message.reply_text("No hot leads yet 🔥")
        return

    await update.message.reply_text("\n\n".join(hot_messages[:10]))


async def export_csv_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_owner(update):
        await update.message.reply_text("Access denied")
        return
    rows = get_all_leads(limit=500)

    if not rows:
        await update.message.reply_text("No leads to export.")
        return

    export_path = Path("leads_export.csv")

    with export_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, delimiter=";")
        writer.writerow([
            "id",
            "created_at",
            "type",
            "service",
            "budget",
            "deadline",
            "contact",
            "score",
            "summary",
            "raw_text",
        ])

        for lead_id, raw, created_at in rows:
            try:
                lead = Lead.model_validate_json(raw)
                writer.writerow([
                    lead_id,
                    created_at,
                    lead.type,
                    lead.service,
                    lead.budget,
                    lead.deadline,
                    lead.contact,
                    lead.score,
                    lead.summary,
                    lead.text,
                ])
            except Exception:
                writer.writerow([
                    lead_id,
                    created_at,
                    "unknown",
                    "",
                    "",
                    "",
                    "",
                    "",
                    "",
                    raw,
                ])

    await update.message.reply_document(
        document=export_path.open("rb"),
        filename="leads.csv",
    )

    export_path.unlink(missing_ok=True)


# ---------- APP ----------

def main() -> None:
    if not TOKEN:
        raise RuntimeError("BOT_TOKEN is missing in .env")

    init_db()

    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("leads", leads_cmd))
    app.add_handler(CommandHandler("hot", hot_cmd))
    app.add_handler(CommandHandler("export_csv", export_csv_cmd))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))

    print("Bot is running...")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
