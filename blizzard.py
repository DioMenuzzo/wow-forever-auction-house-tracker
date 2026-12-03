"""Cliente mínimo da Battle.net API para o WoW Forever."""
from __future__ import annotations

import time

import requests

import config


class BlizzardAPIError(RuntimeError):
    pass


class BlizzardClient:
    def __init__(self, client_id: str, client_secret: str, region: str = "us", locale: str = "en_US"):
        if not client_id or not client_secret:
            raise BlizzardAPIError(
                "Faltam BLIZZARD_CLIENT_ID / BLIZZARD_CLIENT_SECRET no arquivo .env "
                "(crie um cliente em https://develop.battle.net/access/clients)."
            )
        self.client_id = client_id
        self.client_secret = client_secret
        self.region = region
        self.locale = locale
        self.base_url = f"https://{region}.api.blizzard.com"
        self.session = requests.Session()
        self._token: str | None = None
        self._token_expires = 0.0

    # ---------- autenticação ----------
    def _get_token(self) -> str:
        if self._token and time.time() < self._token_expires - 60:
            return self._token
        resp = requests.post(
            "https://oauth.battle.net/token",
            data={"grant_type": "client_credentials"},
            auth=(self.client_id, self.client_secret),
            timeout=30,
        )
        if resp.status_code != 200:
            raise BlizzardAPIError(f"Falha no OAuth ({resp.status_code}): {resp.text[:200]}")
        payload = resp.json()
        self._token = payload["access_token"]
        self._token_expires = time.time() + payload.get("expires_in", 3600)
        return self._token

    def get(self, path: str, namespace: str, allow_404: bool = False, retries: int = 3):
        """GET genérico. Retorna (json, headers) ou (None, headers) em 404 permitido."""
        url = self.base_url + path
        params = {"namespace": namespace, "locale": self.locale}
        for attempt in range(retries):
            headers = {"Authorization": f"Bearer {self._get_token()}"}
            resp = self.session.get(url, params=params, headers=headers, timeout=120)
            if resp.status_code == 200:
                return resp.json(), resp.headers
            if resp.status_code == 404 and allow_404:
                return None, resp.headers
            if resp.status_code == 401:
                self._token = None  # token expirou, pega outro
                continue
            if resp.status_code in (429, 500, 502, 503, 504):
                time.sleep(2 ** attempt)
                continue
            raise BlizzardAPIError(f"GET {path} [{namespace}] -> {resp.status_code}: {resp.text[:200]}")
        raise BlizzardAPIError(f"GET {path} [{namespace}] falhou após {retries} tentativas")

    # ---------- WoW Forever ----------
    @property
    def dynamic_ns(self) -> str:
        return f"dynamic-forever-{self.region}"

    @property
    def static_ns(self) -> str:
        return f"static-forever-{self.region}"

    def auction_house_index(self, ruleset_id: int):
        # A barra final é obrigatória neste endpoint.
        data, _ = self.get(f"/data/wow/ruleset/{ruleset_id}/auctions/", self.dynamic_ns)
        return data

    def auction_house(self, ruleset_id: int, house_id: int):
        """Leilões normais (equipamentos etc.). Retorna (json, last_modified)."""
        data, headers = self.get(f"/data/wow/ruleset/{ruleset_id}/auctions/{house_id}", self.dynamic_ns)
        return data, headers.get("Last-Modified")

    def commodities(self, ruleset_id: int, house_id: int):
        """Commodities (ervas, minérios, tecidos...) — preço por unidade."""
        data, _ = self.get(
            f"/data/wow/ruleset/{ruleset_id}/auctions/{house_id}/commodities",
            self.dynamic_ns,
            allow_404=True,
        )
        return data

    def item(self, item_id: int):
        """Nome/qualidade/ícone do item. Muitos itens ainda faltam no namespace do Forever,
        então tentamos o Classic Era e o retail como reserva. Retorna (item, icon_url)."""
        for ns in (self.static_ns, f"static-classic1x-{self.region}", f"static-{self.region}"):
            data, _ = self.get(f"/data/wow/item/{item_id}", ns, allow_404=True)
            if data:
                media, _ = self.get(f"/data/wow/media/item/{item_id}", ns, allow_404=True)
                icon = None
                for asset in (media or {}).get("assets", []):
                    if asset.get("key") == "icon":
                        icon = asset.get("value")
                return data, icon
        return None, None


def make_client() -> BlizzardClient:
    return BlizzardClient(config.CLIENT_ID, config.CLIENT_SECRET, config.REGION, config.LOCALE)
