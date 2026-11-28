# Récap d'équipe — Proof of Human Work

Repo : https://github.com/OMZBRK/hackathon-kaspa — Deadline : Devpost avant **16h00**, gel des fonctionnalités vers 15h00.

Ce fichier sert à (1) savoir où on en est, (2) savoir qui fait quoi, (3) reprendre sur un autre PC ou avec une autre IA.

## 1. État à 13h45 (lire aussi la section 8, qui détaille tout)

| Élément | État |
|---|---|
| Paiement on-chain testnet-10, Pending → Mature, racine de Merkle dans le payload | **Réel et testé** : vu en < 1 s, dépensable en 11 à 13 s, frais 0,0022 KAS |
| Reçus signés, golds, pièges, fiabilité, consensus pondéré, experts par la preuve | **Réel et testé** |
| Lot de démo (`backend/demo_tasks.json`) et tâche expert 6b servie en premier | **En place** |
| Pages web (tableau de bord avec les 4 étages, page travailleur) | **Vérifiées dans un navigateur**, pas sur un vrai téléphone |
| Étage 0 de la cascade | **Classifieur par lexique** : à remplacer par 2 vrais modèles (Evann) |
| Étage 1 (arbitre, test d'inversion) | **N'existe pas** (Evann) |
| Expérience anti-LLM, slides, vidéo de secours | **Pas commencés** |

## 2. Ce qu'il reste à chacun

- **Evann** (branche `ai`) : étages 0 et 1 dans `backend/app/ai_router.py` (contrat en tête du fichier),
  pièges supplémentaires dans `backend/demo_tasks.json`, expérience anti-LLM par l'API. Voir section 8.
- **Clément** (branche `front`) : test sur un vrai téléphone via le QR code, mise en valeur du passage
  Pending → Mature sur `worker.html`, slides. Voir sections 4 et 8.
- **Omar** (branche `kaspa`) : partie Kaspa terminée. Reste : répétition de la démo, réponses au jury.

Pour faire de vrais paiements en local, il faut la ligne `TREASURY_PRIVATE_KEY=...` (demander à Omar en
privé, testnet uniquement) dans son `.env`. Sans elle, le serveur tourne « hors chaîne » : tout marche sauf
le paiement. **Un seul serveur doit payer pendant la démo : celui d'Omar.**

## 3. Installation (chaque membre)

```bash
git clone https://github.com/OMZBRK/hackathon-kaspa
cd hackathon-kaspa
git checkout dev                # le travail en cours est sur dev, pas sur main
python -m venv .venv
.venv\Scripts\activate          # macOS/Linux : source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env          # macOS/Linux : cp .env.example .env
python -m uvicorn backend.app.main:app --host 0.0.0.0 --port 8000 --reload
```

Puis http://localhost:8000 (client) et http://localhost:8000/worker.html (travailleur).

### Branches et versions

| Branche | Rôle | Qui pousse dessus |
|---|---|---|
| `main` | Uniquement ce qui est **stable et montrable**. C'est ce que voit le jury. | Personne directement : seulement des fusions depuis `dev` |
| `dev` | Intégration : là où les parties se rejoignent | Fusions des branches personnelles |
| `kaspa` | Paiements, SDK, API | Omar |
| `front` | Pages web | Clément |
| `ai` | Routeur IA, qualité | Evann |

Au quotidien, sur sa propre branche :

```bash
git checkout front              # ou ai, ou kaspa
git pull origin dev             # récupérer le travail des autres avant de commencer
# ... travail, puis :
git add -A
git commit -m "ce que j'ai fait"
git push
```

Quand une partie marche, on l'intègre dans `dev` :

```bash
git checkout dev
git pull
git merge --no-ff front         # ou ai, ou kaspa
git push
```

Quand `dev` est stable et testé, on publie une version sur `main` avec un tag :

```bash
git checkout main
git pull
git merge --no-ff dev
git tag -a v0.2.0 -m "ce que contient cette version"
git push origin main --tags
```

Tags : `v0.1.0` = premier squelette (déjà posé). Monter le 2e chiffre à chaque version montrable
(`v0.2.0`, `v0.3.0`…), le 3e pour une simple correction (`v0.2.1`). **`v1.0.0` = la version soumise sur Devpost.**
Les fichiers sont séparés par personne, donc peu de conflits. En cas de conflit : ne pas forcer, prévenir l'autre.

## 4. Qui fait quoi

### Clément — front (`frontend/`)
HTML/CSS/JS simple, sans build. Les pages marchent déjà, il reste à les rendre belles et à les tester sur téléphone.
- `index.html` : tableau de bord projeté pendant le pitch. `worker.html` : page mobile ouverte par QR code.
- Priorité démo : sur `worker.html`, rendre très visible le passage **sent → received, maturing… → spendable**
  avec les deux délais en secondes. C'est le moment fort du pitch.
- L'interface est en anglais (pitch en anglais).

API à connaître (tout est en JSON) :

| Appel | Rôle |
|---|---|
| `GET /api/info` | réseau, trésorerie, solde, récompense, seuil, tableau KIP-9, stats |
| `POST /api/batches` `{texts: [...]}` | soumet un lot, renvoie les tâches routées |
| `POST /api/demo/seed` | charge 12 avis de démo |
| `GET /api/tasks` | toutes les tâches + stats |
| `POST /api/workers` `{address?}` | inscrit un travailleur (crée un wallet de démo si pas d'adresse) |
| `GET /api/workers/{id}` | solde dû, fiabilité, paiements |
| `GET /api/workers/{id}/next` | prochaine tâche |
| `POST /api/tasks/{id}/answer` `{worker_id, answer, elapsed_ms}` | réponse → reçu signé |
| `GET /api/payouts` | paiements on-chain |
| `GET /api/events` | flux temps réel (SSE) : événements `tasks`, `answer`, `payout`, `payout_error` |
| `GET /qr.svg` | QR code vers la page travailleur |

Un paiement (`payout`) contient : `txid`, `amount_sompi`, `task_ids`, `payload`, `fee_sompi`, `mass`,
`status` (`submitted` → `pending` → `mature`), `pending_after_s`, `mature_after_s`, `explorer`.
Montants en **sompi** : 1 KAS = 100 000 000 sompi.

**Téléphones et QR code** : le téléphone doit pouvoir joindre le PC. Le QR code utilise automatiquement
l'IP locale du PC (l'URL est affichée sous le QR code) ; pour un tunnel, mettre `PUBLIC_URL=...` dans `.env`. Si le wifi de l'école isole les appareils, utiliser un partage de
connexion depuis un téléphone, ou un tunnel. **À tester tôt, c'est le risque n°1 de la démo.**

### Evann — IA et qualité (`backend/app/ai_router.py`, `backend/app/quality.py`)
- **Priorité 1 : remplacer le classifieur de secours par un vrai modèle** dans `ai_router.classify`.
  Le contrat à respecter est en tête du fichier : renvoyer `{"label", "confidence", "model"}`.
  Rien d'autre à modifier dans le projet. Mettre la clé d'API dans `.env` (jamais dans git).
  Tant que ce n'est pas fait, l'interface affiche honnêtement `lexicon-baseline`.
- Priorité 2 : `quality.py` contient déjà gold questions, fiabilité (lissage de Laplace), consensus
  pondéré, anti-bot sur le temps de réponse. À ajuster et à savoir expliquer au jury.
- Pour un vrai consensus à 3 humains : `HUMANS_PER_TASK=3` dans `.env`.
- Bonus du brief pas faits : prix dynamique, tableau de bord du « coût par réponse fiable ».

### Omar — Kaspa (`backend/app/kaspa_pay.py`, `backend/app/main.py`, `backend/scripts/`)
Voir section 2. Ensuite : répétition de la démo complète avec un vrai téléphone.

## 5. Ce qu'il faut savoir expliquer au jury (vérifié dans le SDK, pas supposé)

- **Pourquoi des paiements groupés** : `calculate_storage_mass` donne 100 000 pour une sortie de 0,1 KAS,
  soit la masse standard maximale (`maximum_standard_transaction_mass()` = 100 000). 1 KAS → ~10 000.
  Payer 0,01 € par transaction est donc impossible en transaction standard, pas seulement « mal vu ».
- **Pourquoi un paiement par travailleur** : 10 sorties de 1 KAS dans une même transaction donnent 100 011,
  au-dessus de la limite. Le regroupement se fait dans le temps (plusieurs tâches, une sortie), pas en
  mettant plein de travailleurs dans une transaction.
- **Frais** : le nœud testnet-10 annonçait un fee rate de 100 sompi/gramme. Frais = masse × fee rate, donc
  un paiement de 1 KAS (masse ~10 000) coûterait ~0,01 KAS sur ce testnet. **Le « ~0,0001 KAS par
  transaction » du brief n'est vrai qu'à 1 sompi/gramme : ne pas l'affirmer sans avoir vérifié le fee rate
  mainnet.** Le vrai chiffre s'affichera dans l'interface (`fee_sompi`) après le premier paiement.
- **Maturité** : `pending` = vu par le wallet, pas dépensable ; `maturity` = dépensable après 100 de
  profondeur DAA. C'est un réglage du wallet (`UtxoProcessor.set_user_transaction_maturity_daa`), pas du
  consensus. On garde la valeur par défaut.
- **Payload** : `pohw:1:{"w":"<travailleur>","t":["<tâche>",...]}`, passé à `Generator(payload=...)`.
- **Reçu** : JSON signé avec `sign_message` par la clé de la trésorerie, vérifiable avec `verify_message`.

## 6. Pièges rencontrés (pour ne pas les refaire)

- `Resolver()` du SDK part en timeout sur notre réseau → on interroge les resolvers en HTTP nous-mêmes
  (`find_node_url`). En secours : `KASPA_RPC_URL=wss://vector-10.kaspa.green/kaspa/testnet-10/wrpc/borsh`.
- `to_address()` attend `"testnet"`, pas `"testnet-10"`.
- `Generator(...)` avec une sortie exige `priority_fee` (on met 0).
- Les callbacks d'événements du SDK sont synchrones et sur un autre thread → `loop.call_soon_threadsafe`.
- L'état du serveur est en mémoire : un redémarrage efface tâches, travailleurs et soldes dus.
  **Ne pas redémarrer le serveur pendant la démo.**

## 7. Soumission

Devpost : https://build-ai-on-kaspa.devpost.com/ — lien du repo + slides. Pitch 3 min + 2 min de questions, en anglais.
Phrase clé face à KaspaStream : *"We don't use AI to check humans — we use humans to check AI."*
Dire « conçu nativement pour Kaspa », pas « impossible ailleurs ».

---

## 8. Mise à jour 13h : intégration du MEGA PROMPT (prioritaire sur le reste de ce fichier)

### Ce qui a changé dans le code (branche `dev`)
- **Tâches génériques** : une tâche a maintenant `context`, `question`, `options`, `tier` (`crowd` / `expert`),
  `model_a`, `model_b`, `ai_missing`, `stage` (0 à 3), `source`. Plus de champ `text` ni `ai_label`.
- **Lot préparé** : `backend/demo_tasks.json` (fichier d'Evann) est chargé par `POST /api/demo/seed`, en plus
  de 8 avis passés dans le vrai routeur. Les corrections en texte libre (4a, 4b) ne sont pas chargées.
- **Tâche du juré** : chaque nouveau travailleur reçoit d'abord `expert-6b` (réglage `DEMO_FIRST_TASK`).
- **Démo : 1 tâche = 1 paiement** (`REWARD_KAS=1`, `PAYOUT_THRESHOLD_KAS=1`). Mettre à jour son `.env`.
- **Experts par la preuve** : les tâches `expert` ne sont servies qu'aux travailleurs avec 2 golds et 70 % de fiabilité.
- **Pièges** : les items `gold` + `trap` du JSON (aujourd'hui seulement `trap-6c`) entrent dans la rotation des
  golds. Un travailleur qui rate 4 pièges sur ses 5 derniers est marqué `llm_suspect` et son vote pèse moitié moins.
- **Racine de Merkle** : le payload est `pohw:2:{"w":…,"n":…,"root":…}`. Preuve d'un reçu :
  `GET /api/payouts/{txid}/proof?leaf=<hash du reçu>`.
- **Stats** : `stats.by_stage` (tâches et résolues par étage), `cost_per_verified_answer_sompi`, `llm_suspects`.
- **Signaux navigateur** : `worker.html` envoie `signals: {blur, paste, hidden}` avec chaque réponse.

### Evann : ce qu'il faut brancher
- `ai_router.classify` peut renvoyer en plus `stage` (0 ou 1), `model_a`, `model_b`, `note` : le tableau de bord
  les affiche. **Aujourd'hui l'étage 1 affiche 0 % parce qu'aucun arbitre n'existe.**
- Pour ajouter des pièges : ajouter des items `"gold": true, "trap": true, "expected": …` dans `demo_tasks.json`.
- L'expérience anti-LLM (3 profils, graphique) peut se faire entièrement par l'API : `POST /api/workers`,
  `GET /api/workers/{id}/next`, `POST /api/tasks/{id}/answer`, puis `GET /api/workers` pour lire
  `traps_seen`, `traps_failed`, `llm_suspect`, `signals` de chaque travailleur.

### Clément : ce qui a bougé côté pages
- `index.html` : bandeau des 4 étages, colonnes Model A / Model B, étiquette « scripted models ».
- `worker.html` : affiche `context` + `question`, envoie les signaux. Vérifié seulement par l'API et par un
  contrôle de syntaxe, **pas encore revu à l'écran depuis ces changements.**

### Liste « réel / simulé » à ce stade (à tenir à jour jusqu'au pitch)
| Élément | État |
|---|---|
| Réponses humaines, consensus pondéré, golds, fiabilité, reçus signés, arbre de Merkle | **Réel**, testé |
| Chiffres KIP-9 | **Réel**, calculés par le SDK |
| Paiement on-chain, Pending → Mature, racine de Merkle dans le payload | **Réel, testé sur testnet-10 à 13h20** (voir mesures ci-dessous) |
| Étage 0 | **Classifieur par lexique**, pas deux vrais modèles |
| Étage 1 (arbitre, test d'inversion) | **N'existe pas** |
| Réponses des modèles sur le lot préparé | **Écrites à l'avance** (étiquetées « scripted ») |
| Wallet du juré | **Créé par le serveur**, pas dans le navigateur. Le serveur ne garde pas la clé. |
| Escalade automatique foule → experts, prix dynamique, échéances | **Pas faits** |
| Expérience anti-LLM (bots, graphique) | **Pas faite** ; le comptage des pièges existe |

### Mesures réelles sur testnet-10 (13h20, trésorerie financée à 500 KAS)
- Paiement de 1 KAS avec payload Merkle : **frais 0,0022 KAS** (soit 0,22 %), masse 10 000.
- **Pending vu en 0,1 à 0,9 s** après l'envoi ; **Mature en 11 à 13 s**.
- Trois travailleurs payés à la suite sans attente : la monnaie rendue à la trésorerie est mature
  immédiatement dans notre contexte. Le script `split_treasury.py` n'est donc pas nécessaire.
- Exemple de transaction : https://tn10.kaspa.stream/transactions/fb5f11f16b1e6d8e57d5bb07afefedab850acde7e3becfcfa97c3dadb6042636
- Piège rencontré, à citer au jury (section 4 du MEGA PROMPT, « Kaspa est un domaine de niche ») : la doc du SDK
  annonce `event["data"]["record"]`, le `UtxoProcessor` renvoie l'enregistrement directement dans `event["data"]`.

### Points du MEGA PROMPT à ne pas affirmer tels quels
- « ~0,0001 KAS de frais par paiement » : **faux sur testnet, mesuré à 0,0022 KAS** pour 1 KAS payé. Dire
  « about 0.002 KAS per payout on testnet, 0.2 % of a 1 KAS payment ». Le taux mainnet n'a pas été vérifié.
- « Wallet créé dans le navigateur » : faux aujourd'hui (voir tableau).
- « IDs de tâches dans le payload » (ancien brief) : remplacé par la racine de Merkle.
- 6b et 6c : réponses attendues cohérentes avec le SDK (0,01 € en sortie directe n'est pas standard ;
  maturité utilisateur = 100 DAA d'après la doc). Délai de maturité mesuré : 11 à 13 s.

---

## 9. QR code accessible en 4G : tunnel par le VPS (mis en place à 14h)

Le serveur reste sur le PC d'Omar. Le VPS ne fait que relayer : `http://91.134.136.120:8080` → PC d'Omar.
Dans `.env` : `PUBLIC_URL=http://91.134.136.120:8080` (le QR code utilise cette adresse).

**Si le tunnel tombe** (PC en veille, wifi coupé), le relancer dans un terminal et laisser la fenêtre ouverte :

    ssh -N -o ServerAliveInterval=15 -R 127.0.0.1:18000:127.0.0.1:8000 ubuntu@91.134.136.120

**Revenir au wifi local** : retirer la ligne `PUBLIC_URL` du `.env` et redémarrer le serveur.

**À FAIRE APRÈS LE PITCH : tout effacer sur le VPS** (3 éléments temporaires, rien d'autre n'a été touché) :

    ssh ubuntu@91.134.136.120 "pkill -f '[p]ohw_relay.py'; rm -f /tmp/pohw_relay.py /tmp/pohw_relay.log; sudo ufw delete allow 8080/tcp"

puis fermer le terminal du tunnel. Vérification : `sudo ufw status` ne doit plus lister 8080.
