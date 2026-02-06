import os
from dotenv import load_dotenv
from openai import OpenAI
from pyexpat.errors import messages

from bot.schemas.lead import Lead
load_dotenv() # loads .env even if this module is imported before bot.py runs

def parse_lead_ai(text: str) -> Lead:
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY is missing in .env")

    client = OpenAI(api_key=api_key)
    system_prompt = (
        "Extract a structured lead from the message.\n\n"
        "Rules:\n"
        "- type: 'sales' or 'support'\n"
        "- service: one of ['website','telegram_bot','parser','mobile_app'] or null\n"
        "- budget: integer or null\n"
        "- deadline: ALWAYS extract if user mentions any time reference.\n"
        "  This includes relative deadlines like 'in 3 weeks', 'next month', 'ASAP'.\n"
        "  Keep the original wording.\n"
        "- contact: string or null\n\n"
        "Return ONLY valid JSON with these fields:\n"
        "{\n"
        "  \"text\": string,\n"
        "  \"type\": string,\n"
        "  \"service\": string | null,\n"
        "  \"budget\": number | null,\n"
        "  \"deadline\": string | null,\n"
        "  \"contact\": string | null\n"
        "}\n"
        "No explanations. No markdown."
    )

    completion = client.chat.completions.create(
        model="gpt-4.1-mini",
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": text},
        ],
        response_format={"type": "json_object"},
        temperature=0,
    )
    json_str = completion.choices[0].message.content
    return Lead.model_validate_json(json_str)
