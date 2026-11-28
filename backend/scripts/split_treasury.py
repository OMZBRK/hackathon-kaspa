"""Découpe la trésorerie en plusieurs UTXO, pour payer plusieurs travailleurs sans attendre.

Pourquoi : une transaction consomme des UTXO entiers et rend la monnaie dans un NOUVEL UTXO,
qui n'est réutilisable qu'une fois mature (~10 s). Avec un seul gros UTXO, les paiements
passent donc un par un, à ~10 s d'intervalle. Avec N UTXO, N paiements peuvent partir à la suite.

Usage :  python -m backend.scripts.split_treasury [nombre=10] [KAS_par_utxo=5]

La trésorerie s'envoie N sorties à elle-même, en une transaction. 10 sorties de 5 KAS pèsent
environ 20 000 de storage mass (limite standard : 100 000), donc ça reste une transaction standard.
À lancer une fois après réception des fonds, serveur arrêté ou non.
"""
import asyncio
import sys

from kaspa import Generator, PaymentOutput, calculate_storage_mass, maximum_standard_transaction_mass

from backend.app import config
from backend.app.kaspa_pay import KaspaPay


async def main() -> None:
    count = int(sys.argv[1]) if len(sys.argv) > 1 else 10
    each = round(float(sys.argv[2]) * config.SOMPI_PER_KAS) if len(sys.argv) > 2 else 5 * config.SOMPI_PER_KAS
    if not config.TREASURY_PRIVATE_KEY:
        sys.exit("Pas de TREASURY_PRIVATE_KEY dans .env")

    pay = KaspaPay(config.NETWORK, config.TREASURY_PRIVATE_KEY, config.KASPA_RPC_URL)
    await pay.start()
    await asyncio.sleep(2)
    bal = pay.balance()
    print(f"Solde mature : {bal['mature'] / config.SOMPI_PER_KAS} KAS en {pay.context.mature_length} UTXO")
    if bal["mature"] < count * each + config.SOMPI_PER_KAS:
        await pay.stop()
        sys.exit(f"Il faut au moins {count * each / config.SOMPI_PER_KAS + 1} KAS matures.")

    mass = calculate_storage_mass(config.NETWORK, [bal["mature"]], [each] * count + [bal["mature"] - each * count])
    print(f"Storage mass estimée : {mass} (limite {maximum_standard_transaction_mass()})")

    gen = Generator(network_id=pay.network_id, entries=pay.context, change_address=pay.address,
                    outputs=[PaymentOutput(pay.address, each) for _ in range(count)], priority_fee=0)
    for pending in gen:
        pending.sign([pay.key])
        print("Soumis :", await pending.submit(pay.rpc), "| frais (sompi) :", pending.fee_amount)

    print("Attente de la maturité (~10 s)...")
    for _ in range(40):
        await asyncio.sleep(1)
        if pay.context.mature_length >= count:
            break
    print(f"Trésorerie : {pay.context.mature_length} UTXO matures, solde {pay.balance()}")
    await pay.stop()


asyncio.run(main())
