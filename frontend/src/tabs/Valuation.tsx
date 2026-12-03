import { Bar, BarChart, CartesianGrid, Cell, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import type { ItemRow, Summary } from "../api";
import { ChartTooltip } from "../components/ChartTooltip";
import { DataTable, type Column } from "../components/DataTable";
import { ItemName } from "../components/ItemName";
import { RichText, useI18n, type T } from "../i18n";
import { int, itemName, money, pct, SERIES } from "../format";

interface Props {
  summary: Summary;
  minSales: number;
  periodLabel: string;
  onSelect: (id: number) => void;
}

const THRESHOLD = 0.2; // 20% longe da média = barato/caro

function status(v: number, t: T) {
  if (v <= -THRESHOLD) return <span className="down">{t("value.cheap")}</span>;
  if (v >= THRESHOLD) return <span className="up-warn">{t("value.pricey")}</span>;
  return <span className="muted">{t("value.fair")}</span>;
}

export function Valuation({ summary, minSales, periodLabel, onSelect }: Props) {
  const { t } = useI18n();
  const minPresence = Math.max(2, summary.snapshots * 0.3);
  const rows = summary.items.filter((i) => i.sold >= minSales && i.vs_avg != null && i.presence >= minPresence);

  if (!rows.length) return <p className="notice">{t("value.none")}</p>;

  const cheap = [...rows].sort((a, b) => a.vs_avg! - b.vs_avg!).slice(0, 15);
  const pricey = [...rows].sort((a, b) => b.vs_avg! - a.vs_avg!).slice(0, 15);
  const chart = [...rows].sort((a, b) => b.sold - a.sold).slice(0, 25)
    .sort((a, b) => b.vs_avg! - a.vs_avg!)
    .map((i) => ({ name: itemName(i), id: i.item_id, value: i.vs_avg! * 100 }));

  const columns: Column<ItemRow>[] = [
    { key: "name", label: t("col.item"), render: (r) => <ItemName item={r} onSelect={onSelect} /> },
    { key: "st", label: t("col.status"), render: (r) => status(r.vs_avg!, t), sortValue: (r) => r.vs_avg },
    { key: "price", label: t("col.now"), align: "right", render: (r) => money(r.price), sortValue: (r) => r.price },
    { key: "avg", label: t("col.mean"), align: "right", render: (r) => money(r.avg), sortValue: (r) => r.avg },
    { key: "diff", label: t("col.diff"), align: "right", render: (r) => pct(r.vs_avg), sortValue: (r) => r.vs_avg },
  ];

  const exportCsv = () => {
    const head = "item_id;nome;preco_atual_cobre;media_cobre;diferenca;vendidos;ouro_movimentado_cobre";
    const lines = rows.map((r) =>
      [r.item_id, `"${itemName(r).replace(/"/g, '""')}"`, r.price, Math.round(r.avg ?? 0),
        (r.vs_avg ?? 0).toFixed(4), r.sold, r.volume].join(";"));
    const blob = new Blob(["﻿" + [head, ...lines].join("\n")], { type: "text/csv;charset=utf-8" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = "valuacao.csv";
    a.click();
    URL.revokeObjectURL(a.href);
  };

  return (
    <>
      <p className="lead">
        <RichText text={t("value.lead", { period: periodLabel.toLowerCase() })} />
      </p>

      <div className="grid-2">
        <section className="card">
          <h3>{t("value.buy")}</h3>
          <DataTable rows={cheap} columns={columns} rowKey={(r) => r.item_id} />
        </section>
        <section className="card">
          <h3>{t("value.sell")}</h3>
          <DataTable rows={pricey} columns={columns} rowKey={(r) => r.item_id} />
        </section>
      </div>

      <section className="card">
        <div className="card-head">
          <h3>{t("value.chart")}</h3>
          <div className="legend-inline">
            <span><i style={{ background: SERIES.blue }} /> {t("value.below")}</span>
            <span><i style={{ background: SERIES.red }} /> {t("value.above")}</span>
          </div>
        </div>
        <ResponsiveContainer width="100%" height={40 + chart.length * 26}>
          <BarChart data={chart} layout="vertical" margin={{ top: 4, right: 24, left: 8, bottom: 4 }}>
            <CartesianGrid horizontal={false} stroke="var(--grid)" />
            <XAxis type="number" stroke="var(--axis)" tick={{ fontSize: 12 }} tickFormatter={(v) => `${v}%`} />
            <YAxis type="category" dataKey="name" width={190} stroke="var(--axis)" tick={{ fontSize: 12 }} interval={0} />
            <ReferenceLine x={0} stroke="var(--axis-strong)" />
            <Tooltip cursor={{ fill: "rgba(255,255,255,0.06)" }}
              content={<ChartTooltip valueFormat={(v) => pct(v / 100)} />} />
            <Bar dataKey="value" name={t("value.vsAvg")} barSize={16} radius={3} cursor="pointer"
              onClick={(d) => onSelect((d.payload as { id: number }).id)}>
              {chart.map((c) => (
                <Cell key={c.id} fill={c.value < 0 ? SERIES.blue : SERIES.red} />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </section>

      <button className="button" onClick={exportCsv}>{t("value.csv", { n: int(rows.length) })}</button>
    </>
  );
}
