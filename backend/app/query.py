import os
import json
import httpx
from dotenv import load_dotenv
from decimal import Decimal
from .schemas import QueryRequest, QueryResponse, Transaction
from .calc import summarise, above, matching

# Load environment variables from .env file
load_dotenv()
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "")

SYSTEM_PROMPT = """You are a strict financial query translator. 
Translate the user's question into a structured JSON command. 
DO NOT calculate anything. DO NOT hallucinate data.
Choose exactly ONE of these operations:
1. "summarise": Returns total in, total out, counts, largest in/out. Parameters: {}
2. "above": Returns transactions above a certain amount. Parameters: {"amount": number}
3. "matching": Returns transactions where description matches a keyword. Parameters: {"keyword": "string"}\n   Use ONE short, common word for the keyword (e.g. "airtime", "transfer", "data", "pos", "atm", "salary", "fee", "electricity"). Related wording such as recharge or top-up is handled for you.

Respond ONLY with a valid JSON object matching this exact schema:
{"operation": "string", "parameters": {}}
"""

def naira(x) -> str:
    return f"\u20a6{Decimal(str(x)):,.2f}"


# Words people use vs. words banks print. Asking about "airtime" must also find "Mobile Recharge".
SYNONYMS = {
    "airtime": ["airtime", "recharge", "top up", "top-up", "topup", "vtu"],
    "data": ["data", "bundle"],
    "transfer": ["transfer", "trf", "nip", "neft"],
    "pos": ["pos", "point of sale"],
    "atm": ["atm", "cash withdrawal"],
    "salary": ["salary", "payroll", "wages"],
    "fee": ["fee", "charge", "commission", "levy", "vat", "stamp duty", "sms alert"],
    "electricity": ["electricity", "nepa", "disco", "prepaid meter"],
    "ussd": ["ussd"],
}


def expand_keyword(keyword: str) -> list[str]:
    """'airtime' -> ['airtime', 'recharge', ...]. Unknown words stay as they are."""
    k = keyword.lower().strip()
    for group in SYNONYMS.values():
        if k in group:
            return group
    return [k] if k else []


def match_any(transactions, keyword: str):
    terms = expand_keyword(keyword)
    return [t for t in transactions if any(term in t.description.lower() for term in terms)]


def rule_based_command(question: str) -> dict:
    """Offline fallback (no API key / no internet). Covers the common questions only."""
    import re
    s = question.lower()
    m = re.search(r"(?:above|over|more than|greater than)\s*\u20a6?\s*([\d,]+(?:\.\d+)?)", s)
    if m:
        return {"operation": "above", "parameters": {"amount": m.group(1).replace(",", "")}}
    for canonical, words in SYNONYMS.items():
        if any(w in s for w in words):
            return {"operation": "matching", "parameters": {"keyword": canonical}}
    return {"operation": "summarise", "parameters": {}}


async def get_llm_command(question: str) -> dict:
    if not OPENROUTER_API_KEY or OPENROUTER_API_KEY == "your_key_here":
        return rule_based_command(question)
    try:
        return await _call_llm(question)
    except Exception:
        return rule_based_command(question)  # never leave the user with an error for a simple question


async def _call_llm(question: str) -> dict:
    """Calls OpenRouter to translate a question into a structured command."""
    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "Content-Type": "application/json",
        "HTTP-Referer": "http://localhost:8000",  # Required by OpenRouter for free models
        "X-Title": "AccessPath"                    # Required by OpenRouter for free models
    }
    
    payload = {
        "model": "openrouter/auto", 
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": question}
        ],
        "response_format": {"type": "json_object"}
    }
    
    async with httpx.AsyncClient() as client:
        response = await client.post(
            "https://openrouter.ai/api/v1/chat/completions", 
            headers=headers, 
            json=payload,
            timeout=15.0
        )
        
        # Specific error handling to catch exactly what OpenRouter is complaining about
        if response.status_code == 401:
            raise ValueError("Invalid OpenRouter API Key. Please check your .env file.")
        elif response.status_code == 404:
            raise ValueError(f"Model not found or unavailable. OpenRouter returned 404. Model requested: {payload['model']}")
        
        response.raise_for_status()
        data = response.json()
        content = data["choices"][0]["message"]["content"]
        
        try:
            parsed = json.loads(content)
            if "operation" not in parsed or "parameters" not in parsed:
                raise ValueError("Missing operation or parameters in LLM response")
            return parsed
        except Exception as e:
            raise ValueError(f"LLM returned invalid JSON: {content}")

def execute_command(command: dict, transactions: list[Transaction]) -> dict:
    """Executes the LLM's command using deterministic Python code."""
    op = command["operation"].lower()
    params = command["parameters"]
    
    if op == "summarise":
        result = summarise(transactions)
        return {"status": "success", "data": result.model_dump()}
    elif op == "above":
        # Convert to string first to avoid float precision issues, then to Decimal
        amount_str = str(params.get("amount", 0))
        amount = Decimal(amount_str)
        result = above(transactions, amount)
        return {"status": "success", "data": [tx.model_dump() for tx in result]}
    elif op == "matching":
        keyword = str(params.get("keyword", "")).lower()
        result = match_any(transactions, keyword)
        return {"status": "success", "data": [tx.model_dump() for tx in result]}
    else:
        return {"status": "error", "message": f"Unknown operation: {op}"}