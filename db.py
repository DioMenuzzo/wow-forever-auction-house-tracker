"""Banco SQLite: histórico de preços por item, vendas estimadas e cache de nomes."""
import sqlite3
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS snapshots (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    house_id      INTEGER NOT NULL,
    taken_at      TEXT    NOT NULL,          -- UTC ISO-8601
    last_modified TEXT,                      -- cabeçalho Last-Modified da Blizzard
    n_auctions    INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_snap_house ON snapshots(house_id, taken_at);

-- Um resumo por item por coleta (preços em cobre, por unidade)
CREATE TABLE IF NOT EXISTS item_stats (
    snapshot_id  INTEGER NOT NULL REFERENCES snapshots(id),
    house_id     INTEGER NOT NULL,
    item_id      INTEGER NOT NULL,
    min_price    INTEGER,
    p25_price    INTEGER,
    median_price INTEGER,
    mean_price   INTEGER,
    total_qty    INTEGER NOT NULL,
    n_auctions   INTEGER NOT NULL,
    PRIMARY KEY (snapshot_id, item_id)
);
CREATE INDEX IF NOT EXISTS ix_stats_item ON item_stats(house_id, item_id);

-- Vendas estimadas: leilões que sumiram entre duas coletas sem estar perto de expirar
CREATE TABLE IF NOT EXISTS sales (
    snapshot_id    INTEGER NOT NULL REFERENCES snapshots(id),
    house_id       INTEGER NOT NULL,
    item_id        INTEGER NOT NULL,
    qty_sold       INTEGER NOT NULL,
    n_sold         INTEGER NOT NULL,
    gold_volume    INTEGER NOT NULL,         -- cobre
    PRIMARY KEY (snapshot_id, item_id)
);
CREATE INDEX IF NOT EXISTS ix_sales_item ON sales(house_id, item_id);

-- Leilões da última coleta (para comparar com a próxima)
CREATE TABLE IF NOT EXISTS live_auctions (
    house_id   INTEGER NOT NULL,
    auction_id INTEGER NOT NULL,
    item_id    INTEGER NOT NULL,
    unit_price INTEGER,
    quantity   INTEGER NOT NULL,
    time_left  TEXT,
    PRIMARY KEY (house_id, auction_id)
);

CREATE TABLE IF NOT EXISTS items (
    id         INTEGER PRIMARY KEY,
    name       TEXT,
    quality    TEXT,
    item_class TEXT,
    icon       TEXT,                         -- URL do ícone
    found      INTEGER NOT NULL DEFAULT 1,   -- 0 = API não conhece o item
    fetched_at TEXT
);
"""


def connect(path: Path) -> sqlite3.Connection:
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.executescript(SCHEMA)
    cols = {r[1] for r in conn.execute("PRAGMA table_info(items)")}
    if "icon" not in cols:  # bancos criados pela versão anterior
        conn.execute("ALTER TABLE items ADD COLUMN icon TEXT")
    return conn
