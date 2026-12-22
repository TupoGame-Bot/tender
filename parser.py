import json, os, re, time
from datetime import datetime
import requests
from bs4 import BeautifulSoup

TELEGRAM_TOKEN = os.environ.get("9108284031:AAHLr462Hm1TyZGujUzyctaTOLtJW4_Gw3k")
CHAT_ID = os.environ.get("9074038100")
URL = "https://zakupki.gov.kg"
SEEN_FILE, LOTS_FILE = "seen_lots.json", "lots.json"

MAX_PRICE = 100000
REGIONS = ["ош", "кара-суу", "узген", "ноокат", "араван", "алай", "чон-алай", "кара-кулжа"]
NICHES = {
    "Стройматериалы": ["строй", "ремонт", "краск", "цемент", "труб", "кабел", "электро", "сантех"],
    "Канцтовары": ["канц", "бумаг", "картридж", "ручк", "тетрад", "папк"],
    "Электроника": ["принтер", "компьютер", "ноутбук", "монитор", "техник", "сервер", "сканер"]
}

def load_json(f, default):
    return json.load(open(f, encoding="utf-8")) if os.path.exists(f) else default

def save_json(f, data):
    json.dump(data, open(f, "w", encoding="utf-8"), ensure_ascii=False, indent=2)

def check_tenders():
    seen = set(load_json(SEEN_FILE, []))
    lots = load_json(LOTS_FILE, [])
    resp = requests.get(URL, headers={"User-Agent": "Mozilla/5.0"}, timeout=25)
    soup = BeautifulSoup(resp.text, "html.parser")

    for row in soup.select("tbody tr"):
        cols = [td.get_text(" ", strip=True) for td in row.find_all("td")]
        if len(cols) < 7 or not cols[0].isdigit() or cols[0] in seen:
            continue

        lot_id, org, title, price_raw, deadline = cols[0], cols[1], cols[3], cols[5], cols[7]
        price = float(re.sub(r"[^\d.]", "", price_raw.replace(",", ".")) or 0)
        text = f"{org} {title}".lower()

        if not (0 < price <= MAX_PRICE and any(r in text for r in REGIONS)):
            continue

        niche = next((n for n, kws in NICHES.items() if any(k in text for k in kws)), None)
        if not niche:
            continue

        region = "Ошская область" if any(d in text for d in REGIONS[1:] + ["област"]) else "г. Ош"
        seen.add(lot_id)
        lots.insert(0, {
            "id": lot_id, "title": title, "niche": niche, "region": region,
            "price": price, "deadline": deadline, "status": "Новый",
            "link": URL, "note": f"Заказчик: {org}",
            "added_at": datetime.now().strftime("%Y-%m-%d %H:%M")
        })

        if TELEGRAM_TOKEN and CHAT_ID:
            msg = f"🔔 <b>Новый лот ({region})</b>\n📌 {title}\n🏷 {niche} | 💰 {price:,.0f} сом\n⏳ Дедлайн: {deadline}\n🔗 <a href='https://github.io'>Открыть Радар</a>"
            requests.post(f"https://telegram.org{TELEGRAM_TOKEN}/sendMessage",
                          json={"chat_id": CHAT_ID, "text": msg, "parse_mode": "HTML"})
            time.sleep(1)

    save_json(SEEN_FILE, list(seen))
    save_json(LOTS_FILE, lots[:100])

if __name__ == "__main__":
    check_tenders()
