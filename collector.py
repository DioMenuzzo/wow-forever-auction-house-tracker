"""Coletor da casa de leilões do WoW Forever.

Uso:
    python collector.py            # uma coleta e sai
    python collector.py --loop     # fica rodando, coletando a cada POLL_MINUTES
    python collector.py --houses   # lista as casas de leilão disponíveis
"""
from __future__ import annotations

import argparse
import sqlite3
import time
from collections import defaultdict
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

import config
import db

# Leilões com esse tempo restante que somem provavelmente expiraram, não foram vendidos.
EXPIRING = {"SHORT"}
# Se duas coletas estão mais distantes que isso, não estimamos vendas entre elas.
MAX_GAP_HOURS = 3.0


# ---------------------------------------------------------------- normalização
def normalize(raw: dict) -> dict | None:
    """Converte um leilão da API em {id, item_id, unit_price, quantity, time_left}."""
    item = raw.get("item") or {}
    item_id = item.get("id")
    qty = int(raw.get("quantity") or 1)
    if item_id is None:
        return None
    if raw.get("unit_price") is not None:
        unit = int(raw["unit_price"])
    elif raw.get("buyout"):
        unit = int(raw["buyout"]) // max(qty, 1)
    else:
        unit = None  # só lance, sem buyout
    return {
        "id": int(raw["id"]),
        "item_id": int(item_id),
        "unit_price": unit,
        "quantity": qty,
        "time_left": raw.get("time_left"),
    }


def weighted_percentile(pairs: list[tuple[int, int]], pct: float) -> int:
    """pairs = [(preço, quantidade)] ordenado por preço."""
    total = sum(q for _, q in pairs)
    target = total * pct
    acc = 0
    for price, q in pairs:
        acc += q
        if acc >= target:
            return price
    return pairs[-1][0]


# ---------------------------------------------------------------- processamento
def process_snapshot(conn: sqlite3.Connection, house_id: int, auctions: list[dict],
                     taken_at: datetime, last_modified: str | None) -> int:
    """Grava estatísticas por item e vendas estimadas. Retorna o id do snapshot."""
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO snapshots(house_id, taken_at, last_modified, n_auctions) VALUES (?,?,?,?)",
        (house_id, taken_at.isoformat(), last_modified, len(auctions)),
    )
    snap_id = cur.lastrowid

    # ---- estatísticas de preço por item
    by_item: dict[int, list[tuple[int, int]]] = defaultdict(list)
    qty_by_item: dict[int, int] = defaultdict(int)
    count_by_item: dict[int, int] = defaultdict(int)
    for a in auctions:
        qty_by_item[a["item_id"]] += a["quantity"]
        count_by_item[a["item_id"]] += 1
        if a["unit_price"]:
            by_item[a["item_id"]].append((a["unit_price"], a["quantity"]))

    rows = []
    for item_id, total_qty in qty_by_item.items():
        pairs = sorted(by_item.get(item_id, []))
        if pairs:
            wsum = sum(p * q for p, q in pairs)
            qsum = sum(q for _, q in pairs)
            stats = (pairs[0][0], weighted_percentile(pairs, 0.25),
                     weighted_percentile(pairs, 0.5), wsum // qsum)
        else:
            stats = (None, None, None, None)
        rows.append((snap_id, house_id, item_id, *stats, total_qty, count_by_item[item_id]))
    cur.executemany("INSERT INTO item_stats VALUES (?,?,?,?,?,?,?,?,?)", rows)

    # ---- vendas estimadas comparando com a coleta anterior
    prev = cur.execute(
        "SELECT taken_at FROM snapshots WHERE house_id=? AND id<? ORDER BY id DESC LIMIT 1",
        (house_id, snap_id),
    ).fetchone()
    if prev:
        gap_h = (taken_at - datetime.fromisoformat(prev[0])).total_seconds() / 3600
        if 0 < gap_h <= MAX_GAP_HOURS:
            current = {a["id"]: a for a in auctions}
            sold_qty: dict[int, int] = defaultdict(int)
            sold_n: dict[int, int] = defaultdict(int)
            sold_gold: dict[int, int] = defaultdict(int)
            for aid, item_id, unit, qty, tl in cur.execute(
                "SELECT auction_id, item_id, unit_price, quantity, time_left FROM live_auctions WHERE house_id=?",
                (house_id,),
            ):
                if unit is None:
                    continue
                now = current.get(aid)
                if now is None:
                    if tl in EXPIRING:
                        continue
                    q = qty
                elif now["quantity"] < qty:  # compra parcial de commodity
                    q = qty - now["quantity"]
                else:
                    continue
                sold_qty[item_id] += q
                sold_n[item_id] += 1
                sold_gold[item_id] += q * unit
            cur.executemany(
                "INSERT INTO sales VALUES (?,?,?,?,?,?)",
                [(snap_id, house_id, i, sold_qty[i], sold_n[i], sold_gold[i]) for i in sold_qty],
            )

    # ---- substitui os leilões "vivos"
    cur.execute("DELETE FROM live_auctions WHERE house_id=?", (house_id,))
    cur.executemany(
        "INSERT OR REPLACE INTO live_auctions VALUES (?,?,?,?,?,?)",
        [(house_id, a["id"], a["item_id"], a["unit_price"], a["quantity"], a["time_left"]) for a in auctions],
    )
    conn.commit()
    return snap_id


# ---------------------------------------------------------------- nomes de itens
def fill_item_names(conn: sqlite3.Connection, client, limit: int) -> int:
    missing = [r[0] for r in conn.execute(
        """SELECT DISTINCT s.item_id FROM item_stats s
           LEFT JOIN items i ON i.id = s.item_id WHERE i.id IS NULL LIMIT ?""", (limit,))]
    if not missing:
        return 0
    print(f"  buscando nomes de {len(missing)} itens novos...")
    now = datetime.now(timezone.utc).isoformat()
    for n, item_id in enumerate(missing, 1):
        data, icon = client.item(item_id)
        if data:
            conn.execute(
                "INSERT OR REPLACE INTO items(id, name, quality, item_class, icon, found, fetched_at) "
                "VALUES (?,?,?,?,?,1,?)",
                (item_id, data.get("name"), (data.get("quality") or {}).get("type"),
                 (data.get("item_class") or {}).get("name"), icon, now),
            )
        else:
            conn.execute("INSERT OR REPLACE INTO items(id, found, fetched_at) VALUES (?,0,?)",
                         (item_id, now))
        if n % 100 == 0:
            conn.commit()
            print(f"    {n}/{len(missing)}")
        time.sleep(0.04)  # 2 chamadas por item, bem abaixo do limite de 100 req/s
    conn.commit()
    return len(missing)


# ---------------------------------------------------------------- coleta
def collect_once(conn: sqlite3.Connection, client) -> None:
    for house_id in config.HOUSE_IDS:
        name = config.HOUSE_NAMES.get(house_id, str(house_id))
        data, last_modified = client.auction_house(config.RULESET_ID, house_id)
        known = conn.execute(
            "SELECT 1 FROM snapshots WHERE house_id=? AND last_modified=?", (house_id, last_modified)
        ).fetchone()
        if last_modified and known:
            print(f"[{name}] sem dados novos desde {last_modified}")
            continue

        raw = list(data.get("auctions") or [])
        comm = client.commodities(config.RULESET_ID, house_id)
        if comm:
            raw += comm.get("auctions") or []
        auctions = [a for a in (normalize(r) for r in raw) if a]

        try:
            taken_at = parsedate_to_datetime(last_modified).astimezone(timezone.utc)
        except (TypeError, ValueError):
            taken_at = datetime.now(timezone.utc)
        snap = process_snapshot(conn, house_id, auctions, taken_at, last_modified)
        print(f"[{name}] snapshot #{snap}: {len(auctions)} leilões ({taken_at:%Y-%m-%d %H:%M} UTC)")

    fill_item_names(conn, client, config.MAX_ITEM_LOOKUPS)


def main() -> None:
    from blizzard import make_client

    ap = argparse.ArgumentParser()
    ap.add_argument("--loop", action="store_true", help="coletar continuamente")
    ap.add_argument("--houses", action="store_true", help="listar casas de leilão do ruleset")
    args = ap.parse_args()

    client = make_client()
    if args.houses:
        idx = client.auction_house_index(config.RULESET_ID)
        for h in idx.get("auctions", []):
            print(f"{h.get('id'):>5}  {h.get('name')}")
        return

    conn = db.connect(config.DB_PATH)
    while True:
        try:
            collect_once(conn, client)
        except Exception as exc:  # não derruba o loop por um erro temporário
            print(f"ERRO: {exc}")
            if not args.loop:
                raise
        if not args.loop:
            break
        print(f"próxima coleta em {config.POLL_MINUTES} min...")
        time.sleep(config.POLL_MINUTES * 60)


if __name__ == "__main__":
    main()
