"""Crée la trésorerie : génère une clé privée testnet et l'écrit dans .env.

Usage :  python -m backend.scripts.make_wallet
Ensuite : poster l'adresse affichée sur #help-desk pour recevoir des KAS de testnet.
"""
from backend.app import config
from backend.app.kaspa_pay import network_type, new_keypair
from kaspa import PrivateKey

env_path = config.ROOT / ".env"

if config.TREASURY_PRIVATE_KEY:
    address = PrivateKey(config.TREASURY_PRIVATE_KEY).to_address(network_type(config.NETWORK)).to_string()
    print("Une trésorerie existe déjà dans .env.")
else:
    kp = new_keypair(config.NETWORK)
    address = kp["address"]
    if env_path.exists():
        lines = [l for l in env_path.read_text(encoding="utf-8").splitlines()
                 if not l.startswith("TREASURY_PRIVATE_KEY=")]
    else:
        lines = (config.ROOT / ".env.example").read_text(encoding="utf-8").splitlines()
        lines = [l for l in lines if not l.startswith("TREASURY_PRIVATE_KEY=")]
    lines.append(f"TREASURY_PRIVATE_KEY={kp['private_key']}")
    env_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("Clé privée écrite dans .env (fichier ignoré par git, ne jamais le partager en public).")

print(f"Réseau  : {config.NETWORK}")
print(f"Adresse : {address}")
