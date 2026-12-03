import { createContext, useContext, useEffect, useState, type ReactNode } from "react";
import { setNumberLocale } from "./format";

export type Lang = "pt" | "en";

/** Todos os textos do app. Para adicionar um idioma, copie o bloco "en" e traduza. */
const DICT = {
  pt: {
    subtitle: "Casa de leilões do WoW: Forever",
    house: "Casa",
    period: "Período",
    minSales: "Mín. de vendas",
    minSalesHint: "Esconde itens com pouco movimento nos rankings (preços muito ruidosos)",
    "period.1": "24 horas",
    "period.7": "7 dias",
    "period.30": "30 dias",
    "period.all": "Tudo",
    "tab.movers": "📈 Altas e baixas",
    "tab.item": "🔎 Item",
    "tab.top": "🏆 Mais vendidos",
    "tab.value": "⚖️ Valuação",
    loading: "atualizando…",
    loadError: "Não consegui carregar os dados:",
    loadErrorHint: "Confira se a API está rodando (python api.py) e se o coletor já gravou alguma coleta.",
    "kpi.lastUpdate": "Última coleta · {house}",
    "kpi.listed": "Itens à venda",
    "kpi.auctions": "{n} anúncios",
    "kpi.sold": "Itens vendidos ({period})",
    "kpi.estimate": "estimativa",
    "kpi.gold": "Ouro movimentado ({period})",
    "kpi.snapshots": "{n} coletas no período",
    footer:
      "Preços por unidade. Vendas são estimadas: leilões que sumiram entre duas coletas sem estar expirando (cancelamentos também entram). Dados: Blizzard Battle.net API.",
    noData: "Sem dados.",
    "ago.min": "há {n} min",
    "ago.h": "há {n} h",
    "ago.d": "há {n} dias",
    "col.item": "Item",
    "col.price": "Preço atual",
    "col.price24": "Há 24h",
    "col.change": "Variação",
    "col.sold": "Vendidos",
    "col.volume": "Ouro movimentado",
    "col.avg": "Média do período",
    "col.status": "Situação",
    "col.now": "Atual",
    "col.mean": "Média",
    "col.diff": "Diferença",
    "movers.needData": "Precisa de pelo menos ~24h de coletas para calcular altas e baixas.",
    "movers.up": "▲ Maiores altas (24h)",
    "movers.down": "▼ Maiores baixas (24h)",
    "movers.gold": "Ouro movimentado",
    "movers.goldHint": "Soma das vendas estimadas em cada bloco de tempo.",
    gold: "Ouro",
    "item.none": "Nenhum item nesta casa ainda.",
    "item.change24": "{pct} em 24h",
    "item.priceNow": "Menor preço agora",
    "item.avg": "Média ({period})",
    "item.high": "Alta do período",
    "item.low": "Baixa do período",
    "item.sold": "Vendidos no período",
    "item.priceChart": "Preço por unidade",
    "item.min": "Menor preço",
    "item.median": "Preço mediano",
    "item.qtyChart": "Quantidade à venda",
    "item.units": "Unidades",
    "item.salesChart": "Vendas estimadas por dia",
    "item.soldUnits": "Vendidas",
    "item.search": "Buscar item pelo nome ou ID…",
    unitsShort: "{n} un.",
    "top.none": "Ainda sem vendas estimadas: precisa de pelo menos duas coletas seguidas.",
    "top.sortBy": "Ordenar por",
    "top.byUnits": "Unidades vendidas",
    "top.byGold": "Ouro movimentado",
    "top.titleUnits": "Top 20 — unidades vendidas",
    "top.titleGold": "Top 20 — ouro movimentado",
    "value.none": "Poucos dados ainda. Deixe o coletor rodando por algumas horas.",
    "value.lead":
      "Compara o **menor preço atual** com a **média do menor preço** nos últimos {period}. Negativo = mais barato que o normal (bom para comprar); positivo = mais caro (bom para vender).",
    "value.buy": "Oportunidades de compra",
    "value.sell": "Bons para vender",
    "value.chart": "Distância da média — 25 itens mais vendidos",
    "value.below": "abaixo da média",
    "value.above": "acima da média",
    "value.vsAvg": "vs. média",
    "value.cheap": "▼ Barato",
    "value.fair": "● Justo",
    "value.pricey": "▲ Caro",
    "value.csv": "Baixar tabela completa (CSV · {n} itens)",
  },
  en: {
    subtitle: "WoW: Forever auction house",
    house: "House",
    period: "Period",
    minSales: "Min. sales",
    minSalesHint: "Hides low-volume items from rankings (their prices are noisy)",
    "period.1": "24 hours",
    "period.7": "7 days",
    "period.30": "30 days",
    "period.all": "All",
    "tab.movers": "📈 Movers",
    "tab.item": "🔎 Item",
    "tab.top": "🏆 Best sellers",
    "tab.value": "⚖️ Valuation",
    loading: "updating…",
    loadError: "Couldn't load the data:",
    loadErrorHint: "Check that the API is running (python api.py) and that the collector has saved at least one snapshot.",
    "kpi.lastUpdate": "Last snapshot · {house}",
    "kpi.listed": "Items listed",
    "kpi.auctions": "{n} auctions",
    "kpi.sold": "Items sold ({period})",
    "kpi.estimate": "estimate",
    "kpi.gold": "Gold traded ({period})",
    "kpi.snapshots": "{n} snapshots in period",
    footer:
      "Prices are per unit. Sales are estimated: auctions that disappeared between two snapshots while not about to expire (cancellations count too). Data: Blizzard Battle.net API.",
    noData: "No data.",
    "ago.min": "{n} min ago",
    "ago.h": "{n} h ago",
    "ago.d": "{n} days ago",
    "col.item": "Item",
    "col.price": "Current price",
    "col.price24": "24h ago",
    "col.change": "Change",
    "col.sold": "Sold",
    "col.volume": "Gold traded",
    "col.avg": "Period average",
    "col.status": "Status",
    "col.now": "Now",
    "col.mean": "Average",
    "col.diff": "Difference",
    "movers.needData": "At least ~24h of snapshots are needed to compute movers.",
    "movers.up": "▲ Top gainers (24h)",
    "movers.down": "▼ Top losers (24h)",
    "movers.gold": "Gold traded",
    "movers.goldHint": "Sum of estimated sales in each time bucket.",
    gold: "Gold",
    "item.none": "No items in this house yet.",
    "item.change24": "{pct} in 24h",
    "item.priceNow": "Lowest price now",
    "item.avg": "Average ({period})",
    "item.high": "Period high",
    "item.low": "Period low",
    "item.sold": "Sold in period",
    "item.priceChart": "Price per unit",
    "item.min": "Lowest price",
    "item.median": "Median price",
    "item.qtyChart": "Quantity listed",
    "item.units": "Units",
    "item.salesChart": "Estimated sales per day",
    "item.soldUnits": "Sold",
    "item.search": "Search item by name or ID…",
    unitsShort: "{n} units",
    "top.none": "No estimated sales yet: at least two consecutive snapshots are needed.",
    "top.sortBy": "Sort by",
    "top.byUnits": "Units sold",
    "top.byGold": "Gold traded",
    "top.titleUnits": "Top 20 — units sold",
    "top.titleGold": "Top 20 — gold traded",
    "value.none": "Not enough data yet. Leave the collector running for a few hours.",
    "value.lead":
      "Compares the **current lowest price** with the **average lowest price** over the last {period}. Negative = cheaper than usual (good to buy); positive = pricier (good to sell).",
    "value.buy": "Buying opportunities",
    "value.sell": "Good to sell",
    "value.chart": "Distance from average — 25 best-selling items",
    "value.below": "below average",
    "value.above": "above average",
    "value.vsAvg": "vs. average",
    "value.cheap": "▼ Cheap",
    "value.fair": "● Fair",
    "value.pricey": "▲ Pricey",
    "value.csv": "Download full table (CSV · {n} items)",
  },
} as const;

export type TKey = keyof (typeof DICT)["pt"];
export type T = (key: TKey, vars?: Record<string, string | number>) => string;

const STORAGE_KEY = "ah-forever-lang";

function initialLang(): Lang {
  try {
    const saved = localStorage.getItem(STORAGE_KEY);
    if (saved === "pt" || saved === "en") return saved;
  } catch {
    /* navegador sem localStorage */
  }
  return navigator.language?.toLowerCase().startsWith("pt") ? "pt" : "en";
}

interface Ctx {
  lang: Lang;
  setLang: (l: Lang) => void;
  t: T;
}

const I18nContext = createContext<Ctx | null>(null);

export function LanguageProvider({ children }: { children: ReactNode }) {
  const [lang, setLangState] = useState<Lang>(initialLang);
  setNumberLocale(lang === "pt" ? "pt-BR" : "en-US");

  useEffect(() => {
    document.documentElement.lang = lang === "pt" ? "pt-BR" : "en";
  }, [lang]);

  const setLang = (l: Lang) => {
    setLangState(l);
    try {
      localStorage.setItem(STORAGE_KEY, l);
    } catch {
      /* ignora */
    }
  };

  const t: T = (key, vars) => {
    let text: string = DICT[lang][key] ?? DICT.pt[key] ?? key;
    for (const [k, v] of Object.entries(vars ?? {})) text = text.replaceAll(`{${k}}`, String(v));
    return text;
  };

  return <I18nContext.Provider value={{ lang, setLang, t }}>{children}</I18nContext.Provider>;
}

export function useI18n(): Ctx {
  const ctx = useContext(I18nContext);
  if (!ctx) throw new Error("useI18n precisa estar dentro de <LanguageProvider>");
  return ctx;
}

/** Converte **negrito** do dicionário em <strong>. */
export function RichText({ text }: { text: string }) {
  return (
    <>
      {text.split(/(\*\*[^*]+\*\*)/g).map((part, i) =>
        part.startsWith("**") ? <strong key={i}>{part.slice(2, -2)}</strong> : <span key={i}>{part}</span>,
      )}
    </>
  );
}

/** Seletor PT | EN para o topo da página. */
export function LanguageSwitch() {
  const { lang, setLang } = useI18n();
  return (
    <div className="segmented lang-switch" role="radiogroup" aria-label="Idioma / Language">
      {(["pt", "en"] as const).map((l) => (
        <button key={l} role="radio" aria-checked={lang === l} className={lang === l ? "active" : ""} onClick={() => setLang(l)}>
          {l.toUpperCase()}
        </button>
      ))}
    </div>
  );
}
