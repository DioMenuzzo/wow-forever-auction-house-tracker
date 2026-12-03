import { useEffect, useMemo, useState } from "react";
import {
  Bar, BarChart, CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis,
} from "recharts";
import { api, type ItemHistory, type Summary } from "../api";
import { ChartTooltip } from "../components/ChartTooltip";
import { ItemName } from "../components/ItemName";
import { useI18n } from "../i18n";
import { decimal, dateTime, dayTicks, dayLabel, int, itemName, money, pct, SERIES, shortDate } from "../format";

interface Props {
  summary: Summary;
  house: number;
  days: number;
  periodLabel: string;
  itemId: number | null;
  onSelect: (id: number) => void;
}

export function ItemView({ summary, house, days, periodLabel, itemId, onSelect }: Props) {
  const { t } = useI18n();
  // item padrão: o mais vendido
  const ranked = useMemo(() => [...summary.items].sort((a, b) => b.sold - a.sold || b.qty - a.qty), [summary]);
  const selected = itemId ?? ranked[0]?.item_id ?? null;
  const row = summary.items.find((i) => i.item_id === selected);

  const [data, setData] = useState<ItemHistory | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    if (selected == null) return;
    let alive = true;
    setError(null);
    api.item(selected, house, days).then((d) => alive && setData(d)).catch((e) => alive && setError(String(e.message)));
    return () => {
      alive = false;
    };
  }, [selected, house, days]);

  if (selected == null) return <p className="notice">{t("item.none")}</p>;

  // itens baratos em prata, caros em ouro
  const maxMedian = Math.max(0, ...(data?.history.map((h) => h.median ?? 0) ?? []));
  const [div, unit] = maxMedian >= 10000 ? [10000, "g"] : [100, "s"];
  const prices = (data?.history ?? []).map((h) => ({
    t: h.t,
    min: h.min == null ? null : h.min / div,
    median: h.median == null ? null : h.median / div,
    qty: h.qty,
  }));

  return (
    <>
      <ItemSearch summary={summary} onSelect={onSelect} />

      {row && (
        <div className="item-header">
          <ItemName item={row} size={40} />
          {row.change_24h != null && (
            <span className={`chip ${row.change_24h >= 0 ? "up" : "down"}`}>
              {row.change_24h >= 0 ? "▲" : "▼"} {t("item.change24", { pct: pct(row.change_24h) })}
            </span>
          )}
        </div>
      )}

      {row && (
        <div className="kpis kpis-5">
          <Kpi label={t("item.priceNow")} value={money(row.price)} />
          <Kpi label={t("item.avg", { period: periodLabel })} value={money(row.avg)} />
          <Kpi label={t("item.high")} value={money(row.high)} />
          <Kpi label={t("item.low")} value={money(row.low)} />
          <Kpi label={t("item.sold")} value={int(row.sold)} />
        </div>
      )}

      {error && <p className="notice error">{error}</p>}

      <section className="card">
        <h3>{t("item.priceChart")}</h3>
        <ResponsiveContainer width="100%" height={340}>
          <LineChart data={prices} margin={{ top: 8, right: 12, left: 8, bottom: 0 }}>
            <CartesianGrid vertical={false} stroke="var(--grid)" />
            <XAxis dataKey="t" tickFormatter={shortDate} ticks={dayTicks(prices)} stroke="var(--axis)" tick={{ fontSize: 12 }} />
            <YAxis stroke="var(--axis)" tick={{ fontSize: 12 }} width={70} domain={["auto", "auto"]}
              tickFormatter={(v) => `${decimal(Number(v))}${unit}`} />
            <Tooltip content={<ChartTooltip labelFormat={dateTime} valueFormat={(v) => money(v * div)} />} />
            <Legend verticalAlign="top" align="left" height={30} iconType="plainline" />
            <Line type="monotone" dataKey="min" name={t("item.min")} stroke={SERIES.blue} strokeWidth={2} dot={false} connectNulls />
            <Line type="monotone" dataKey="median" name={t("item.median")} stroke={SERIES.orange} strokeWidth={2} dot={false} connectNulls />
          </LineChart>
        </ResponsiveContainer>
      </section>

      <div className="grid-2">
        <section className="card">
          <h3>{t("item.qtyChart")}</h3>
          <ResponsiveContainer width="100%" height={240}>
            <LineChart data={prices} margin={{ top: 8, right: 12, left: 8, bottom: 0 }}>
              <CartesianGrid vertical={false} stroke="var(--grid)" />
              <XAxis dataKey="t" tickFormatter={shortDate} ticks={dayTicks(prices)} stroke="var(--axis)" tick={{ fontSize: 12 }} />
              <YAxis stroke="var(--axis)" tick={{ fontSize: 12 }} width={60} tickFormatter={(v) => int(v)} />
              <Tooltip content={<ChartTooltip labelFormat={dateTime} valueFormat={(v) => t("unitsShort", { n: int(v) })} />} />
              <Line type="monotone" dataKey="qty" name={t("item.units")} stroke={SERIES.blue} strokeWidth={2} dot={false} />
            </LineChart>
          </ResponsiveContainer>
        </section>
        <section className="card">
          <h3>{t("item.salesChart")}</h3>
          <ResponsiveContainer width="100%" height={240}>
            <BarChart data={data?.daily_sales ?? []} margin={{ top: 8, right: 12, left: 8, bottom: 0 }}>
              <CartesianGrid vertical={false} stroke="var(--grid)" />
              <XAxis dataKey="day" tickFormatter={dayLabel} stroke="var(--axis)" tick={{ fontSize: 12 }} />
              <YAxis stroke="var(--axis)" tick={{ fontSize: 12 }} width={60} tickFormatter={(v) => int(v)} />
              <Tooltip cursor={{ fill: "rgba(255,255,255,0.06)" }}
                content={<ChartTooltip labelFormat={dayLabel} valueFormat={(v) => t("unitsShort", { n: int(v) })} />} />
              <Bar dataKey="qty" name={t("item.soldUnits")} fill={SERIES.blue} radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </section>
      </div>
    </>
  );
}

function Kpi({ label, value }: { label: string; value: string }) {
  return (
    <div className="kpi">
      <div className="kpi-label">{label}</div>
      <div className="kpi-value">{value}</div>
    </div>
  );
}

/** Busca com sugestões enquanto digita. */
function ItemSearch({ summary, onSelect }: { summary: Summary; onSelect: (id: number) => void }) {
  const { t } = useI18n();
  const [text, setText] = useState("");
  const [open, setOpen] = useState(false);
  const matches = useMemo(() => {
    const t = text.trim().toLowerCase();
    if (!t) return [];
    return summary.items
      .filter((i) => itemName(i).toLowerCase().includes(t) || String(i.item_id) === t)
      .sort((a, b) => b.sold - a.sold)
      .slice(0, 10);
  }, [text, summary]);

  return (
    <div className="search">
      <input
        type="search"
        placeholder={t("item.search")}
        value={text}
        onChange={(e) => {
          setText(e.target.value);
          setOpen(true);
        }}
        onFocus={() => setOpen(true)}
        onBlur={() => setTimeout(() => setOpen(false), 150)}
        onKeyDown={(e) => {
          if (e.key === "Enter" && matches[0]) {
            onSelect(matches[0].item_id);
            setText("");
            setOpen(false);
          }
        }}
      />
      {open && matches.length > 0 && (
        <ul className="suggestions">
          {matches.map((m) => (
            <li key={m.item_id}>
              <ItemName item={m} onSelect={(id) => { onSelect(id); setText(""); setOpen(false); }} />
              <span className="muted small">{money(m.price)}</span>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
