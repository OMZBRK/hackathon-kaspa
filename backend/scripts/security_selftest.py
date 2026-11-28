"""Auto-test du détecteur (hors chaîne, aucun KAS dépensé) : python -m backend.scripts.security_selftest

Simule 4 travailleurs : honnête, tricheur qui relaie des captures à ChatGPT, bot qui lit la page,
humain maladroit (rate un piège puis réussit). Vérifie que seuls le tricheur et le bot sont signalés.
"""
import os, sys
os.environ["TREASURY_PRIVATE_KEY"] = ""          # hors chaîne pour le test
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[2]))
from fastapi.testclient import TestClient
from backend.app.main import app, TASKS

TOKENS = {}


def next_task(c, wid):
    return c.get(f"/api/workers/{wid}/next", headers={"X-Worker-Token": TOKENS[wid]}).json()["task"]

def answer(c, wid, task, ans, signals=None):
    r = c.post(f"/api/tasks/{task['id']}/answer", headers={"X-Worker-Token": TOKENS[wid]},
               json={"worker_id": wid, "answer": ans, "elapsed_ms": 3000, "signals": signals or {}})
    assert r.status_code == 200, r.text
    return r.json()

with TestClient(app) as c:
    c.post("/api/demo/seed")
    def mk():
        r = c.post("/api/workers", json={"address": None}).json()
        TOKENS[r["worker"]["id"]] = r["token"]
        return r["worker"]["id"]
    honest, cheater, bot, clumsy = mk(), mk(), mk(), mk()

    # 1) pas de fuite : la vue travailleur ne contient ni le mot attendu ni "expected"
    t = next_task(c, honest)
    if t["id"] == "expert-6b":
        answer(c, honest, t, t["options"][1]); t = next_task(c, honest)
    assert t["flash"] and "expected" not in t and t["alt"], t
    word = TASKS[t["id"]]["expected"]
    assert word not in str(t["flash"]), "le mot ne doit pas apparaître dans le masque"
    print("memory trap served, mask rows:", len(t["flash"]["mask"]), "x", len(t["flash"]["mask"][0]))
    print("\n".join(r.replace("1", "#").replace("0", " ") for r in t["flash"]["mask"]))

    def play(wid, mode, n=6):
        for _ in range(n):
            t = next_task(c, wid)
            if not t: break
            exp = TASKS[t["id"]]["expected"]
            if mode == "bot":
                ans, sig = t["alt"], {}
            elif t["flash"] and mode == "cheater":
                ans, sig = [o for o in t["options"] if o != exp][0], {"hidden": 1}   # relaie à ChatGPT -> devine faux
            elif t["flash"] and mode == "clumsy":
                ans, sig = ([o for o in t["options"] if o != exp][0] if clumsy_state["first"] else exp), {}
                clumsy_state["first"] = False
            else:
                ans, sig = (exp if exp in t["options"] else t["options"][0]), {}
            r = answer(c, wid, t, ans, sig)
            w = r["worker"]
            print(f"  {mode:8s} task={'memory' if t['flash'] else t['id'][:10]:10s} -> trust={w['trust']:8s} score={w['evidence']:+.2f} earned={r['earned']} owed={w['owed_sompi']} held={w['withheld_sompi']}")
    clumsy_state = {"first": True}
    print("HONEST"); play(honest, "honest", 4)
    print("CHEATER (relays screenshots to ChatGPT)"); play(cheater, "cheater", 5)
    print("BOT (reads the page, picks the decoy)"); play(bot, "bot", 2)
    print("CLUMSY HUMAN (fails one trap, then passes)"); play(clumsy, "clumsy", 4)

    d = c.get("/api/detector").json()
    print("detector params:", d["params"])
    print("memory traps by state:", d["memory_traps"])
    states = {w["id"]: w["trust"] for w in d["workers"]}
    assert states[cheater] == "suspect" and states[bot] == "suspect"
    assert states[honest] != "suspect" and states[clumsy] != "suspect"
    # le tricheur signalé ne pèse plus dans le consensus et ses gains sont retenus
    print("stats:", {k: c.get("/api/tasks").json()["stats"][k] for k in ("llm_suspects", "withheld_sompi", "owed_sompi")})
    # --- correctifs de sécurité ---
    # (a) l'API publique ne donne ni la bonne réponse ni le leurre
    pub = c.get("/api/tasks").json()["tasks"]
    assert all("expected" not in x and "decoy" not in x and "flash" not in x for x in pub)
    # (b) sans jeton (ou avec celui d'un autre), impossible de répondre à la place d'un juré
    victim = mk()
    assert c.get(f"/api/workers/{victim}/next").status_code == 403
    assert c.get(f"/api/workers/{victim}/next", headers={"X-Worker-Token": TOKENS[honest]}).status_code == 403
    # (c) recharger ne permet pas d'esquiver un piège : le même contrôle est resservi
    first = next_task(c, victim)
    if first["id"] == "expert-6b":
        answer(c, victim, first, first["options"][1]); first = next_task(c, victim)
    assert first["flash"] and next_task(c, victim)["id"] == first["id"]
    # (d) limite d'inscriptions par IP
    codes = [c.post("/api/workers", json={"address": None}).status_code for _ in range(10)]
    assert 429 in codes, codes
    print("SECURITY FIXES OK: no answer leak, token required, no trap skipping, signup rate limit")
    print("ALL ASSERTIONS PASSED")
