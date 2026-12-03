"""Configuração do AH Forever.

Os valores vêm do arquivo .env (copie .env.example para .env e preencha).
"""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent


def _load_env_file() -> None:
    """Lê .env simples (CHAVE=valor) sem depender de bibliotecas extras."""
    env_path = BASE_DIR / ".env"
    if not env_path.exists():
        return
    for line in env_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


_load_env_file()

# Credenciais criadas em https://develop.battle.net/access/clients
CLIENT_ID = os.getenv("BLIZZARD_CLIENT_ID", "")
CLIENT_SECRET = os.getenv("BLIZZARD_CLIENT_SECRET", "")

# Região: us (Américas) ou eu
REGION = os.getenv("REGION", "us")
LOCALE = os.getenv("LOCALE", "en_US")  # pt_BR também funciona na região us

# WoW Forever não tem realms: tem "rulesets" (modos de jogo).
# 1 = PvP, 2 = Normal, 3 = Roleplay, 4 = Hardcore, 15 = RP PvP
RULESET_ID = int(os.getenv("RULESET_ID", "2"))

# Casas de leilão a coletar (IDs separados por vírgula).
#            PvP  Normal  Hardcore  RP   RP-PvP
# Alliance   110  111     112       119  123
# Horde      113  114     115       120  124
# Blackwater 116  117     118       121  125
HOUSE_IDS = [int(x) for x in os.getenv("HOUSE_IDS", "111,117").split(",") if x.strip()]

HOUSE_NAMES = {
    110: "Alliance · PvP", 111: "Alliance · Normal", 112: "Alliance · Hardcore",
    119: "Alliance · RP", 123: "Alliance · RP PvP",
    113: "Horde · PvP", 114: "Horde · Normal", 115: "Horde · Hardcore",
    120: "Horde · RP", 124: "Horde · RP PvP",
    116: "Blackwater · PvP", 117: "Blackwater · Normal", 118: "Blackwater · Hardcore",
    121: "Blackwater · RP", 125: "Blackwater · RP PvP",
}

# Intervalo entre coletas no modo --loop (a Blizzard atualiza ~1x por hora)
POLL_MINUTES = int(os.getenv("POLL_MINUTES", "20"))

# Máximo de nomes de itens buscados por coleta (o resto fica para a próxima)
MAX_ITEM_LOOKUPS = int(os.getenv("MAX_ITEM_LOOKUPS", "800"))

DB_PATH = Path(os.getenv("DB_PATH", str(BASE_DIR / "data" / "auctions.sqlite")))
