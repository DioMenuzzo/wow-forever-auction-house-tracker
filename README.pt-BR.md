# AH Forever — Painel da casa de leilões do WoW: Forever

🇺🇸 [Read in English](README.md)

Um painel local para a **casa de leilões do World of Warcraft: Forever**. Ele coleta os leilões pela
API oficial da Blizzard, guarda o histórico de preços num banco SQLite local e mostra:

- **Altas e baixas** — itens que mais subiram ou caíram nas últimas 24h e o total de ouro movimentado
- **Item** — histórico de preço (menor e mediano), quantidade à venda e vendas estimadas por dia
- **Mais vendidos** — ranking por unidades vendidas ou por ouro movimentado
- **Valuação** — preço atual vs. média do período: o que está barato para comprar e caro para vender

O front-end é **React + TypeScript** (Vite + Recharts): tema escuro, ícones dos itens, nomes na cor de
qualidade do jogo, tabelas ordenáveis, busca com sugestões e botão **português / inglês**.
Clique em qualquer item numa tabela ou gráfico para abrir o histórico dele.

![Altas e baixas](docs/movers.png)

| Histórico do item | Valuação |
|---|---|
| ![Item](docs/item.png) | ![Valuação](docs/valuation.png) |

> Os prints usam os dados de demonstração (`demo_data.py`), não preços reais do mercado.

---

## Começando

### 1. Requisitos

- **Python 3.10 ou mais novo** — no Windows, marque **"Add python.exe to PATH"** no instalador
- **Não** precisa de Node.js para usar o painel: o front já vem compilado em `frontend/dist`

### 2. Baixar e instalar

Clique em **Code → Download ZIP** nesta página (ou faça `git clone` do repositório), extraia, abra um
terminal na pasta e rode:

```bash
# Windows
py -m pip install -r requirements.txt

# macOS / Linux
python3 -m pip install -r requirements.txt
```

No Windows, também dá para dar dois cliques em `instalar.bat`.

### 3. Testar com dados de demonstração (opcional, sem credenciais)

```bash
py demo_data.py        # macOS/Linux: python3 demo_data.py
py api.py --demo       # macOS/Linux: python3 api.py --demo
```

Abra http://localhost:8000 — são 7 dias de leilões simulados. No Windows: `demo.bat`.

### 4. Pegar as credenciais da API da Blizzard (grátis)

1. Entre em https://develop.battle.net/access/clients com sua conta Battle.net
2. **Create Client** — escolha um nome único e coloque `http://localhost` em *Redirect URLs*
3. Copie o **Client ID** e o **Client Secret**
4. Crie o seu `.env` a partir do modelo e cole os dois valores:

```bash
copy .env.example .env      # macOS/Linux: cp .env.example .env
```

```ini
BLIZZARD_CLIENT_ID=seu-client-id
BLIZZARD_CLIENT_SECRET=seu-client-secret
```

> ⚠️ **Nunca envie o `.env` para o GitHub.** Ele já está no `.gitignore`. Se o seu secret vazar,
> gere um novo no portal de desenvolvedores da Battle.net.

> 💡 Se aparecer **500 INTERNAL_SERVER_ERROR** ao criar o cliente, é instabilidade do site da Blizzard:
> preencha o Redirect URL, use um nome mais único e tente de novo mais tarde.

A configuração padrão acompanha **Américas · Normal · Aliança (casa 111)** e **Blackwater Normal (117)**.
Veja [Casas de leilão](#casas-de-leilão) para acompanhar outras.

### 5. Coletar dados reais

```bash
py collector.py --houses    # confere a API e lista as casas de leilão
py collector.py --loop      # coleta a cada 20 min — deixe rodando
```

No Windows: `coletar.bat`. A Blizzard atualiza a casa de leilões mais ou menos uma vez por hora; o coletor
ignora coletas que já tem. Na primeira vez ele também busca nome e ícone de cada item (alguns minutos).

**Quanto mais tempo ligado, melhores os gráficos:** os preços aparecem na hora, as vendas estimadas
depois da segunda coleta (~1h) e as altas e baixas de 24h depois de cerca de um dia.

### 6. Abrir o painel

```bash
py api.py                   # depois abra http://localhost:8000
```

No Windows: `abrir_painel.bat`. Documentação interativa da API: http://localhost:8000/docs

---

## Configuração (`.env`)

| Variável | Padrão | Significado |
|---|---|---|
| `BLIZZARD_CLIENT_ID` / `BLIZZARD_CLIENT_SECRET` | — | suas credenciais da API |
| `REGION` | `us` | `us` (Américas) ou `eu` |
| `LOCALE` | `en_US` | idioma dos nomes dos itens (`pt_BR`, `es_MX`, …) |
| `RULESET_ID` | `2` | 1 PvP · 2 Normal · 3 RP · 4 Hardcore · 15 RP PvP |
| `HOUSE_IDS` | `111,117` | casas de leilão acompanhadas, separadas por vírgula |
| `POLL_MINUTES` | `20` | minutos entre verificações no modo `--loop` |

### Casas de leilão

|            | PvP | Normal | Hardcore | RP  | RP PvP |
|------------|-----|--------|----------|-----|--------|
| Aliança    | 110 | 111    | 112      | 119 | 123    |
| Horda      | 113 | 114    | 115      | 120 | 124    |
| Blackwater | 116 | 117    | 118      | 121 | 125    |

### Idiomas

- **Interface:** botão PT | EN no canto superior direito (a escolha fica salva no navegador). Todos os
  textos ficam em `frontend/src/i18n.tsx` — copie o bloco `en` para adicionar outro idioma.
- **Nomes dos itens:** vêm da Blizzard no idioma de `LOCALE`. Se trocar depois, limpe o cache de itens
  para os nomes serem buscados de novo (o histórico de preços continua):

  ```bash
  py -c "import sqlite3; c=sqlite3.connect('data/auctions.sqlite'); c.execute('DELETE FROM items'); c.commit()"
  ```

---

## Como funciona

```
API da Blizzard ──► collector.py ──► data/auctions.sqlite ──► api.py (FastAPI) ──► front-end React
```

| Arquivo | Função |
|---|---|
| `blizzard.py` | login OAuth e chamadas à API da Blizzard |
| `collector.py` | baixa os leilões, resume os preços por item e estima as vendas |
| `db.py` | estrutura do banco SQLite |
| `api.py` | API local em JSON (`/api/houses`, `/api/summary`, `/api/items/{id}`); serve o front compilado |
| `demo_data.py` | gera dados falsos para teste |
| `frontend/src/App.tsx` | layout, filtros, indicadores e abas |
| `frontend/src/tabs/` | uma tela por aba: `Movers`, `ItemView`, `TopSellers`, `Valuation` |
| `frontend/src/components/` | `ItemName` (ícone + cor da qualidade), `DataTable` (ordenável), `ChartTooltip` |
| `frontend/src/api.ts` | tipos TypeScript e chamadas à API |
| `frontend/src/format.ts` | formatação de ouro (g/s/c), porcentagem e datas |
| `frontend/src/i18n.tsx` | textos em inglês e português |

**Por que um coletor?** A API da Blizzard só devolve uma "foto" dos leilões ativos *agora*.
O histórico só existe porque o coletor guarda um resumo de cada foto.

**Resumo por item.** Em cada coleta são guardados o menor preço, o percentil 25, a mediana e a média
ponderadas pela quantidade e a quantidade total — não cada leilão, o que mantém o banco pequeno.

**Vendas estimadas.** A API não informa vendas. O coletor compara cada coleta com a anterior: um leilão
que sumiu sem estar perto de expirar (`time_left` diferente de `SHORT`) conta como vendido, e uma
commodity com quantidade menor conta a diferença. Leilões cancelados também entram, então trate os
números como tendência, não como valor exato.

### Endpoints da Blizzard usados

O WoW: Forever não tem realms — as casas de leilão pertencem a **rulesets**, no namespace
`dynamic-forever-{região}`.

- `GET /data/wow/ruleset/{ruleset}/auctions/` — índice das casas (a barra final é obrigatória)
- `GET /data/wow/ruleset/{ruleset}/auctions/{casa}` — leilões de itens
- `GET /data/wow/ruleset/{ruleset}/auctions/{casa}/commodities` — commodities (ervas, minérios, tecidos…)
- `GET /data/wow/item/{id}` e `/data/wow/media/item/{id}` — nome e ícone
  (`static-forever-{região}`, com reserva nos namespaces do Classic Era e do retail)

### Particularidades conhecidas

- A API do Forever **não tem documentação oficial**; os endpoints foram mapeados pela comunidade e
  podem mudar. Se algo quebrar, o ponto a ajustar é o `blizzard.py`.
- Todas as rulesets retornam as mesmas 15 casas; por isso o coletor consulta uma ruleset e escolhe as casas pelo ID.
- Muitos itens ainda não existem em `static-forever`; nesses casos o nome vem de outro namespace ou aparece como "Item 12345".

---

## Editando o front-end

Precisa do **Node.js 20 ou mais novo**.

```bash
cd frontend
npm install
npm run dev       # http://localhost:5173, recarrega a cada alteração
```

Deixe `py api.py` rodando em outro terminal — o Vite repassa as chamadas `/api` para a porta 8000.
Quando terminar, `npm run build` gera de novo a pasta `frontend/dist`, que o `api.py` serve.

---

## Aviso

Este é um projeto independente de fã, sem afiliação ou endosso da Blizzard Entertainment.
World of Warcraft e Blizzard Entertainment são marcas comerciais ou registradas da Blizzard
Entertainment, Inc. Os dados de leilões vêm da API Battle.net da Blizzard e estão sujeitos aos
Termos de Uso da API de Desenvolvedores da Blizzard; o banco coletado fica só no seu computador e
não faz parte deste repositório.
