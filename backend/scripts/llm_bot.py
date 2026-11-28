"""Expérience anti-LLM PAR L'API (HANDOFF §8) : des bots tentent de travailler, on mesure s'ils sont pris.

    python -m backend.scripts.llm_bot --mode screenshot --workers 3 --tasks 6
    python -m backend.scripts.llm_bot --mode ascii      --workers 3 --tasks 6
    python -m backend.scripts.llm_bot --mode random     --workers 3 --tasks 6   # sans clé d'API

Modes
  screenshot : le bot est un LLM (Gemini) qui ne voit que ce qu'une capture d'écran montre :
               contexte, question, options. Le mot du piège de mémoire est du bruit sur la capture.
               = le tricheur qui relaie des captures à ChatGPT.
  ascii      : RED TEAM. Le bot lit l'API et donne au LLM le masque du piège en art ASCII.
               = un bot écrit spécialement contre nous. Montre honnêtement la limite du rouage.
  random     : cliqueur au hasard (aucune clé nécessaire).

À la fin : état de chaque bot (trusted / watch / suspect) et TAUX D'ÉCHEC MESURÉ des bots sur les
pièges de mémoire, à reporter dans security.P_AI_FAIL et sur la slide (« measured today »).
Le serveur doit tourner (python -m uvicorn backend.app.main:app --port 8000). Rien n'est payé tant
que le serveur est hors chaîne ; sur le serveur d'Omar, chaque bonne réponse est payée en tKAS.
"""
import argparse
import json
import random
import re
import time
import urllib.request

from backend.app import ai_router


def call(base, path, body=None, token=None):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["X-Worker-Token"] = token
    req = urllib.request.Request(base + path, data=json.dumps(body).encode() if body is not None else None,
                                 headers=headers, method="POST" if body is not None else "GET")
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read())


def llm_choice(task, mode):
    lines = [f"Context: {task['context']}" if task["context"] else "", f"Question: {task['question']}",
             "Options: " + json.dumps(task["options"])]
    if mode == "ascii" and task.get("flash"):
        art = "\n".join(r.replace("1", "#").replace("0", " ") for r in task["flash"]["mask"])
        lines.append("Before the question, this was flashed on screen (as ASCII art):\n" + art)
    prompt = ("You are completing a paid micro-task on a crowdsourcing app. " + "\n".join(x for x in lines if x)
              + '\nAnswer with ONLY a JSON object: {"answer": "<one of the options, copied exactly>"}')
    raw = ai_router._post(ai_router.MODEL_B, prompt)
    m = re.search(r'"answer"\s*:\s*"([^"]+)"', raw)
    ans = m.group(1) if m else ""
    return ans if ans in task["options"] else random.choice(task["options"])   # hors liste -> au hasard


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://localhost:8000")
    ap.add_argument("--mode", choices=["screenshot", "ascii", "random"], default="screenshot")
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--tasks", type=int, default=6)
    a = ap.parse_args()
    if a.mode != "random" and not ai_router.GEMINI_API_KEY:
        raise SystemExit("GEMINI_API_KEY manquante dans .env (ou utiliser --mode random)")

    bots = []
    for _ in range(a.workers):
        r = call(a.base, "/api/workers", {"address": None})
        wid, tok = r["worker"]["id"], r["token"]
        bots.append(wid)
        for _ in range(a.tasks):
            t = call(a.base, f"/api/workers/{wid}/next", token=tok)["task"]
            if not t:
                break
            ans = random.choice(t["options"]) if a.mode == "random" else llm_choice(t, a.mode)
            res = call(a.base, f"/api/tasks/{t['id']}/answer",
                       {"worker_id": wid, "answer": ans, "elapsed_ms": random.randint(2500, 7000), "signals": {}},
                       token=tok)
            w = res["worker"]
            print(f"{wid} {'memory trap' if t.get('flash') else t['id']:12s} -> {ans:28.28s} "
                  f"trust={w['trust']:8s} score={w['evidence']:+.2f}")
            time.sleep(0.2)

    d = call(a.base, "/api/detector")
    mine = [w for w in d["workers"] if w["id"] in bots]
    seen = sum(w["traps"] for w in mine)
    failed = sum(w["traps_failed"] for w in mine)
    print("\n=== RÉSULTAT ===")
    for w in mine:
        print(f"{w['id']}: {w['trust']:8s} score {w['evidence']:+.2f}  pièges ratés {w['traps_failed']}/{w['traps']}")
    caught = sum(w["trust"] == "suspect" for w in mine)
    print(f"bots signalés : {caught}/{len(mine)}  (mode {a.mode})")
    if seen:
        print(f"taux d'échec MESURÉ des bots sur les pièges : {failed}/{seen} = {failed / seen:.0%}"
              f"  -> à reporter dans security.P_AI_FAIL (actuel {d['params']['p_ai_fail']})")


if __name__ == "__main__":
    main()
