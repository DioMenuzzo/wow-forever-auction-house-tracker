// Tipos e chamadas da API Python (api.py)

export type Quality = "POOR" | "COMMON" | "UNCOMMON" | "RARE" | "EPIC" | "LEGENDARY" | "ARTIFACT" | "HEIRLOOM";

export interface House {
  id: number;
  name: string;
  snapshots: number;
  last: string;
}

export interface ItemInfo {
  item_id: number;
  name: string | null;
  quality: Quality | null;
  icon: string | null;
}

/** Linha do resumo: um item na casa de leilão. Preços em cobre, por unidade. */
export interface ItemRow extends ItemInfo {
  price: number | null; // menor preço agora
  median: number | null; // preço mediano agora
  qty: number; // unidades à venda agora
  avg: number | null; // média do menor preço no período
  high: number | null;
  low: number | null;
  presence: number; // em quantas coletas o item apareceu
  sold: number; // unidades vendidas (estimativa) no período
  volume: number; // ouro movimentado (cobre) no período
  price_24h: number | null;
  change_24h: number | null; // -0.1 = caiu 10%
  vs_avg: number | null; // -0.2 = 20% abaixo da média
}

export interface Summary {
  last_update: string;
  snapshots: number;
  items_listed: number;
  auctions: number;
  sold_total: number;
  gold_total: number;
  volume: { t: string; gold: number }[];
  items: ItemRow[];
}

export interface HistoryPoint {
  t: string;
  min: number | null;
  median: number | null;
  qty: number;
  auctions: number;
}

export interface ItemHistory {
  item: ItemInfo & { item_class?: string | null };
  history: HistoryPoint[];
  daily_sales: { day: string; qty: number; gold: number }[];
}

async function get<T>(path: string): Promise<T> {
  const res = await fetch(path);
  if (!res.ok) {
    let detail = res.statusText;
    try {
      detail = (await res.json()).detail ?? detail;
    } catch {
      /* resposta sem JSON */
    }
    throw new Error(detail);
  }
  return res.json() as Promise<T>;
}

export const api = {
  houses: () => get<House[]>("/api/houses"),
  summary: (house: number, days: number) => get<Summary>(`/api/summary?house=${house}&days=${days}`),
  item: (id: number, house: number, days: number) =>
    get<ItemHistory>(`/api/items/${id}?house=${house}&days=${days}`),
};
