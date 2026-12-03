# AH Forever: WoW Forever Auction House Dashboard

🇧🇷 [Leia em português](README.pt-BR.md)

AH Forever tracks the **World of Warcraft: Forever** auction house on your own computer. It collects
listings from Blizzard's official API, keeps the price history in a local database and shows it in a
dashboard with four views:

- **Movers:** the items that rose or fell the most in the last 24 hours, plus the total gold traded
- **Item:** price history (lowest and median), quantity listed and estimated sales per day
- **Best sellers:** ranking by units sold or by gold traded
- **Valuation:** current price against the period average, so you can spot what's cheap to buy and what's worth selling

The dashboard is built with React and TypeScript. It has a dark theme, item icons, names in the game's
quality colors, sortable tables, search with suggestions and an English/Portuguese switch.
Click any item in a table or chart to open its history.

![Movers](docs/movers.png)

| Item history | Valuation |
|---|---|
| ![Item](docs/item.png) | ![Valuation](docs/valuation.png) |

<sub>Screenshots use the built-in demo data, not real market prices.</sub>

## Credits

The idea for this project came from **SoftwareWithNick** and his video
[Your First Data Project: Pull Real WoW Data With Python](https://www.youtube.com/watch?v=71qHjolZFqc).
If you want to learn how to work with the WoW API from scratch, check out his channel:
[youtube.com/@softwarewithnick](https://www.youtube.com/@softwarewithnick).

---

## Getting started

### 1. Install Python

You need **Python 3.10 or newer** from [python.org](https://www.python.org/downloads/).
On Windows, tick **"Add python.exe to PATH"** on the first screen of the installer.

Node.js is not needed to use the app, because the dashboard ships already built.

### 2. Download and install

Click **Code → Download ZIP** on this page (or `git clone` the repository) and extract it.
Then install the Python libraries:

- **Windows:** double-click `instalar.bat`
- **macOS / Linux:** open a terminal in the folder and run `python3 -m pip install -r requirements.txt`

### 3. Open the app

- **Windows:** double-click `AH Forever.bat`
- **macOS / Linux:** `python3 launcher.pyw`

A small control window opens. It starts the dashboard server and the data collector in the background,
shows what they're doing, and has an **Open dashboard** button. Closing the window shuts everything down.
On Windows you can also click **Create desktop shortcut** to get an icon on your desktop.

![Launcher](docs/launcher.png)

Want to look around before setting anything up? Tick **Use demo data** to load seven days of simulated auctions.

### 4. Add your Blizzard API credentials (free)

1. Go to [develop.battle.net/access/clients](https://develop.battle.net/access/clients) and log in with your Battle.net account
2. Click **Create Client**, choose a unique name and set *Redirect URLs* to `http://localhost`
3. Copy the **Client ID** and the **Client Secret**
4. In the app, click **Edit .env**, paste both values and save:

```ini
BLIZZARD_CLIENT_ID=your-client-id
BLIZZARD_CLIENT_SECRET=your-client-secret
```

5. Click **Start** on the data collector card (or just reopen the app).

> ⚠️ **Never upload your `.env` file.** It's already in `.gitignore`. If your secret ever leaks,
> generate a new one on the Battle.net developer portal.

> 💡 If the portal shows **500 INTERNAL_SERVER_ERROR** when you create the client, the problem is on
> Blizzard's side. Fill in the Redirect URL, try a more unique name, or try again later.

### 5. Let it run

Blizzard refreshes the auction house about once an hour, and the collector checks every 20 minutes.
The first run also downloads every item's name and icon, which takes a few minutes.

The longer it runs, the more the dashboard shows. Prices appear right away, estimated sales after the
second snapshot (about an hour) and the 24h movers after about a day.

#### Keep the computer on

The collector only works while the computer is on and the control window is open. Gaps in collection
have two effects:

- **Prices stay correct**, but the charts will have no points for the hours the app was off.
- **Sales aren't estimated across long gaps.** If more than 3 hours pass between two snapshots, the
  collector can't tell which auctions sold and which expired, so it skips that interval. Best sellers
  and gold traded will only reflect the hours the app was running.

For continuous data, run the collector on a computer that stays on, such as a home PC. If you use a
work computer, check whether you're allowed to leave a program running in the background.

---

## Settings (`.env`)

| Variable | Default | What it does |
|---|---|---|
| `BLIZZARD_CLIENT_ID`, `BLIZZARD_CLIENT_SECRET` | | your API credentials |
| `REGION` | `us` | `us` (Americas) or `eu` |
| `LOCALE` | `en_US` | language of item names (`pt_BR`, `es_MX`, …) |
| `RULESET_ID` | `2` | 1 PvP, 2 Normal, 3 RP, 4 Hardcore, 15 RP PvP |
| `HOUSE_IDS` | `111,117` | auction houses to track, separated by commas |
| `POLL_MINUTES` | `20` | minutes between checks |

By default the app tracks the **Alliance** and **Blackwater** houses of **Normal** mode in the Americas.

### Auction houses

|            | PvP | Normal | Hardcore | RP  | RP PvP |
|------------|-----|--------|----------|-----|--------|
| Alliance   | 110 | 111    | 112      | 119 | 123    |
| Horde      | 113 | 114    | 115      | 120 | 124    |
| Blackwater | 116 | 117    | 118      | 121 | 125    |

### Languages

The **EN/PT** buttons in the app and in the dashboard switch the interface language, and the choice is
remembered. All dashboard text lives in `frontend/src/i18n.tsx`, so adding another language means
copying the `en` block and translating it.

Item names come from Blizzard in the `LOCALE` language. If you change it later, clear the item cache so
names are downloaded again (your price history stays):

```bash
py -c "import sqlite3; c=sqlite3.connect('data/auctions.sqlite'); c.execute('DELETE FROM items'); c.commit()"
```

### Moving your data to another computer

All the history lives in one file, `data/auctions.sqlite`. To move it:

1. On the old computer, **close the control window**. While the app runs, recent data can still be in
   temporary files next to the database (`auctions.sqlite-wal` and `auctions.sqlite-shm`); closing the
   app merges them into the main file.
2. Copy the **`data` folder** and your **`.env` file**.
3. On the new computer, install AH Forever as described above.
4. Paste the `data` folder and the `.env` file into the project folder, next to `launcher.pyw`.
5. Open the app. The dashboard shows the full history and the collector picks up where it left off.

Your `.env` works on any computer, since the keys belong to your Battle.net account. **Don't collect on
two computers at the same time:** each one builds its own history, and the two can't easily be merged
later.

### Running without the launcher

Everything the control window does can also be done from a terminal (use `python3` instead of `py` on macOS/Linux):

```bash
py collector.py --houses    # check the API connection and list auction houses
py collector.py --loop      # collect continuously
py api.py                   # start the dashboard at http://localhost:8000
py demo_data.py             # create demo data
py api.py --demo            # start the dashboard with demo data
```

---

## How it works

```
Blizzard API  →  collector.py  →  data/auctions.sqlite  →  api.py (FastAPI)  →  React dashboard
```

| File | Role |
|---|---|
| `launcher.pyw` | the control window (Tkinter, part of Python) |
| `blizzard.py` | Battle.net login and API calls |
| `collector.py` | downloads auctions, summarizes prices per item and estimates sales |
| `db.py` | database structure (SQLite) |
| `api.py` | local JSON API that also serves the dashboard; docs at http://localhost:8000/docs |
| `demo_data.py` | creates fake data for testing |
| `frontend/src/` | the React + TypeScript dashboard (`tabs/` has one file per view) |

**Why a collector?** Blizzard's API only returns the auctions listed right now, with no history.
The history in this app exists because the collector saves a summary of every snapshot.

**What gets saved.** For each item in each snapshot, the collector stores the lowest price, the median
and the average (weighted by quantity) and the total quantity listed. Individual auctions aren't kept,
which keeps the database small.

**Estimated sales.** The API doesn't say what sold. The collector compares each snapshot with the
previous one. An auction that disappeared while it still had time left counts as sold, and when a
commodity's quantity drops, the difference counts as sold. Cancelled auctions are counted too, so read
these numbers as a trend rather than an exact figure.

### Blizzard endpoints

WoW Forever has no realms. Auction houses belong to **rulesets**, under the `dynamic-forever-{region}` namespace.

- `GET /data/wow/ruleset/{ruleset}/auctions/` lists the auction houses (the trailing slash is required)
- `GET /data/wow/ruleset/{ruleset}/auctions/{house}` returns item auctions
- `GET /data/wow/ruleset/{ruleset}/auctions/{house}/commodities` returns commodities such as herbs, ore and cloth
- `GET /data/wow/item/{id}` and `/data/wow/media/item/{id}` return names and icons from `static-forever-{region}`,
  with the Classic Era and retail namespaces as a fallback

### Good to know

- The Forever API isn't officially documented. These endpoints were mapped by the community and may
  change. If something breaks, `blizzard.py` is the place to look.
- Every ruleset returns the same 15 auction houses, so the collector queries one ruleset and picks houses by ID.
- Many items are still missing from the Forever item database. Their names come from another namespace
  or show up as "Item 12345".

---

## Changing the dashboard

You'll need **Node.js 20 or newer**.

```bash
cd frontend
npm install
npm run dev       # http://localhost:5173, reloads on every change
```

Keep `py api.py` running in another terminal, since the development server forwards `/api` requests to it.
When you're done, `npm run build` updates `frontend/dist`, which is what the app serves.

---

## Roadmap

Ideas for future versions:

- [ ] **Database cleanup:** keep hourly data for recent weeks and compact older history into one summary per day, so the database stays small and the "All" period stays fast
- [ ] **Export and import buttons** in the control window, to move the collected history to another computer safely
- [ ] **Price alerts:** get notified when an item drops below a price you choose

---

## Disclaimer

This is an independent fan project. It isn't affiliated with or endorsed by Blizzard Entertainment.
World of Warcraft and Blizzard Entertainment are trademarks or registered trademarks of Blizzard
Entertainment, Inc. Auction data comes from the Blizzard Battle.net API and is subject to the Blizzard
Developer API Terms of Use. The data you collect stays on your computer and is not part of this repository.
