from google import genai
from google.genai import types
from dotenv import load_dotenv
import os
from pathlib import Path
import json
import datetime

load_dotenv()


MODEL_NAME = "gemini-2.5-flash"
CATEGORIES = [ "Groceries", "Dining", "Transport", "Utilities", "Healthcare", "Shopping", "Entertainment", "Other"]

PROMPT = f"""
    You are a receipt parser. Extract the following fields from this receipt image and return ONLY valid JSON.
    
    Fields:
    - merchant (string): store or restaurant name
    - date (string): in DD-MM-YYYY format, or null if not found
    - total (float): final total amount paid, or null if not found
    - currency (string): currency code e.g. EUR, USD, GBP
    - items (list of objects): each with "name" (string) and "price" (float)
    - category (string): one of {CATEGORIES}
    
    Rules:
    - Return ONLY the JSON object, no explanation, no markdown, no backticks
    - If a field cannot be determined, use null
    - For items, extract as many line items as visible
    - Pick the most fitting category based on the merchant and items
"""

def get_client() ->genai.Client:
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
    if GEMINI_API_KEY:
        return genai.Client(api_key=GEMINI_API_KEY)   
    else:
        raise EnvironmentError("GEMINI_API_KEY not found in .env file")
    
def load_image_from_bytes(image_bytes: bytes, mime_type: str="image/jpeg") -> types.Part:
    return types.Part.from_bytes(
        mime_type=mime_type,
        data=image_bytes
    )

def load_image_from_path(image_path: str) -> types.Part:
    """Load an image file from disk and return a Gemini-compatible part."""
    path = Path(image_path)
    if not path.exists():
        raise FileNotFoundError(f"Image not found: {image_path}")
 
    suffix_to_mime = {
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".png": "image/png",
        ".webp": "image/webp",
    }
    mime_type = suffix_to_mime.get(path.suffix.lower(), "image/jpeg")
    image_data = path.read_bytes()
 
    return types.Part.from_bytes(mime_type=mime_type, data=image_data)


# PARSERS
def parse_receipt(image_part: types.Part) -> dict:
    """
    Send an image to Gemini and return structured receipt data.
 
    Args:
        image_part: dict with keys 'mime_type' and 'data'
 
    Returns:
        dict with keys: merchant, date, total, currency, items, category
    """
    client = get_client()
 
    response = client.models.generate_content(model=MODEL_NAME, contents=[image_part,PROMPT])
 
    if response.text is None:
        raise ValueError("Gemini returned empty response")
    raw = response.text.strip()
    return parse_json_response(raw)

def parse_json_response(raw: str) -> dict:
    """Clean and parse the raw JSON string returned by Gemini."""
    # Strip accidental markdown code fences
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
    raw = raw.strip()
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as e:
        raise ValueError(f"Gemini returned invalid JSON: {e}\n\nRaw response:\n{raw}")
 
    return validate_and_clean(data)

def validate_and_clean(data: dict) -> dict:
    """Ensure all expected fields exist and have correct types."""
    cleaned = {
        "merchant": str(data.get("merchant") or "Unknown"),
        "date": parse_date(data.get("date")),
        "total": parse_amount(data.get("total")),
        "currency": str(data.get("currency") or "USD").upper(),
        "items": parse_items(data.get("items")),
        "category": parse_category(data.get("category")),
    }
    return cleaned

def parse_date(date) -> str:
    """Return a valid YYYY-MM-DD string or today's date as fallback."""
    if not date:
        return datetime.datetime.today().strftime("%d-%m-%Y")
    try:
        return datetime.datetime.strptime(str(date), "%d-%m-%Y").strftime("%d-%m-%Y")
    except ValueError:
        return datetime.datetime.today().strftime("%d-%m-%Y")
    
def parse_amount(total)->float:
    try:
        return round(float(total),2)
    except (ValueError,TypeError):
        return 0.00
    
def parse_items(items)-> list[dict]:
    if not isinstance(items,list):
        return []
    parsed_items = []
    for item in items:
        if isinstance(item,dict) and "name" in item:
            parsed_items.append(
                {
                    "name":item.get("name"),
                    "price":item.get("price")
                }
            )
    return parsed_items


def parse_category(category) -> str:
    """Return a valid category or fall back to 'Other'."""
    if isinstance(category, str) and category in CATEGORIES:
        return category
    return "Other"

if __name__=="__main__":
    image_part = load_image_from_path(r"C:\Users\JAHNAVI\Downloads\restaurant_bill.jpg")
    receipt_data = parse_receipt(image_part)
    print(json.dumps(receipt_data, indent=2))