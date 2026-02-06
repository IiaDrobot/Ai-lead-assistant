import re
from typing import Optional
from bot.services.ai_parser import parse_lead_ai
from bot.schemas.lead import Lead
import json

with open("settings.json", "r", encoding="utf-8") as f:
     SETTINGS = json.load(f)
SERVICE_KEYWORDS = SETTINGS["services"]

def extract_budget(text: str) -> Optional[int]:
    text = text.lower()

 # ищем просто ЛЮБОЕ число >= 2 цифр рядом со словами budget или валютами
    match = re.search(
r"(budget\s*)?(\d{2,6})\s*(usd|\$|eur|€)?",
        text
    )

    if not match:
        return None

    try:
        return int(match.group(2))
    except ValueError:
        return None


def extract_deadline(text: str) -> Optional[str]:
    t = text.lower()

    # 1) by / until / before
    m = re.search(r"\b(by|until|before)\b\s+([a-z0-9 ]{3,30})", t)
    if m:
        return m.group(2).strip()

    # 2) in / within X days|weeks|months
    m = re.search(
        r"\b(in|within)\b\s+(\d+)\s+(day|days|week|weeks|month|months)\b",
        t,
    )
    if m:
        return f"{m.group(1)} {m.group(2)} {m.group(3)}"

    # 3) next Friday / next week / next month
    m = re.search(
        r"\bnext\b\s+(week|month|monday|tuesday|wednesday|thursday|friday|saturday|sunday)\b",
        t,
    )
    if m:
        return f"next {m.group(1)}"

    # 4) ASAP / urgent
    if "asap" in t or "urgent" in t:
        return "asap"

    return None



def detect_service(text: str) -> Optional[str]:
     t = (text or "").lower()
    # for service_name, keywords in SERVICE_KEYWORDS.items():
     #    for k in keywords:
      #       if k.lower() in t:
       #          return service_name
        #     return None
#website / landing

     if any (k in t for k in ["website", "site", "landing","landing page", "web page",
                             "webpage"]):
         return "website"

#telegram bot

     if any (k in t for k in ["telegram bot", "tg bot", "bot"]):
         return "telegram_bot"

#parser / scraper

     if any (k in t for k in ["scraper", "parser", "parsing"]):
         return "parser"

#mobile app

     if any (k in t for k in ["mobile app", "app", "ios", "android"]):
         return "mobile_app"

     return None


def detect_type(text: str) -> str:
     t = text.lower()

     if any(w in t for w in ["error", "issue", "problem", "bug", "not working", "broken"]):
          return "support"

     return "sales"

def extract_contact(text: str) -> Optional[str]:
    # Telegram username like @client
    m = re.search(r"@\w{3,}", text)
    if m:
        return m.group(0)
    # email
    m = re.search(r"[A-Za-z0-9 ]+@[A-Za-z0-9.%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", text)
    if m:
        return m.group(0)
    return None

def parse_lead(text: str) -> Lead:
    try:
        # AI-first parsing
        return parse_lead_ai(text)
    except Exception as e:
        # fallback to rule-based parsing if AI fails
        return Lead(
            text=text,
            type=detect_type(text),
            service=detect_service(text),
            budget=extract_budget(text),
            deadline=extract_deadline(text),
            contact=extract_contact(text),
        )

