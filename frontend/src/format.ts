import type { ItemInfo, Quality } from "./api";

/** Locale dos números e datas; trocado pelo seletor de idioma (i18n.tsx). */
let LOCALE = "pt-BR";
export const setNumberLocale = (l: string) => {
  LOCALE = l;
};
const DECIMAL = () => (LOCALE.startsWith("pt") ? "," : ".");

/** 1234567 cobre -> "123g 45s" */
export function money(copper: number | null | undefined): string {
  if (copper == null || Number.isNaN(copper)) return "—";
  const c = Math.round(copper);
  const g = Math.floor(c / 10000);
  const s = Math.floor((c % 10000) / 100);
  const r = c % 100;
  if (g) return `${g.toLocaleString(LOCALE)}g ${String(s).padStart(2, "0")}s`;
  if (s) return `${s}s ${String(r).padStart(2, "0")}c`;
  return `${r}c`;
}

export function pct(x: number | null | undefined, digits = 1): string {
  if (x == null || !Number.isFinite(x)) return "—";
  const v = (x * 100).toFixed(digits).replace(".", DECIMAL());
  return x > 0 ? `+${v}%` : `${v}%`;
}

export const int = (n: number) => Math.round(n).toLocaleString(LOCALE);
export const decimal = (n: number, digits = 2) => n.toLocaleString(LOCALE, { maximumFractionDigits: digits });

const TZ = "America/Sao_Paulo";
export const dateTime = (iso: string) =>
  new Date(iso).toLocaleString(LOCALE, { timeZone: TZ, day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit" });
export const shortDate = (iso: string) =>
  new Date(iso).toLocaleDateString(LOCALE, { timeZone: TZ, day: "2-digit", month: "2-digit" });
export const dayLabel = (day: string) => {
  const [, m, d] = day.split("-");
  return LOCALE.startsWith("pt") ? `${d}/${m}` : `${m}/${d}`;
};

/** "há 5 min" / "5 min ago" — recebe a função de tradução. */
export function ago(iso: string, t: (k: "ago.min" | "ago.h" | "ago.d", v: { n: number }) => string): string {
  const min = (Date.now() - new Date(iso).getTime()) / 60000;
  if (min < 90) return t("ago.min", { n: Math.max(0, Math.round(min)) });
  if (min < 48 * 60) return t("ago.h", { n: Math.round(min / 60) });
  return t("ago.d", { n: Math.round(min / 1440) });
}

/** Cores de qualidade do jogo, usadas só no nome do item. */
export const QUALITY_COLOR: Record<Quality, string> = {
  POOR: "#9d9d9d",
  COMMON: "#ffffff",
  UNCOMMON: "#1eff00",
  RARE: "#0070dd",
  EPIC: "#a335ee",
  LEGENDARY: "#ff8000",
  ARTIFACT: "#e6cc80",
  HEIRLOOM: "#00ccff",
};

export const itemName = (i: ItemInfo) => i.name || `Item ${i.item_id}`;
export const qualityColor = (q: Quality | null) => (q ? QUALITY_COLOR[q] ?? "#efefef" : "#efefef");

/** Cores dos gráficos (modo escuro): azul e laranja para séries, vermelho para "acima". */
export const SERIES = { blue: "#338ced", orange: "#e76624", red: "#eb6263" };

/** Um tick por dia (o primeiro ponto de cada dia), para não repetir datas no eixo. */
export function dayTicks<T extends { t: string }>(data: T[], maxTicks = 10): string[] {
  const seen = new Set<string>();
  const ticks: string[] = [];
  for (const d of data) {
    const day = shortDate(d.t);
    if (!seen.has(day)) {
      seen.add(day);
      ticks.push(d.t);
    }
  }
  const step = Math.ceil(ticks.length / maxTicks);
  return ticks.filter((_, i) => i % step === 0);
}
