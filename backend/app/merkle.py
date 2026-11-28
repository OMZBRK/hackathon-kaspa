"""Arbre de Merkle des reçus payés par une transaction.

On met la RACINE dans le payload de la transaction (32 octets, quel que soit le nombre de
tâches). Chaque travailleur peut ensuite prouver que SON reçu fait partie du paiement en
fournissant seulement son reçu et le chemin (quelques hashes), sans révéler les autres.

Feuille = SHA-256 du message du reçu. Noeud = SHA-256(gauche + droite). Si un niveau a un
nombre impair de noeuds, le dernier est dupliqué (comme dans Bitcoin).
"""
import hashlib


def _h(data: bytes) -> bytes:
    return hashlib.sha256(data).digest()


def leaf(message: str) -> str:
    return _h(message.encode()).hex()


def _levels(leaves: list[str]) -> list[list[bytes]]:
    level = [bytes.fromhex(x) for x in leaves]
    levels = [level]
    while len(level) > 1:
        if len(level) % 2:
            level = level + [level[-1]]
        level = [_h(level[i] + level[i + 1]) for i in range(0, len(level), 2)]
        levels.append(level)
    return levels


def root(leaves: list[str]) -> str:
    return _levels(leaves)[-1][0].hex() if leaves else ""


def proof(leaves: list[str], index: int) -> list[dict]:
    """Chemin de la feuille `index` jusqu'à la racine : [{"hash", "side": "left"|"right"}]."""
    path = []
    for level in _levels(leaves)[:-1]:
        if len(level) % 2:
            level = level + [level[-1]]
        sibling = index ^ 1
        path.append({"hash": level[sibling].hex(), "side": "left" if sibling < index else "right"})
        index //= 2
    return path


def verify(leaf_hex: str, path: list[dict], root_hex: str) -> bool:
    node = bytes.fromhex(leaf_hex)
    for step in path:
        sib = bytes.fromhex(step["hash"])
        node = _h(sib + node) if step["side"] == "left" else _h(node + sib)
    return node.hex() == root_hex
