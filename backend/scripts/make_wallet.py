"""Crée la trésorerie : génère une clé privée testnet et l'écrit dans .env.

Usage :
    python -m backend.scripts.make_wallet          affiche l'adresse (la crée si elle n'existe pas)
    python -m backend.scripts.make_wallet --new    remplace la trésorerie par une nouvelle

Avec --new, l'ancienne clé reste dans .env en commentaire (# OLD_TREASURY_PRIVATE_KEY=...),
au cas où des fonds arriveraient encore sur l'ancienne adresse.
Ensuite : donner l'adresse affichée à un mentor ou au faucet pour recevoir des KAS de testnet,
puis redémarrer le serveur pour qu'il utilise la nouvelle clé.
"""
import sys

from kaspa import PrivateKey

from backend.app import config
from backend.app.kaspa_pay import network_type, new_keypair

env_path = config.ROOT / ".env"
KEY = "TREASURY_PRIVATE_KEY="
force_new = "--new" in sys.argv

if config.TREASURY_PRIVATE_KEY and not force_new:
    address = PrivateKey(config.TREASURY_PRIVATE_KEY).to_address(network_type(config.NETWORK)).to_string()
    print("Une trésorerie existe déjà dans .env (ajouter --new pour en créer une autre).")
else:
    kp = new_keypair(config.NETWORK)
    address = kp["address"]
    source = env_path if env_path.exists() else config.ROOT / ".env.example"
    lines = []
    for line in source.read_text(encoding="utf-8").splitlines():
        if line.startswith(KEY):
            if line[len(KEY):].strip():
                lines.append("# OLD_" + line)   # on garde l'ancienne clé, désactivée
        else:
            lines.append(line)
    lines.append(KEY + kp["private_key"])
    env_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("Nouvelle clé privée écrite dans .env (fichier ignoré par git, ne jamais le partager en public).")

print(f"Réseau  : {config.NETWORK}")
print(f"Adresse : {address}")
