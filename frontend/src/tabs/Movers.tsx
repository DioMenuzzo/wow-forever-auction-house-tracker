import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import type { ItemRow, Summary } from "../api";
import { ChartTooltip } from "../components/ChartTooltip";
import { DataTable, type Column } from "../components/DataTable";
import { ItemName } from "../components/ItemName";
import { useI18n } from "../i18n";
import { dateTime, dayTicks, int, money, pct, SERIES, shortDate } from "../format";

interface Props {
  summary: Summary;
  minSales: number;
  onSelect: (id: number) => void;
}

export function Movers({ summary, minSales, onSelect }: Props) {
  const { t } = useI18n();
  const rows = summary.items.filter((i) => i.sold >= minSales && i.change_24h != null);
  const ups = [...rows].sort((a, b) => b.change_24h! - a.change_24h!).slice(0, 15);
  const downs = [...rows].sort((a, b) => a.change_24h! - b.change_24h!).slice(0, 15);

  const columns: Column<ItemRow>[] = [
    { key: "name", label: t("col.item"), render: (r) => <ItemName item={r} onSelect={onSelect} /> },
    { key: "price", label: t("col.price"), align: "right", render: (r) => money(r.price), sortValue: (r) => r.price },
    { key: "p24", label: t("col.price24"), align: "right", render: (r) => money(r.price_24h), sortValue: (r) => r.price_24h },
    {
      key: "chg", label: t("col.change"), align: "right", sortValue: (r) => r.change_24h,
      render: (r) => <span className={r.change_24h! >= 0 ? "up" : "down"}>{r.change_24h! >= 0 ? "▲" : "▼"} {pct(r.change_24h)}</span>,
    },
    { key: "sold", label: t("col.sold"), align: "right", render: (r) => int(r.sold), sortValue: (r) => r.sold },
  ];

  const volume = summary.volume.map((v) => ({ ...v, gold: v.gold / 10000 }));

  return (
    <>
      {rows.length === 0 ? (
        <p className="notice">{t("movers.needData")}</p>
      ) : (
        <div className="grid-2">
          <section className="card">
            <h3>{t("movers.up")}</h3>
            <DataTable rows={ups} columns={columns} rowKey={(r) => r.item_id} />
          </section>
          <section className="card">
            <h3>{t("movers.down")}</h3>
            <DataTable rows={downs} columns={columns} rowKey={(r) => r.item_id} />
          </section>
        </div>
      )}

      <section className="card">
        <h3>{t("movers.gold")}</h3>
        <p className="muted small">{t("movers.goldHint")}</p>
        <ResponsiveContainer width="100%" height={260}>
          <BarChart data={volume} margin={{ top: 8, right: 8, left: 8, bottom: 0 }}>
            <CartesianGrid vertical={false} stroke="var(--grid)" />
            <XAxis dataKey="t" tickFormatter={shortDate} ticks={dayTicks(volume)} stroke="var(--axis)" tick={{ fontSize: 12 }} />
            <YAxis stroke="var(--axis)" tick={{ fontSize: 12 }} tickFormatter={(v) => `${int(v)}g`} width={70} />
            <Tooltip
              cursor={{ fill: "rgba(255,255,255,0.06)" }}
              content={<ChartTooltip labelFormat={dateTime} valueFormat={(v) => money(v * 10000)} />}
            />
            <Bar dataKey="gold" name={t("gold")} fill={SERIES.blue} radius={[4, 4, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </section>
    </>
  );
}
