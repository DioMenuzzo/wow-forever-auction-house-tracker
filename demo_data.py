"""Gera 7 dias de dados FALSOS para testar o painel sem credenciais.

    python demo_data.py
    python api.py --demo
"""
import math
import random
from datetime import datetime, timedelta, timezone

import config
import db
from collector import process_snapshot

random.seed(42)
DB = config.BASE_DIR / "data" / "demo.sqlite"

# (id, nome, preço base em cobre, unidades por anúncio, anúncios típicos)
ITEMS = [
    (2589, "Linen Cloth", 40, 20, 60), (2592, "Wool Cloth", 120, 20, 50),
    (4306, "Silk Cloth", 300, 20, 70), (4338, "Mageweave Cloth", 900, 20, 80),
    (14047, "Runecloth", 1500, 20, 120), (2770, "Copper Ore", 150, 20, 40),
    (2771, "Tin Ore", 400, 20, 30), (2772, "Iron Ore", 1200, 20, 35),
    (3858, "Mithril Ore", 2200, 20, 45), (10620, "Thorium Ore", 4500, 20, 50),
    (765, "Silverleaf", 60, 20, 40), (2447, "Peacebloom", 50, 20, 40),
    (3820, "Stranglekelp", 600, 20, 25), (8831, "Purple Lotus", 2500, 20, 30),
    (13463, "Dreamfoil", 6000, 20, 40), (13465, "Mountain Silversage", 8000, 20, 30),
    (13467, "Icecap", 7000, 20, 20), (13468, "Black Lotus", 900000, 1, 4),
    (7078, "Essence of Fire", 80000, 1, 10), (7076, "Essence of Earth", 25000, 1, 12),
    (12808, "Essence of Undeath", 40000, 1, 12), (7080, "Essence of Water", 60000, 1, 10),
    (12360, "Arcanite Bar", 150000, 1, 15), (16204, "Illusion Dust", 20000, 5, 40),
    (14344, "Large Brilliant Shard", 70000, 1, 25), (11176, "Dream Dust", 3000, 10, 35),
    (8170, "Rugged Leather", 1800, 20, 45), (4304, "Thick Leather", 800, 20, 40),
    (13444, "Major Mana Potion", 9000, 5, 30), (13446, "Major Healing Potion", 6000, 5, 30),
    (13452, "Elixir of the Mongoose", 30000, 1, 20), (20748, "Brilliant Mana Oil", 60000, 1, 12),
    (12811, "Righteous Orb", 300000, 1, 6), (12803, "Living Essence", 30000, 1, 10),
    (14227, "Ironweb Spider Silk", 15000, 5, 15), (12662, "Demonic Rune", 25000, 1, 15),
    (8152, "Dense Blasting Powder", 800, 20, 20), (12364, "Huge Emerald", 600000, 1, 3),
    (21877, "Netherweave Cloth", 1100, 20, 10), (18562, "Elementium Ore", 2500000, 1, 2),
    (19019, "Thunderfury, Blessed Blade of the Windseeker", 90000000, 1, 1),
    (2901, "Mining Pick", 80, 1, 8), (6948, "Hearthstone", 0, 1, 0),
]
ITEMS = [i for i in ITEMS if i[4] > 0]

conn = None


def main():
    global conn
    if DB.exists():
        DB.unlink()
    conn = db.connect(DB)
    quality = {13468: "UNCOMMON", 12360: "UNCOMMON", 14344: "RARE", 12364: "UNCOMMON", 12811: "RARE",
               19019: "LEGENDARY", 18562: "EPIC", 2901: "POOR", 20748: "UNCOMMON", 13452: "COMMON"}
    for item_id, name, *_ in ITEMS:
        conn.execute("INSERT INTO items(id, name, quality, item_class, found) VALUES (?,?,?,?,1)",
                     (item_id, name, quality.get(item_id, "COMMON"), "Trade Goods"))

    # tendência própria por item (alguns sobem, outros caem)
    trend = {i[0]: random.uniform(-0.06, 0.06) for i in ITEMS}
    shock = {i[0]: (random.randint(60, 150), random.uniform(-0.35, 0.5)) for i in random.sample(ITEMS, 8)}
    house = 111
    start = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0) - timedelta(days=7)
    next_id = 1_000_000
    live: dict[int, list[dict]] = {}

    for h in range(7 * 24):
        t = start + timedelta(hours=h)
        auctions = []
        for item_id, _name, base, stack, n in ITEMS:
            day_cycle = 1 + 0.08 * math.sin((t.hour - 20) / 24 * 2 * math.pi)  # mais caro à noite
            level = base * (1 + trend[item_id]) ** (h / 24) * day_cycle
            if item_id in shock and h >= shock[item_id][0]:
                level *= 1 + shock[item_id][1]
            kept = []
            for a in live.get(item_id, []):
                a["hours"] -= 1
                demand = 0.18 if a["unit_price"] <= level * 1.02 else 0.05
                if a["hours"] <= 0 or random.random() < demand:
                    continue  # expirou ou foi vendido
                if a["hours"] <= 1:
                    a["time_left"] = "SHORT"
                elif a["hours"] <= 2:
                    a["time_left"] = "MEDIUM"
                elif a["hours"] <= 12:
                    a["time_left"] = "LONG"
                kept.append(a)
            while len(kept) < n * random.uniform(0.7, 1.1):
                next_id += 1
                kept.append({
                    "id": next_id, "item_id": item_id,
                    "unit_price": max(1, int(level * random.uniform(0.92, 1.4))),
                    "quantity": max(1, int(stack * random.choice([0.25, 0.5, 1, 1]))),
                    "time_left": "VERY_LONG", "hours": random.choice([12, 24, 48]),
                })
            live[item_id] = kept
            auctions += [{k: a[k] for k in ("id", "item_id", "unit_price", "quantity", "time_left")} for a in kept]
        process_snapshot(conn, house, auctions, t, t.strftime("%a, %d %b %Y %H:%M:%S GMT"))
    print(f"Pronto: {DB}  ({7*24} coletas simuladas)")


if __name__ == "__main__":
    main()
