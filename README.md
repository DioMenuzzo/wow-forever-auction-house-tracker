# AH Forever — WoW: Forever Auction House Dashboard

🇧🇷 [Leia em português](README.pt-BR.md)

A local dashboard for the **World of Warcraft: Forever** auction house. It collects listings from
Blizzard's official API, keeps the price history in a local SQLite database and shows:

- **Movers** — items that rose or fell the most in the last 24h, plus total gold traded
- **Item** — price history (lowest and median), quantity listed and estimated sales per day
- **Best sellers** — ranking by units sold or by gold traded
- **Valuation** — current price vs. the period average: what's cheap to buy and what's pricey to sell

The front end is **React + TypeScript** (Vite + Recharts): dark theme, item icons, names in the
game's quality colors, sortable tables, search with suggestions, and an **English / Portuguese** toggle.
Click any item in a table or chart to open its history.

![Movers](docs/movers.png)

| Item history | Valuation |
|---|---|
| ![Item](docs/item.png) | ![Valuation](docs/valuation.png) |

> Screenshots use the built-in demo data (`demo_data.py`), not real market prices.

---

## Quick start

### 1. Requirements

- **Python 3.10+** — on Windows, tick **"Add python.exe to PATH"** in the installer
- Node.js is **not** needed to run the dashboard: the front end ships pre-built in `frontend/dist`

### 2. Download and install

Click **Code → Download ZIP** on this page (or `git clone` the repository), extract it, open a
terminal in the folder and run:

```bash
# Windows
py -m pip install -r requirements.txt

# macOS / Linux
python3 -m pip install -r requirements.txt
```

On Windows you can also double-click `instalar.bat`.

### 3. Try it with demo data (optional, no credentials needed)

```bash
py demo_data.py        # macOS/Linux: python3 demo_data.py
py api.py --demo       # macOS/Linux: python3 api.py --demo
```

Open http://localhost:8000 — it shows 7 days of simulated auctions. On Windows: `demo.bat`.

### 4. Get Blizzard API credentials (free)

1. Go to https://develop.battle.net/access/clients and log in with your Battle.net account
2. **Create Client** — pick a unique name, set *Redirect URLs* to `http://localhost`
3. Copy the **Client ID** and **Client Secret**
4. Create your `.env` from the template and paste both values:

```bash
copy .env.example .env      # macOS/Linux: cp .env.example .env
```

```ini
BLIZZARD_CLIENT_ID=your-client-id
BLIZZARD_CLIENT_SECRET=your-client-secret
```

> ⚠️ **Never commit `.env`.** It is already listed in `.gitignore`. If your secret ever leaks,
> generate a new one on the Battle.net developer portal.

The default config tracks **Americas · Normal · Alliance (house 111)** and **Blackwater Normal (117)**.
See [Auction houses](#auction-houses) to track others.

### 5. Collect real data

```bash
py collector.py --houses    # checks the API and lists the auction houses
py collector.py --loop      # keeps collecting every 20 min — leave it running
```

On Windows: `coletar.bat`. Blizzard refreshes the auction house roughly once an hour; the collector
skips snapshots it already has. The first run also fetches every item's name and icon (a few minutes).

**The longer it runs, the better the charts:** prices show up right away, estimated sales after the
second snapshot (~1h), and 24h movers after about a day.

### 6. Open the dashboard

```bash
py api.py                   # then open http://localhost:8000
```

On Windows: `abrir_painel.bat`. Interactive API docs: http://localhost:8000/docs

---

## Configuration (`.env`)

| Variable | Default | Meaning |
|---|---|---|
| `BLIZZARD_CLIENT_ID` / `BLIZZARD_CLIENT_SECRET` | — | your API credentials |
| `REGION` | `us` | `us` (Americas) or `eu` |
| `LOCALE` | `en_US` | language of item names (`pt_BR`, `es_MX`, …) |
| `RULESET_ID` | `2` | 1 PvP · 2 Normal · 3 RP · 4 Hardcore · 15 RP PvP |
| `HOUSE_IDS` | `111,117` | auction houses to track, comma-separated |
| `POLL_MINUTES` | `20` | minutes between checks in `--loop` mode |

### Auction houses

|            | PvP | Normal | Hardcore | RP  | RP PvP |
|------------|-----|--------|----------|-----|--------|
| Alliance   | 110 | 111    | 112      | 119 | 123    |
| Horde      | 113 | 114    | 115      | 120 | 124    |
| Blackwater | 116 | 117    | 118      | 121 | 125    |

### Languages

- **Interface:** PT | EN toggle in the top-right corner (saved in the browser). All strings live in
  `frontend/src/i18n.tsx` — copy the `en` block to add another language.
- **Item names:** come from Blizzard in the `LOCALE` language. If you change it later, clear the item
  cache so names are fetched again (price history is kept):

  ```bash
  py -c "import sqlite3; c=sqlite3.connect('data/auctions.sqlite'); c.execute('DELETE FROM items'); c.commit()"
  ```

---

## How it works

```
Blizzard API ──► collector.py ──► data/auctions.sqlite ──► api.py (FastAPI) ──► React front end
```

| File | Role |
|---|---|
| `blizzard.py` | OAuth login and Blizzard API calls |
| `collector.py` | downloads auctions, summarizes prices per item, estimates sales |
| `db.py` | SQLite schema |
| `api.py` | local JSON API (`/api/houses`, `/api/summary`, `/api/items/{id}`); serves the built front end |
| `demo_data.py` | generates fake data for testing |
| `frontend/src/App.tsx` | layout, filters, KPIs and tabs |
| `frontend/src/tabs/` | one screen per tab: `Movers`, `ItemView`, `TopSellers`, `Valuation` |
| `frontend/src/components/` | `ItemName` (icon + quality color), `DataTable` (sortable), `ChartTooltip` |
| `frontend/src/api.ts` | TypeScript types and API calls |
| `frontend/src/format.ts` | gold (g/s/c), percentage and date formatting |
| `frontend/src/i18n.tsx` | English / Portuguese strings |

**Why a collector?** Blizzard's API only returns a snapshot of the auctions listed *right now*.
History exists only because the collector saves a summary of each snapshot.

**Per-item summary.** For every snapshot the collector stores the lowest price, the 25th percentile,
the quantity-weighted median and mean, and total quantity — not every auction, which keeps the
database small.

**Estimated sales.** The API doesn't report sales. The collector compares each snapshot with the
previous one: an auction that disappeared while it was not about to expire (`time_left` other than
`SHORT`) counts as sold, and a commodity whose quantity dropped counts the difference. Cancelled
auctions are counted too, so treat these numbers as a trend, not an exact figure.

### Blizzard endpoints used

WoW: Forever has no realms — auction houses belong to **rulesets**, under the
`dynamic-forever-{region}` namespace.

- `GET /data/wow/ruleset/{ruleset}/auctions/` — auction house index (the trailing slash is required)
- `GET /data/wow/ruleset/{ruleset}/auctions/{house}` — item auctions
- `GET /data/wow/ruleset/{ruleset}/auctions/{house}/commodities` — commodities (herbs, ore, cloth…)
- `GET /data/wow/item/{id}` and `/data/wow/media/item/{id}` — name and icon
  (`static-forever-{region}`, falling back to Classic Era and retail namespaces)

### Known quirks

- The Forever API is **not officially documented**; these endpoints were mapped by the community
  and may change. If something breaks, `blizzard.py` is the place to fix it.
- Every ruleset returns the same 15 houses, so the collector queries one ruleset and picks houses by ID.
- Many items are still missing from `static-forever`; those fall back to other namespaces or show as "Item 12345".

---

## Editing the front end

Requires **Node.js 20+**.

```bash
cd frontend
npm install
npm run dev       # http://localhost:5173 with hot reload
```

Keep `py api.py` running in another terminal — Vite proxies `/api` calls to port 8000.
When you're done, `npm run build` regenerates `frontend/dist`, which `api.py` serves.

---

## Disclaimer

This is an independent fan project, not affiliated with or endorsed by Blizzard Entertainment.
World of Warcraft and Blizzard Entertainment are trademarks or registered trademarks of
Blizzard Entertainment, Inc. Auction data comes from the Blizzard Battle.net API and is subject to the
Blizzard Developer API Terms of Use; the collected database is kept locally and is not part of this repository.
