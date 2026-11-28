"""Tout ce qui touche à Kaspa est ici (responsable : Omar).

Principe
--------
- Une TRÉSORERIE (une clé privée) paie les travailleurs en KAS sur testnet-10.
- On n'envoie PAS 0,01 € par transaction : KIP-9 (storage mass) pénalise les petites
  sorties. Mesuré avec calculate_storage_mass : une sortie de 0,1 KAS pèse 100 000,
  soit exactement la masse standard maximale ; 1 KAS pèse ~10 000.
  => chaque tâche donne un REÇU SIGNÉ hors chaîne (instantané), et on fait UN paiement
     on-chain par travailleur quand son solde dû dépasse un seuil.
- Les identifiants des tâches payées sont écrits dans le PAYLOAD de la transaction :
  le paiement est la preuve on-chain du travail.
- On suit le paiement côté destinataire : événement "pending" (vu, pas dépensable) puis
  "maturity" (dépensable après 100 de profondeur DAA, ~10 s à 10 blocs/s).

Tous les noms utilisés viennent du paquet `kaspa` 2.1.0 installé (vérifiés avec dir()
et la doc https://kaspanet.github.io/kaspa-python-sdk/).
"""
import asyncio
import json
import logging
import time
import urllib.request
from collections import deque
from typing import Callable, Optional

from kaspa import (
    Generator,
    Keypair,
    NetworkId,
    PaymentOutput,
    PrivateKey,
    RpcClient,
    UtxoContext,
    UtxoProcessor,
    calculate_storage_mass,
    maximum_standard_transaction_mass,
    sign_message,
    verify_message,
)

log = logging.getLogger("kaspa_pay")

# Resolvers publics Kaspa. Le Resolver() intégré au SDK partait en timeout sur notre
# réseau, alors on les interroge nous-mêmes en HTTP (testé : ils renvoient {"uid","url"}).
RESOLVER_HOSTS = [
    "eric.kaspa.stream", "maxim.kaspa.stream", "mark.kaspa.green", "jack.kaspa.blue",
    "luke.kaspa.blue", "john.kaspa.red", "mike.kaspa.red", "alex.kaspa.red",
]


def _resolve_blocking(network: str) -> Optional[str]:
    for host in RESOLVER_HOSTS:
        try:
            req = urllib.request.Request(
                f"https://{host}/v2/kaspa/{network}/tls/wrpc/borsh",
                headers={"User-Agent": "kaspa-sdk-client"},
            )
            with urllib.request.urlopen(req, timeout=5) as r:
                url = json.loads(r.read().decode())["url"]
                if url:
                    return url
        except Exception as e:  # resolver en panne : on essaie le suivant
            log.info("resolver %s indisponible (%s)", host, e)
    return None


async def find_node_url(network: str, forced: str = "") -> str:
    """Renvoie l'URL wRPC (Borsh) d'un nœud public du réseau demandé."""
    if forced:
        return forced
    url = await asyncio.to_thread(_resolve_blocking, network)
    if not url:
        raise RuntimeError("Aucun resolver Kaspa joignable : définir KASPA_RPC_URL dans .env")
    return url


def network_type(network: str) -> str:
    """'testnet-10' -> 'testnet'. Les adresses dépendent du TYPE de réseau, pas du suffixe."""
    return network.split("-")[0]


def new_keypair(network: str) -> dict:
    """Crée une paire de clés et son adresse (pour un travailleur sans wallet, ou la trésorerie)."""
    kp = Keypair.random()
    return {"private_key": kp.private_key, "address": kp.to_address(network_type(network)).to_string()}


def storage_mass_table(network: str, input_sompi: int = 100 * 100_000_000) -> list[dict]:
    """KIP-9 en chiffres : masse de stockage d'un paiement selon le montant de la sortie.

    On simule 1 entrée (input_sompi) -> 1 sortie de paiement + la monnaie rendue.
    """
    rows = []
    limit = maximum_standard_transaction_mass()
    for kas in (0.01, 0.05, 0.1, 0.2, 0.5, 1.0, 2.0):
        out = round(kas * 100_000_000)
        mass = calculate_storage_mass(network, [input_sompi], [out, input_sompi - out])
        rows.append({"kas": kas, "storage_mass": mass, "limit": limit,
                     "standard": mass is not None and mass < limit})
    return rows


class KaspaPay:
    def __init__(self, network: str, private_key_hex: str, rpc_url: str = "",
                 on_chain_event: Optional[Callable[[str, str, dict], None]] = None):
        self.network = network
        self.network_id = NetworkId(network)
        self.key = PrivateKey(private_key_hex)
        self.address = self.key.to_address(network_type(network))
        self.public_key = self.key.to_public_key()
        self._forced_url = rpc_url
        self.on_chain_event = on_chain_event      # appelé avec (type, txid, record)
        self.raw_events: deque = deque(maxlen=200)  # événements bruts, pour le debug / la démo
        self._send_lock = asyncio.Lock()
        self._watched: set[str] = set()
        self.node_url = ""

    # ------------------------------------------------------------------ connexion
    async def start(self) -> None:
        self._loop = asyncio.get_running_loop()
        self.node_url = await find_node_url(self.network, self._forced_url)
        log.info("nœud Kaspa : %s", self.node_url)

        # 1) Connexion "paiement" : suit les UTXO de la trésorerie et soumet les transactions.
        self.rpc = RpcClient(url=self.node_url, network_id=self.network)
        await asyncio.wait_for(self.rpc.connect(), 30)
        self.processor = UtxoProcessor(self.rpc, self.network_id)
        await self.processor.start()
        self.context = UtxoContext(self.processor)
        await self.context.track_addresses([self.address])

        # 2) Connexion "observation" : suit les adresses des travailleurs. Séparée pour que
        #    ses événements pending/maturity ne concernent que les paiements REÇUS.
        self.watch_rpc = RpcClient(url=self.node_url, network_id=self.network)
        await asyncio.wait_for(self.watch_rpc.connect(), 30)
        self.watch_processor = UtxoProcessor(self.watch_rpc, self.network_id)
        # Les callbacks du SDK sont synchrones et peuvent tourner sur un autre thread.
        self.watch_processor.add_event_listener(["pending", "maturity", "reorg"], self._on_watch_event)
        await self.watch_processor.start()
        self.watch_context = UtxoContext(self.watch_processor)

    async def stop(self) -> None:
        for proc, rpc in ((self.processor, self.rpc), (self.watch_processor, self.watch_rpc)):
            try:
                await proc.stop()
                await rpc.disconnect()
            except Exception:
                pass

    # ------------------------------------------------------------------ événements
    def _on_watch_event(self, event) -> None:
        self._loop.call_soon_threadsafe(self._dispatch, event)

    def _dispatch(self, event) -> None:
        try:
            etype = event.get("type")
            # Forme réelle observée sur testnet-10 (SDK 2.1.0) : l'enregistrement de transaction
            # est directement dans event["data"] : {"id": txid, "value", "blockDaaScore",
            # "data": {"type": "incoming", ...}}. La doc parle d'une clé "record" (cas du Wallet
            # managé) : on accepte les deux.
            data = event.get("data") or {}
            record = data.get("record") or data
            self.raw_events.append({"t": time.time(), "event": json.loads(json.dumps(event, default=str))})
            txid = record.get("id")
            if txid and self.on_chain_event:
                self.on_chain_event(etype, str(txid), record)
        except Exception:
            log.exception("événement Kaspa illisible : %r", event)

    async def watch(self, address: str) -> None:
        """Commence à suivre une adresse de travailleur (abonnement UtxosChanged)."""
        if address not in self._watched and address != self.address.to_string():
            await self.watch_context.track_addresses([address])
            self._watched.add(address)

    # ------------------------------------------------------------------ lecture
    def balance(self) -> dict:
        b = self.context.balance  # None tant qu'aucune notification n'est arrivée
        if b is None:
            return {"mature": 0, "pending": 0, "outgoing": 0}
        return {"mature": b.mature, "pending": b.pending, "outgoing": b.outgoing}

    # ------------------------------------------------------------------ reçus hors chaîne
    def sign_receipt(self, receipt: dict) -> dict:
        """Signe un reçu avec la clé de la trésorerie. Vérifiable par n'importe qui."""
        message = json.dumps(receipt, sort_keys=True, separators=(",", ":"))
        return {"message": message, "signature": sign_message(message, self.key),
                "public_key": self.public_key.to_string()}

    def verify_receipt(self, message: str, signature: str) -> bool:
        try:
            return bool(verify_message(message, signature, self.public_key))
        except Exception:
            return False

    # ------------------------------------------------------------------ paiement on-chain
    async def payout(self, address: str, amount_sompi: int, payload: bytes) -> dict:
        """Paie `amount_sompi` à `address` avec `payload` dans la transaction.

        Le Generator du SDK choisit les UTXO matures de la trésorerie, calcule masse et
        frais, et rend la monnaie à la trésorerie. Les envois sont faits un par un (verrou).
        Mesuré sur testnet-10 : la monnaie rendue est mature immédiatement dans notre propre
        contexte, donc les paiements s'enchaînent ; la boucle de réessai n'est qu'une sécurité.
        """
        await self.watch(address)
        async with self._send_lock:
            last_error: Optional[Exception] = None
            for _ in range(25):
                try:
                    gen = Generator(
                        network_id=self.network_id,
                        entries=self.context,
                        change_address=self.address,
                        outputs=[PaymentOutput(address, amount_sompi)],
                        payload=payload,
                        # Obligatoire dès qu'il y a une sortie (sinon le SDK refuse) : 0 = on paie
                        # seulement le minimum réseau (masse x fee rate), l'expéditeur paie.
                        priority_fee=0,
                    )
                    txid, fee, mass = None, 0, 0
                    for pending in gen:
                        pending.sign([self.key])
                        txid = await pending.submit(self.rpc)
                        fee += pending.fee_amount
                        mass = pending.mass
                    if txid is None:
                        raise RuntimeError("le Generator n'a produit aucune transaction")
                    return {"txid": str(txid), "fee_sompi": fee, "mass": mass,
                            "submitted_at": time.time()}
                except Exception as e:
                    last_error = e
                    bal = self.balance()
                    total = bal["mature"] + bal["pending"] + bal["outgoing"]
                    if total < amount_sompi:
                        break  # vraiment pas assez de fonds : inutile d'attendre
                    log.info("paiement en attente d'UTXO matures (%s)", e)
                    await asyncio.sleep(1)
            raise RuntimeError(f"paiement impossible : {last_error}")
