import json
import uuid
from pathlib import Path
from datetime import datetime
 
STORAGE_FILE = Path("data/receipts.json")

def check_storage_exists():
    STORAGE_FILE.parent.mkdir(parents=True, exist_ok=True)
    if not STORAGE_FILE.exists():
        STORAGE_FILE.write_text(json.dumps([]))

def load_all_receipts()->list[dict]:
    check_storage_exists()
    return json.loads(STORAGE_FILE.read_text())

def save_all_receipts(receipts: list[dict]) -> None:
    """Write the full receipts list to disk."""
    STORAGE_FILE.write_text(json.dumps(receipts))

def save_receipt(receipt: dict) -> dict:
    """
    Persist a parsed receipt. Adds a unique id and saved_at timestamp.
 
    Args:
        receipt: dict returned by parser.parse_receipt()
 
    Returns:
        The same receipt with 'id' and 'saved_at' fields added.
    """
    receipts = load_all_receipts()
 
    receipt = receipt.copy()
    receipt["id"] = str(uuid.uuid4())
    receipt["saved_at"] = datetime.now().isoformat()
 
    receipts.append(receipt)
    save_all_receipts(receipts)
    return receipt

def get_all_receipts() -> list[dict]:
    """Return all saved receipts, newest first."""
    receipts = load_all_receipts()
    return sorted(receipts, key=lambda r: r.get("date", ""), reverse=True)

def delete_receipt(receipt_id: str) -> bool:
    """
    Delete a receipt by id.
 
    Returns:
        True if deleted, False if not found.
    """
    receipts = load_all_receipts()
    filtered = [r for r in receipts if r.get("id") != receipt_id]
 
    if len(filtered) == len(receipts):
        return False
 
    save_all_receipts(filtered)
    return True

def clear_all_receipts() -> None:
    """Wipe all receipts — useful for testing."""
    save_all_receipts([])

#ANALYTICS

def get_receipts_by_month(year: int, month: int) -> list[dict]:
    """Return all receipts for a given month."""
    receipts = []
    
    for receipt in load_all_receipts():
        try:
            receipt_date = datetime.strptime(receipt.get("date", ""), "%d-%m-%Y")
            if receipt_date.year == year and receipt_date.month == month:
                receipts.append(receipt)
        except (ValueError, TypeError):
            continue
    return receipts

def get_total_by_category() -> dict[str, float]:
    """Return total spending grouped by category."""
    totals= {}
    for r in load_all_receipts():
        category = r.get("category")
        total = r.get("total")
        totals[category] = round(totals.get(category, 0.0) + total, 2)
    return dict(sorted(totals.items(), key=lambda x: x[1], reverse=True))

def get_monthly_spend() -> dict[str, float]:

    monthly_spend={}
    for r in load_all_receipts():
        month = r.get("date","")[3:]
        total = r.get("total",0)

        monthly_spend[month] = round(monthly_spend.get(month,0.0)+total,2)
    return dict(sorted(monthly_spend.items(), key=lambda x: x[1], reverse=True))

def get_summary_stats() -> dict:
    """Return high-level stats for the dashboard header."""
    receipts = load_all_receipts()
    totals = [r.get("total") or 0.0 for r in receipts]
 
    return {
        "total_receipts": len(receipts),
        "total_spent": round(sum(totals), 2),
        "average_receipt": round(sum(totals) / len(totals), 2) if totals else 0.0,
        "largest_receipt": max(totals) if totals else 0.0,
    }
 



if __name__ == "__main__":
    dummy = {
        "merchant": "Test Store",
        "date": datetime.today().strftime("%Y-%m-%d"),
        "total": 29.99,
        "currency": "EUR",
        "items": [{"name": "Item A", "price": 10.00}, {"name": "Item B", "price": 19.99}],
        "category": "Groceries",
    }
 
    saved = save_receipt(dummy)
    print("Saved:", json.dumps(saved, indent=2))
    print("\nAll receipts:", len(get_all_receipts()))
    print("By category:", get_total_by_category())
    print("Monthly totals:", get_monthly_spend())
    print("Summary:", get_summary_stats())
