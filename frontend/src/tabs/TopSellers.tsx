import { useState } from "react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import type { ItemRow, Summary } from "../api";
import { ChartTooltip } from "../components/ChartTooltip";
import { DataTable, type Column } from "../components/DataTable";
import { ItemName } from "../components/ItemName";
import { useI18n } from "../i18n";
import { int, itemName, money, SERIES } from "../format";

interface Props {
  summary: Summary;
  minSales: number;
  onSelect: (id: number) => void;
}

export function TopSellers({ summary, minSales, onSelect }: Props) {
  const { t } = useI18n();
  const [by, setBy] = useState<"sold" | "volume">("sold");
  const top = summary.items
    .filter((i) => i.sold >= Math.max(1, minSales))
    .sort((a, b) => b[by] - a[by])
    .slice(0, 20);

  if (!top.length) return <p className="notice">{t("top.none")}</p>;

  const chart = top.map((i) => ({ name: itemName(i), id: i.item_id, value: by === "sold" ? i.sold : i.volume / 10000 }));
  const columns: Column<ItemRow>[] = [
    { key: "rank", label: "#", render: (r) => <span className="muted">{top.indexOf(r) + 1}</span> },
    { key: "name", label: t("col.item"), render: (r) => <ItemName item={r} onSelect={onSelect} /> },
    { key: "sold", label: t("col.sold"), align: "right", render: (r) => int(r.sold), sortValue: (r) => r.sold },
    { key: "volume", label: t("col.volume"), align: "right", render: (r) => money(r.volume), sortValue: (r) => r.volume },
    { key: "price", label: t("col.price"), align: "right", render: (r) => money(r.price), sortValue: (r) => r.price },
    { key: "avg", label: t("col.avg"), align: "right", render: (r) => money(r.avg), sortValue: (r) => r.avg },
  ];

  return (
    <>
      <div className="segmented" role="radiogroup" aria-label={t("top.sortBy")}>
        <button className={by === "sold" ? "active" : ""} onClick={() => setBy("sold")}>{t("top.byUnits")}</button>
        <button className={by === "volume" ? "active" : ""} onClick={() => setBy("volume")}>{t("top.byGold")}</button>
      </div>

      <section className="card">
        <h3>{t(by === "sold" ? "top.titleUnits" : "top.titleGold")}</h3>
        <ResponsiveContainer width="100%" height={40 + chart.length * 28}>
          <BarChart data={chart} layout="vertical" margin={{ top: 4, right: 24, left: 8, bottom: 4 }}>
            <CartesianGrid horizontal={false} stroke="var(--grid)" />
            <XAxis type="number" stroke="var(--axis)" tick={{ fontSize: 12 }}
              tickFormatter={(v) => (by === "sold" ? int(v) : `${int(v)}g`)} />
            <YAxis type="category" dataKey="name" width={190} stroke="var(--axis)" tick={{ fontSize: 12 }} interval={0} />
            <Tooltip cursor={{ fill: "rgba(255,255,255,0.06)" }}
              content={<ChartTooltip valueFormat={(v) => (by === "sold" ? t("unitsShort", { n: int(v) }) : money(v * 10000))} />} />
            <Bar dataKey="value" name={by === "sold" ? t("col.sold") : t("gold")} fill={SERIES.blue} radius={[0, 4, 4, 0]}
              barSize={18} cursor="pointer" onClick={(d) => onSelect((d.payload as { id: number }).id)} />
          </BarChart>
        </ResponsiveContainer>
      </section>

      <section className="card">
        <DataTable rows={top} columns={columns} rowKey={(r) => r.item_id} />
      </section>
    </>
  );
}
