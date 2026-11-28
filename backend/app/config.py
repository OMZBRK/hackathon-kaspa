"""Configuration lue depuis le fichier .env (voir .env.example)."""
import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")

SOMPI_PER_KAS = 100_000_000  # 1 KAS = 10^8 sompi (plus petite unité)


def _kas(name: str, default: str) -> int:
    """Lit un montant en KAS dans l'env et le renvoie en sompi (entier)."""
    return round(float(os.getenv(name, default)) * SOMPI_PER_KAS)


NETWORK = os.getenv("KASPA_NETWORK", "testnet-10")
TREASURY_PRIVATE_KEY = os.getenv("TREASURY_PRIVATE_KEY", "").strip()
KASPA_RPC_URL = os.getenv("KASPA_RPC_URL", "").strip()

REWARD_SOMPI = _kas("REWARD_KAS", "1.0")
PAYOUT_THRESHOLD_SOMPI = _kas("PAYOUT_THRESHOLD_KAS", "1.0")
HUMANS_PER_TASK = int(os.getenv("HUMANS_PER_TASK", "1"))
CONFIDENCE_THRESHOLD = float(os.getenv("CONFIDENCE_THRESHOLD", "0.75"))
DEMO_FIRST_TASK = os.getenv("DEMO_FIRST_TASK", "expert-6b").strip()
PUBLIC_URL = os.getenv("PUBLIC_URL", "").strip().rstrip("/")
# Anti-vidage de la trésorerie : inscriptions max par IP et par minute (un partage de connexion = 1 IP)
NEW_WORKERS_PER_IP_PER_MIN = int(os.getenv("NEW_WORKERS_PER_IP_PER_MIN", "8"))

EXPLORER_TX = "https://tn10.kaspa.stream/transactions/"  # explorer-tn10.kaspa.org était en panne le jour J
FRONTEND_DIR = ROOT / "frontend"
DEMO_TASKS_FILE = ROOT / "backend" / "demo_tasks.json"
