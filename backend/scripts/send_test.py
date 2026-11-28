"""Test de bout en bout du paiement Kaspa, sans le serveur web.

Usage :  python -m backend.scripts.send_test [montant_en_KAS]

Ce que fait le script :
1. se connecte à testnet-10 et affiche le solde de la trésorerie ;
2. affiche le tableau KIP-9 (masse de stockage selon le montant) ;
3. paie une adresse neuve avec des IDs de tâches dans le payload ;
4. affiche les événements bruts "pending" puis "maturity" avec leurs délais.
"""
import asyncio
import json
import sys
import time

from backend.app import config
from backend.app.kaspa_pay import KaspaPay, new_keypair, storage_mass_table


async def main() -> None:
    amount = round(float(sys.argv[1]) * config.SOMPI_PER_KAS) if len(sys.argv) > 1 else config.PAYOUT_THRESHOLD_SOMPI
    if not config.TREASURY_PRIVATE_KEY:
        sys.exit("Pas de TREASURY_PRIVATE_KEY : lancer d'abord  python -m backend.scripts.make_wallet")

    t0 = {"submit": 0.0}
    seen = asyncio.Event()
    mature = asyncio.Event()

    def on_event(etype: str, txid: str, record: dict) -> None:
        dt = time.time() - t0["submit"]
        print(f"\n[{dt:6.2f} s après l'envoi] événement {etype!r} pour {txid}")
        print(json.dumps(record, indent=1, default=str)[:1500])
        (seen if etype == "pending" else mature if etype == "maturity" else asyncio.Event()).set()

    pay = KaspaPay(config.NETWORK, config.TREASURY_PRIVATE_KEY, config.KASPA_RPC_URL, on_event)
    await pay.start()
    print("Nœud        :", pay.node_url)
    print("Trésorerie  :", pay.address.to_string())
    await asyncio.sleep(2)  # laisse arriver la première notification de solde
    print("Solde (sompi):", pay.balance())

    print("\nKIP-9, masse de stockage d'un paiement (limite standard = masse max) :")
    for row in storage_mass_table(config.NETWORK):
        print(f"  {row['kas']:>5} KAS -> {row['storage_mass']:>9}  {'ok' if row['standard'] else 'NON STANDARD'}")

    if pay.balance()["mature"] < amount:
        print("\nSolde insuffisant : poster l'adresse de trésorerie sur #help-desk pour recevoir des KAS.")
        await pay.stop()
        return

    dest = new_keypair(config.NETWORK)["address"]
    payload = b'pohw:1:{"w":"test","t":["t-demo-1","t-demo-2"]}'
    print(f"\nPaiement de {amount / config.SOMPI_PER_KAS} KAS vers {dest}")
    t0["submit"] = time.time()
    res = await pay.payout(dest, amount, payload)
    print("Soumis :", res)
    print("Explorateur :", config.EXPLORER_TX + res["txid"])

    try:
        await asyncio.wait_for(mature.wait(), 60)
    except asyncio.TimeoutError:
        print("Pas d'événement 'maturity' en 60 s (pending vu : %s)" % seen.is_set())
    await pay.stop()


asyncio.run(main())
