import type { ReactNode } from "react";

interface Entry {
  name?: string | number;
  value?: number | string | (number | string)[];
  color?: string;
  dataKey?: string | number | ((obj: unknown) => unknown);
}

interface Props {
  active?: boolean;
  payload?: readonly Entry[];
  label?: string | number;
  labelFormat?: (label: string) => ReactNode;
  valueFormat?: (value: number, name: string) => ReactNode;
}

/** Tooltip escuro com marcador de cor + valor formatado (ex.: ouro). */
export function ChartTooltip({ active, payload, label, labelFormat, valueFormat }: Props) {
  if (!active || !payload?.length) return null;
  return (
    <div className="tooltip">
      {label != null && <div className="tooltip-title">{labelFormat ? labelFormat(String(label)) : label}</div>}
      {payload.map((p, i) => (
        <div className="tooltip-row" key={i}>
          <span className="swatch" style={{ background: p.color }} />
          <span className="muted">{p.name}</span>
          <strong>{valueFormat ? valueFormat(Number(p.value), String(p.name)) : String(p.value)}</strong>
        </div>
      ))}
    </div>
  );
}
