import { useEffect, useState } from "react";
import { api, type House, type Summary } from "./api";
import { ago, dateTime, int, money } from "./format";
import { LanguageSwitch, useI18n, type TKey } from "./i18n";
import { ItemView } from "./tabs/ItemView";
import { Movers } from "./tabs/Movers";
import { TopSellers } from "./tabs/TopSellers";
import { Valuation } from "./tabs/Valuation";

const PERIODS: { days: number; key: TKey }[] = [
  { days: 1, key: "period.1" },
  { days: 7, key: "period.7" },
  { days: 30, key: "period.30" },
  { days: 3650, key: "period.all" },
];

const TABS = [
  { id: "movers", key: "tab.movers" },
  { id: "item", key: "tab.item" },
  { id: "top", key: "tab.top" },
  { id: "value", key: "tab.value" },
] as const;
type TabId = (typeof TABS)[number]["id"];

export default function App() {
  const { t } = useI18n();
  const [houses, setHouses] = useState<House[]>([]);
  const [house, setHouse] = useState<number | null>(null);
  const [days, setDays] = useState(7);
  const [minSales, setMinSales] = useState(3);
  const [tab, setTab] = useState<TabId>("movers");
  const [itemId, setItemId] = useState<number | null>(null);
  const [summary, setSummary] = useState<Summary | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.houses()
      .then((h) => {
        setHouses(h);
        if (h.length) setHouse(h[0].id);
      })
      .catch((e) => setError(e.message));
  }, []);

  useEffect(() => {
    if (house == null) return;
    let alive = true;
    setLoading(true);
    api.summary(house, days)
      .then((s) => alive && (setSummary(s), setError(null)))
      .catch((e) => alive && setError(e.message))
      .finally(() => alive && setLoading(false));
    return () => {
      alive = false;
    };
  }, [house, days]);

  const openItem = (id: number) => {
    setItemId(id);
    setTab("item");
    window.scrollTo({ top: 0, behavior: "smooth" });
  };

  const periodKey = PERIODS.find((p) => p.days === days)?.key;
  const periodLabel = periodKey ? t(periodKey) : "";
  const houseName = houses.find((h) => h.id === house)?.name ?? "";

  return (
    <div className="app">
      <header className="topbar">
        <div className="brand">
          <span className="logo">💰</span>
          <div>
            <h1>AH Forever</h1>
            <div className="muted small">{t("subtitle")}</div>
          </div>
        </div>

        <div className="filters">
          <label>
            <span>{t("house")}</span>
            <select value={house ?? ""} onChange={(e) => setHouse(Number(e.target.value))}>
              {houses.map((h) => (
                <option key={h.id} value={h.id}>{h.name}</option>
              ))}
            </select>
          </label>
          <div className="segmented" role="radiogroup" aria-label={t("period")}>
            {PERIODS.map((p) => (
              <button key={p.days} className={days === p.days ? "active" : ""} onClick={() => setDays(p.days)}>
                {t(p.key)}
              </button>
            ))}
          </div>
          <label title={t("minSalesHint")}>
            <span>{t("minSales")}</span>
            <input type="number" min={0} value={minSales} onChange={(e) => setMinSales(Math.max(0, Number(e.target.value)))} />
          </label>
          <LanguageSwitch />
        </div>
      </header>

      {error && (
        <div className="notice error">
          <strong>{t("loadError")}</strong> {error}
          <div className="small">{t("loadErrorHint")}</div>
        </div>
      )}

      {summary && (
        <>
          <div className="kpis">
            <div className="kpi">
              <div className="kpi-label">{t("kpi.lastUpdate", { house: houseName })}</div>
              <div className="kpi-value">{dateTime(summary.last_update)}</div>
              <div className="kpi-sub">{ago(summary.last_update, t)}</div>
            </div>
            <div className="kpi">
              <div className="kpi-label">{t("kpi.listed")}</div>
              <div className="kpi-value">{int(summary.items_listed)}</div>
              <div className="kpi-sub">{t("kpi.auctions", { n: int(summary.auctions) })}</div>
            </div>
            <div className="kpi">
              <div className="kpi-label">{t("kpi.sold", { period: periodLabel })}</div>
              <div className="kpi-value">{int(summary.sold_total)}</div>
              <div className="kpi-sub">{t("kpi.estimate")}</div>
            </div>
            <div className="kpi">
              <div className="kpi-label">{t("kpi.gold", { period: periodLabel })}</div>
              <div className="kpi-value gold">{money(summary.gold_total)}</div>
              <div className="kpi-sub">{t("kpi.snapshots", { n: int(summary.snapshots) })}</div>
            </div>
          </div>

          <nav className="tabs" role="tablist">
            {TABS.map((tb) => (
              <button key={tb.id} role="tab" aria-selected={tab === tb.id} className={tab === tb.id ? "active" : ""}
                onClick={() => setTab(tb.id)}>
                {t(tb.key)}
              </button>
            ))}
            {loading && <span className="muted small loading">{t("loading")}</span>}
          </nav>

          <main>
            {tab === "movers" && <Movers summary={summary} minSales={minSales} onSelect={openItem} />}
            {tab === "item" && house != null && (
              <ItemView summary={summary} house={house} days={days} periodLabel={periodLabel} itemId={itemId} onSelect={openItem} />
            )}
            {tab === "top" && <TopSellers summary={summary} minSales={minSales} onSelect={openItem} />}
            {tab === "value" && <Valuation summary={summary} minSales={minSales} periodLabel={periodLabel} onSelect={openItem} />}
          </main>
        </>
      )}

      <footer className="muted small">{t("footer")}</footer>
    </div>
  );
}
