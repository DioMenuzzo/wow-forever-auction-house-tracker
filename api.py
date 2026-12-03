"""API do AH Forever: lê o banco SQLite e entrega JSON para o front em React.

Uso:
    python api.py            # dados reais   -> http://localhost:8000
    python api.py --demo     # dados de teste
Se a pasta frontend/dist existir (front já compilado), ela é servida na mesma porta.
"""
from __future__ import annotations

import argparse
import math
import sqlite3
from datetime import datetime, timedelta

import pandas as pd
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

import config

app = FastAPI(title="AH Forever API")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["GET"], allow_headers=["*"])
DIST = config.BASE_DIR / "frontend" / "dist"


# ---------------------------------------------------------------- utilidades
def conn() -> sqlite3.Connection:
    if not config.DB_PATH.exists():
        raise HTTPException(503, "Banco ainda não existe. Rode python collector.py (ou demo_data.py).")
    return sqlite3.connect(config.DB_PATH)


def q(sql: str, params: tuple = ()) -> pd.DataFrame:
    with conn() as c:
        return pd.read_sql_query(sql, c, params=params)


def clean(value):
    """NaN/inf -> None e numpy -> tipos Python, para o JSON."""
    if isinstance(value, float):
        return None if math.isnan(value) or math.isinf(value) else value
    if hasattr(value, "item"):
        return clean(value.item())
    return value


def records(df: pd.DataFrame) -> list[dict]:
    return [{k: clean(v) for k, v in row.items()} for row in df.to_dict("records")]


def window(house: int, days: int) -> tuple[str, str, int]:
    last = q("SELECT MAX(taken_at) t, MAX(id) i FROM snapshots WHERE house_id=?", (house,))
    if last.t[0] is None:
        raise HTTPException(404, f"Nenhuma coleta para a casa {house}")
    since = (datetime.fromisoformat(last.t[0]) - timedelta(days=days)).isoformat()
    return last.t[0], since, int(last.i[0])


# ---------------------------------------------------------------- rotas
@app.get("/api/houses")
def houses():
    df = q("SELECT house_id AS id, COUNT(*) AS snapshots, MAX(taken_at) AS last FROM snapshots GROUP BY house_id")
    df["name"] = df.id.map(lambda h: config.HOUSE_NAMES.get(h, f"Casa {h}"))
    return records(df)


@app.get("/api/summary")
def summary(house: int, days: int = Query(7, ge=1, le=3650)):
    """Tudo o que as abas Altas e baixas, Mais vendidos e Valuação precisam, numa chamada."""
    last_ts, since, last_snap = window(house, days)

    stats = q("""SELECT s.taken_at, st.item_id, st.min_price
                 FROM item_stats st JOIN snapshots s ON s.id = st.snapshot_id
                 WHERE st.house_id=? AND s.taken_at >= ?""", (house, since))
    sales = q("""SELECT s.taken_at, sa.item_id, sa.qty_sold, sa.gold_volume
                 FROM sales sa JOIN snapshots s ON s.id = sa.snapshot_id
                 WHERE sa.house_id=? AND s.taken_at >= ?""", (house, since))
    current = q("""SELECT item_id, min_price AS price, median_price AS median, total_qty AS qty
                   FROM item_stats WHERE snapshot_id=?""", (last_snap,))
    names = q("SELECT id AS item_id, name, quality, icon FROM items")

    period = stats.groupby("item_id").agg(
        avg=("min_price", "mean"), high=("min_price", "max"), low=("min_price", "min"),
        presence=("taken_at", "nunique")).reset_index()
    sold = sales.groupby("item_id").agg(sold=("qty_sold", "sum"), volume=("gold_volume", "sum")).reset_index()

    # preço da coleta mais próxima de 24h antes da última
    t24 = (datetime.fromisoformat(last_ts) - timedelta(hours=24)).isoformat()
    before = stats[stats.taken_at <= t24]
    if before.empty:
        ref = pd.DataFrame(columns=["item_id", "price_24h"])
    else:
        ref = (before[before.taken_at == before.taken_at.max()][["item_id", "min_price"]]
               .rename(columns={"min_price": "price_24h"}))

    items = (current.merge(period, on="item_id", how="left").merge(sold, on="item_id", how="left")
             .merge(ref, on="item_id", how="left").merge(names, on="item_id", how="left"))
    items[["sold", "volume"]] = items[["sold", "volume"]].fillna(0)
    items["change_24h"] = items.price / items.price_24h - 1
    items["vs_avg"] = items.price / items["avg"] - 1

    # ouro movimentado em blocos (6h até 7 dias, diário acima disso)
    volume = pd.DataFrame(columns=["t", "gold"])
    if not sales.empty:
        s = sales.assign(taken_at=pd.to_datetime(sales.taken_at)).set_index("taken_at")
        volume = s.resample("6h" if days <= 7 else "1D").gold_volume.sum().reset_index()
        volume = volume.rename(columns={"taken_at": "t", "gold_volume": "gold"})
        volume["t"] = volume.t.map(lambda x: x.isoformat())

    n_auctions = q("SELECT n_auctions FROM snapshots WHERE id=?", (last_snap,)).n_auctions[0]
    return {
        "last_update": last_ts,
        "snapshots": int(stats.taken_at.nunique()),
        "items_listed": int(len(current)),
        "auctions": int(n_auctions),
        "sold_total": int(sales.qty_sold.sum()),
        "gold_total": int(sales.gold_volume.sum()),
        "volume": records(volume),
        "items": records(items),
    }


@app.get("/api/items/{item_id}")
def item_history(item_id: int, house: int, days: int = Query(7, ge=1, le=3650)):
    _, since, _ = window(house, days)
    info = q("SELECT id AS item_id, name, quality, icon, item_class FROM items WHERE id=?", (item_id,))
    hist = q("""SELECT s.taken_at AS t, st.min_price AS min, st.median_price AS median,
                       st.total_qty AS qty, st.n_auctions AS auctions
                FROM item_stats st JOIN snapshots s ON s.id = st.snapshot_id
                WHERE st.house_id=? AND st.item_id=? AND s.taken_at >= ? ORDER BY s.taken_at""",
             (house, item_id, since))
    sales = q("""SELECT substr(s.taken_at, 1, 10) AS day, SUM(sa.qty_sold) AS qty, SUM(sa.gold_volume) AS gold
                 FROM sales sa JOIN snapshots s ON s.id = sa.snapshot_id
                 WHERE sa.house_id=? AND sa.item_id=? AND s.taken_at >= ? GROUP BY day ORDER BY day""",
              (house, item_id, since))
    return {
        "item": records(info)[0] if len(info) else {"item_id": item_id, "name": None, "quality": None, "icon": None},
        "history": records(hist),
        "daily_sales": records(sales),
    }


# ---------------------------------------------------------------- front compilado
if DIST.exists():
    app.mount("/assets", StaticFiles(directory=DIST / "assets"), name="assets")

    @app.get("/{path:path}", include_in_schema=False)
    def spa(path: str):
        target = DIST / path
        return FileResponse(target if path and target.is_file() else DIST / "index.html")


if __name__ == "__main__":
    import uvicorn

    ap = argparse.ArgumentParser()
    ap.add_argument("--demo", action="store_true", help="usar data/demo.sqlite")
    ap.add_argument("--port", type=int, default=8000)
    args = ap.parse_args()
    if args.demo:
        config.DB_PATH = config.BASE_DIR / "data" / "demo.sqlite"
    print(f"Banco: {config.DB_PATH}")
    print(f"Abra http://localhost:{args.port}" + ("" if DIST.exists() else "  (front ainda não compilado: veja o README)"))
    uvicorn.run(app, host="127.0.0.1", port=args.port)
