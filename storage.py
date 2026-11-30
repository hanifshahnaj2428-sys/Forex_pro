import json
import os

DATA_FILE = "trade_data.json"

DEFAULT_PAIRS = {
    "XAU/USD": {"name": "Gold Spot", "pdh": 2662.50, "pdl": 2628.00, "current": 2658.40, "active": True},
    "EUR/USD": {"name": "Euro / US Dollar", "pdh": 1.05980, "pdl": 1.05120, "current": 1.05540, "active": True},
    "USD/JPY": {"name": "US Dollar / Yen", "pdh": 152.450, "pdl": 150.820, "current": 151.010, "active": True},
    "ETH/USD": {"name": "Ethereum Spot", "pdh": 3720.00, "pdl": 3540.00, "current": 3655.00, "active": True},
    "GBP/USD": {"name": "British Pound / USD", "pdh": 1.27600, "pdl": 1.26400, "current": 1.27120, "active": True},
}

DEFAULT_DATA = {
    "balance": 1000.0,
    "risk_pct": 1.0,
    "pairs": DEFAULT_PAIRS,
    "news_alerts": [],
}


def load_data() -> dict:
    if not os.path.exists(DATA_FILE):
        save_data(DEFAULT_DATA)
        return json.loads(json.dumps(DEFAULT_DATA))
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        merged = json.loads(json.dumps(DEFAULT_DATA))
        merged["balance"] = float(data.get("balance", merged["balance"]))
        merged["risk_pct"] = float(data.get("risk_pct", merged["risk_pct"]))
        merged["news_alerts"] = data.get("news_alerts", [])
        for pair, cfg in data.get("pairs", {}).items():
            if pair in merged["pairs"]:
                merged["pairs"][pair].update(cfg)
        return merged
    except Exception:
        return json.loads(json.dumps(DEFAULT_DATA))


def save_data(data: dict) -> None:
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
