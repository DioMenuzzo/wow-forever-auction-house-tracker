# AH Forever: painel da casa de leilões do WoW Forever

🇺🇸 [Read in English](README.md)

O AH Forever acompanha a casa de leilões do **World of Warcraft: Forever** no seu próprio computador.
Ele coleta os anúncios pela API oficial da Blizzard, guarda o histórico de preços num banco local e
mostra tudo num painel com quatro visões:

- **Altas e baixas:** os itens que mais subiram ou caíram nas últimas 24 horas e o total de ouro movimentado
- **Item:** histórico de preço (menor e mediano), quantidade à venda e vendas estimadas por dia
- **Mais vendidos:** ranking por unidades vendidas ou por ouro movimentado
- **Valuação:** preço atual comparado com a média do período, para achar o que está barato para comprar e o que vale vender

O painel é feito em React e TypeScript. Tem tema escuro, ícones dos itens, nomes na cor de qualidade do
jogo, tabelas ordenáveis, busca com sugestões e botão para trocar entre português e inglês.
Clique em qualquer item numa tabela ou gráfico para abrir o histórico dele.

![Altas e baixas](docs/movers.png)

| Histórico do item | Valuação |
|---|---|
| ![Item](docs/item.png) | ![Valuação](docs/valuation.png) |

<sub>Os prints usam os dados de demonstração, não preços reais do mercado.</sub>

## Créditos

A ideia deste projeto veio do **SoftwareWithNick** e do vídeo
[Your First Data Project: Pull Real WoW Data With Python](https://www.youtube.com/watch?v=71qHjolZFqc).
Se você quer aprender a trabalhar com a API do WoW desde o começo, vale conhecer o canal dele:
[youtube.com/@softwarewithnick](https://www.youtube.com/@softwarewithnick).

---

## Começando

### 1. Instale o Python

Você precisa do **Python 3.10 ou mais novo**, em [python.org](https://www.python.org/downloads/).
No Windows, marque **"Add python.exe to PATH"** na primeira tela do instalador.

Não precisa de Node.js para usar o app, porque o painel já vem pronto.

### 2. Baixe e instale

Clique em **Code → Download ZIP** nesta página (ou faça `git clone` do repositório) e extraia.
Depois instale as bibliotecas do Python:

- **Windows:** dois cliques em `instalar.bat`
- **macOS / Linux:** abra um terminal na pasta e rode `python3 -m pip install -r requirements.txt`

### 3. Abra o app

- **Windows:** dois cliques em `AH Forever.bat`
- **macOS / Linux:** `python3 launcher.pyw`

Abre uma janelinha de controle. Ela liga o servidor do painel e o coletor de dados em segundo plano,
mostra o que eles estão fazendo e tem um botão **Abrir painel**. Ao fechar a janela, tudo é desligado.
No Windows, o botão **Criar atalho na área de trabalho** coloca um ícone na sua área de trabalho.

![Janela de controle](docs/launcher.png)

Quer conhecer antes de configurar? Marque **Usar dados de demonstração** para carregar sete dias de leilões simulados.

### 4. Coloque suas credenciais da API da Blizzard (grátis)

1. Entre em [develop.battle.net/access/clients](https://develop.battle.net/access/clients) com sua conta Battle.net
2. Clique em **Create Client**, escolha um nome único e coloque `http://localhost` em *Redirect URLs*
3. Copie o **Client ID** e o **Client Secret**
4. No app, clique em **Editar .env**, cole os dois valores e salve:

```ini
BLIZZARD_CLIENT_ID=seu-client-id
BLIZZARD_CLIENT_SECRET=seu-client-secret
```

5. Clique em **Ligar** no cartão do coletor de dados (ou só abra o app de novo).

> ⚠️ **Nunca envie o seu `.env` para o GitHub.** Ele já está no `.gitignore`. Se o seu secret vazar,
> gere um novo no portal de desenvolvedores da Battle.net.

> 💡 Se o portal mostrar **500 INTERNAL_SERVER_ERROR** ao criar o cliente, o problema é do lado da
> Blizzard. Preencha o Redirect URL, tente um nome mais único ou tente de novo mais tarde.

### 5. Deixe rodando

A Blizzard atualiza a casa de leilões mais ou menos uma vez por hora, e o coletor verifica a cada 20 minutos.
Na primeira vez ele também baixa o nome e o ícone de cada item, o que leva alguns minutos.

Quanto mais tempo ligado, mais o painel mostra. Os preços aparecem na hora, as vendas estimadas depois
da segunda coleta (cerca de uma hora) e as altas e baixas de 24h depois de mais ou menos um dia.

#### Deixe o computador ligado

O coletor só funciona com o computador ligado e a janela de controle aberta. Os períodos sem coleta
têm dois efeitos:

- **Os preços continuam certos**, mas os gráficos ficam sem pontos nas horas em que o app estava desligado.
- **As vendas não são estimadas em intervalos longos.** Se passarem mais de 3 horas entre duas coletas,
  o coletor não consegue saber quais leilões foram vendidos e quais expiraram, então ele pula esse
  intervalo. Os mais vendidos e o ouro movimentado vão refletir só as horas em que o app estava rodando.

Para ter dados contínuos, deixe o coletor num computador que fique sempre ligado, como um PC de casa.
Se for usar um computador do trabalho, confira se é permitido deixar um programa rodando em segundo plano.

---

## Configurações (`.env`)

| Variável | Padrão | O que faz |
|---|---|---|
| `BLIZZARD_CLIENT_ID`, `BLIZZARD_CLIENT_SECRET` | | suas credenciais da API |
| `REGION` | `us` | `us` (Américas) ou `eu` |
| `LOCALE` | `en_US` | idioma dos nomes dos itens (`pt_BR`, `es_MX`, …) |
| `RULESET_ID` | `2` | 1 PvP, 2 Normal, 3 RP, 4 Hardcore, 15 RP PvP |
| `HOUSE_IDS` | `111,117` | casas de leilão acompanhadas, separadas por vírgula |
| `POLL_MINUTES` | `20` | minutos entre cada verificação |

Por padrão o app acompanha as casas da **Aliança** e da **Blackwater** do modo **Normal** nas Américas.

### Casas de leilão

|            | PvP | Normal | Hardcore | RP  | RP PvP |
|------------|-----|--------|----------|-----|--------|
| Aliança    | 110 | 111    | 112      | 119 | 123    |
| Horda      | 113 | 114    | 115      | 120 | 124    |
| Blackwater | 116 | 117    | 118      | 121 | 125    |

### Idiomas

Os botões **PT/EN** no app e no painel trocam o idioma da interface, e a escolha fica salva. Todos os
textos do painel ficam em `frontend/src/i18n.tsx`; para acrescentar outro idioma, basta copiar o bloco
`en` e traduzir.

Os nomes dos itens vêm da Blizzard no idioma de `LOCALE`. Se você trocar depois, limpe o cache de itens
para os nomes serem baixados de novo (o histórico de preços continua):

```bash
py -c "import sqlite3; c=sqlite3.connect('data/auctions.sqlite'); c.execute('DELETE FROM items'); c.commit()"
```

### Levando os dados para outro computador

Todo o histórico fica num único arquivo, `data/auctions.sqlite`. Para levá-lo:

1. No computador antigo, **feche a janela de controle**. Enquanto o app roda, dados recentes ainda
   podem estar em arquivos temporários ao lado do banco (`auctions.sqlite-wal` e `auctions.sqlite-shm`);
   ao fechar o app, tudo é juntado no arquivo principal.
2. Copie a **pasta `data`** e o seu **arquivo `.env`**.
3. No computador novo, instale o AH Forever como explicado acima.
4. Cole a pasta `data` e o arquivo `.env` dentro da pasta do projeto, ao lado do `launcher.pyw`.
5. Abra o app. O painel mostra todo o histórico e o coletor continua de onde parou.

O seu `.env` funciona em qualquer computador, porque as chaves são da sua conta Battle.net. **Não colete
em dois computadores ao mesmo tempo:** cada um cria o seu próprio histórico, e depois não dá para juntar
os dois facilmente.

### Usando sem a janela de controle

Tudo o que a janela faz também pode ser feito pelo terminal (no macOS/Linux, use `python3` no lugar de `py`):

```bash
py collector.py --houses    # testa a conexão com a API e lista as casas de leilão
py collector.py --loop      # coleta sem parar
py api.py                   # abre o painel em http://localhost:8000
py demo_data.py             # cria os dados de demonstração
py api.py --demo            # abre o painel com os dados de demonstração
```

---

## Como funciona

```
API da Blizzard  →  collector.py  →  data/auctions.sqlite  →  api.py (FastAPI)  →  painel em React
```

| Arquivo | Função |
|---|---|
| `launcher.pyw` | a janela de controle (Tkinter, que já vem com o Python) |
| `blizzard.py` | login na Battle.net e chamadas à API |
| `collector.py` | baixa os leilões, resume os preços por item e estima as vendas |
| `db.py` | estrutura do banco de dados (SQLite) |
| `api.py` | API local em JSON que também entrega o painel; documentação em http://localhost:8000/docs |
| `demo_data.py` | cria dados falsos para teste |
| `frontend/src/` | o painel em React + TypeScript (`tabs/` tem um arquivo por visão) |

**Por que um coletor?** A API da Blizzard só devolve os leilões que estão anunciados agora, sem histórico.
O histórico deste app existe porque o coletor guarda um resumo de cada coleta.

**O que é guardado.** Para cada item, em cada coleta, ficam salvos o menor preço, a mediana e a média
(ponderadas pela quantidade) e a quantidade total à venda. Os leilões individuais não são guardados, o
que mantém o banco pequeno.

**Vendas estimadas.** A API não informa o que foi vendido. O coletor compara cada coleta com a anterior.
Um leilão que sumiu enquanto ainda tinha tempo sobrando conta como vendido, e quando a quantidade de uma
commodity cai, a diferença conta como vendida. Leilões cancelados também entram na conta, então leia
esses números como tendência e não como valor exato.

### Endpoints da Blizzard

O WoW Forever não tem realms. As casas de leilão pertencem a **rulesets**, no namespace `dynamic-forever-{região}`.

- `GET /data/wow/ruleset/{ruleset}/auctions/` lista as casas de leilão (a barra no final é obrigatória)
- `GET /data/wow/ruleset/{ruleset}/auctions/{casa}` traz os leilões de itens
- `GET /data/wow/ruleset/{ruleset}/auctions/{casa}/commodities` traz as commodities, como ervas, minérios e tecidos
- `GET /data/wow/item/{id}` e `/data/wow/media/item/{id}` trazem nomes e ícones de `static-forever-{região}`,
  usando os namespaces do Classic Era e do retail como reserva

### Bom saber

- A API do Forever não tem documentação oficial. Esses endpoints foram mapeados pela comunidade e podem
  mudar. Se algo parar de funcionar, o lugar para olhar é o `blizzard.py`.
- Todas as rulesets devolvem as mesmas 15 casas de leilão, então o coletor consulta uma ruleset só e escolhe as casas pelo número.
- Muitos itens ainda não existem na base de itens do Forever. O nome deles vem de outro namespace ou aparece como "Item 12345".

---

## Alterando o painel

Você vai precisar do **Node.js 20 ou mais novo**.

```bash
cd frontend
npm install
npm run dev       # http://localhost:5173, recarrega a cada alteração
```

Deixe `py api.py` rodando em outro terminal, porque o servidor de desenvolvimento repassa as chamadas `/api` para ele.
Quando terminar, `npm run build` atualiza a pasta `frontend/dist`, que é o que o app usa.

---

## Objetivos futuros

Ideias para as próximas versões:

- [ ] **Limpeza do banco de dados:** manter os dados por hora das últimas semanas e resumir o histórico mais antigo em um registro por dia, para o banco continuar pequeno e o período "Tudo" continuar rápido
- [ ] **Botões de exportar e importar** na janela de controle, para levar o histórico coletado para outro computador com segurança
- [ ] **Alertas de preço:** receber um aviso quando um item ficar abaixo de um preço que você escolher

---

## Aviso

Este é um projeto independente, feito por fã. Ele não tem ligação nem endosso da Blizzard Entertainment.
World of Warcraft e Blizzard Entertainment são marcas comerciais ou registradas da Blizzard
Entertainment, Inc. Os dados de leilões vêm da API Battle.net da Blizzard e estão sujeitos aos Termos de
Uso da API de Desenvolvedores da Blizzard. Os dados que você coleta ficam no seu computador e não fazem
parte deste repositório.
