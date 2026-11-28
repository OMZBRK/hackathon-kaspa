/* Socle commun aux deux pages : thème clair/sombre, langue FR/EN, textes.
   - Le thème suit le réglage du système tant que l'utilisateur n'a rien choisi.
   - La langue suit celle du navigateur, puis le choix de l'utilisateur (mémorisé).
   - Le contenu des tâches vient du serveur et reste dans sa langue d'origine (anglais).
   Accessibilité (RGAA) : l'attribut lang de la page suit la langue affichée, les boutons
   exposent leur état (aria-pressed), et tout est utilisable au clavier. */
const I18N = {
  en: {
    v_title: "Proof of Human Work · Tasks and earnings",
    v_balance: "Spendable payouts",
    v_owed: "Rewards owed",
    v_confirming: "Confirming",
    v_balance_note: "Only payouts marked Spendable count here.",
    v_review: "Review an AI answer",
    v_intro: "Choose the best response to a short question.",
    v_reward_intro: "Eligible answers earn {r} testnet KAS.",
    v_offline_task: "You can try tasks in off-chain mode.",
    v_start: "Start first task",
    v_starting: "Preparing your task…",
    v_own_wallet: "Use my testnet wallet",
    v_demo_wallet: "Leave the address blank to use a demo wallet.",
    v_retry_setup: "Try connecting again",
    v_tasks: "Tasks",
    v_earnings: "Earnings",
    v_profile: "Profile",
    v_next: "Start next task",
    v_next_heading: "Next task",
    v_loading: "Looking for a task…",
    v_answer_choices: "Answer choices",
    v_submit: "Submit answer",
    v_submitting: "Submitting…",
    v_retry_task: "Check for a task",
    v_recorded: "Reward recorded",
    v_submitted: "Answer submitted",
    v_receipt_ready: "Your task receipt is available in Earnings.",
    v_not_earned: "This task did not earn a reward.",
    v_view_earnings: "View earnings",
    v_history: "Payment history",
    v_payout_empty: "Your first payment will appear here.",
    v_receipts: "Task receipts",
    v_receipt_latest: "Latest task receipt",
    v_receipt_number: "Task receipt {n}",
    v_offchain_receipt: "Off-chain receipt",
    v_profile_title: "Contributor profile",
    v_profile_empty: "Start a task to create your contributor profile.",
    v_addr: "Testnet address",
    v_nav: "Contributor navigation",
    v_eligible: "{r} KAS if eligible",
    v_offchain: "Off-chain mode",
    v_terms: "Eligible answers earn {r} KAS. Payouts are sent at {m} KAS owed.",
    v_no_payout: "Payouts are unavailable in off-chain mode.",
    v_count_one: "{n} answer submitted",
    v_count_many: "{n} answers submitted",
    v_reliability: "Reliability {p}%",
    v_caught_up: "You’re all caught up",
    v_task_blocked: "No more tasks right now",
    v_check_later: "New tasks will appear here when they’re available.",
    v_blocked_detail: "You can still see past payouts in Earnings.",
    v_task_expert: "Expert task",
    v_task_quick: "Quick task",
    v_task_failed: "Couldn’t load your task",
    v_check_connection: "Check your connection and try again.",
    v_submit_failed: "Couldn’t submit your answer. Please try again.",
    v_unavailable: "The previous task is no longer available.",
    v_start_failed: "Couldn’t start a task. Please check your address or connection.",
    v_connect_failed: "Couldn’t connect to Proof of Human Work.",
    v_broadcast: "Broadcast",
    v_seen: "Seen by wallet",
    v_pending: "Pending",
    v_mature: "Spendable",

    skip: "Skip to main content", settings: "Display settings", language: "Language",
    theme_to_light: "Switch to light theme", theme_to_dark: "Switch to dark theme",
    theme_light: "Light", theme_dark: "Dark", newtab: "(opens in a new tab)",
    tagline: "AI does the work. When it doubts, a real human answers, and gets paid on Kaspa in seconds.",

    how_title: "How it works",
    how_1_t: "1. AI answers everything", how_1_d: "Two cheap models answer each task. If they agree, we stop there.",
    how_2_t: "2. Doubt goes to humans", how_2_d: "If the models disagree, the task becomes a short question for real people.",
    how_3_t: "3. Humans are paid on Kaspa", how_3_d: "Each answer earns a signed receipt, then a real KAS payment, seen in under a second.",

    submit_title: "Send tasks", submit_label: "Customer reviews to classify, one per line",
    submit_ph: "Paste customer reviews here…", run: "Run the AI", seed: "Load the demo batch",
    router_info: "A task goes to humans when the AI is less than {p}% sure.",

    cascade_title: "Where each task stopped",
    cascade_help: "A task stops at the cheapest tier that gives a reliable answer.",
    stage_0: "Two AI models agree", stage_1: "AI referee decides", stage_2: "Crowd of humans", stage_3: "Proven experts",
    tier: "Tier {n}", resolved: "{a} of {b} answered", ai_only: "AI", humans: "Humans",
    tasks_caption: "Tasks and how each one was answered",
    th_task: "Task", th_a: "Model A", th_b: "Model B", th_stop: "Answered by", th_final: "Final answer",
    no_tasks: "No task yet. Load the demo batch to start.",
    wait_crowd: "Waiting for humans ({a}/{b})", wait_expert: "Waiting for experts ({a}/{b})",
    by_ai: "AI, tier {n}", by_humans: "Humans, tier {n}", votes: "{n} vote(s), {p}% agreement",
    scripted: "prepared example", scripted_title: "For this batch, the two model answers were written in advance",
    ai_missing: "What the AI lacks: {x}",

    qr_title: "Join as a human", qr_alt: "QR code that opens the worker page", qr_help: "Scan with a phone. No app, no wallet needed.",
    pay_title: "How a worker gets paid",
    pay_1: "Answers a short question.", pay_2: "Gets a signed receipt at once.",
    pay_3: "The KAS payment is sent and seen in under a second.", pay_4: "The money is spendable about 12 seconds later.",
    pay_note: "Kaspa refuses very small payments, so receipts are grouped into one payment per worker.",

    people_title: "People connected", people_empty: "Nobody yet. Scan the QR code.",
    people_help: "Hidden test questions tell real humans from people who copy an AI. A suspected copier keeps answering, but the vote no longer counts and the earnings are held.",
    trust_trusted: "Trusted human", trust_new: "New", trust_neutral: "Being checked", trust_watch: "Watched: more tests", trust_suspect: "Suspected AI copy",
    score: "evidence score {x}", gauge: "Evidence score {x}. Watched from 2.3, suspected from 4.5.",
    traps: "tests passed {a}/{b}", decoys: "hidden decoys clicked: {n}", held: "votes ignored, {x} KAS held",

    money_title: "Money", m_owed: "owed (signed receipts)", m_paid: "paid on Kaspa", m_fees: "network fees",
    m_cost: "cost per paid human answer, fee included", m_tx: "payments sent", m_people: "people connected", m_flagged: "suspected AI copiers", m_tasks: "tasks",

    payouts_title: "Payments, live", payouts_empty: "No payment yet.",
    to_worker: "to worker {w}", st_submitted: "Sent", st_pending: "Received", st_mature: "Spendable", st_reorg: "Being rechecked",
    p_line: "Seen after {a} s · spendable after {b} s · fee {f} KAS",
    p_proof: "Proof inside the transaction: fingerprint of {n} signed receipt(s).", p_link: "See the transaction",

    tech_title: "Technical details (Kaspa)", treasury: "Treasury", offline: "Off-chain mode: no treasury key, so no payment is sent.",
    bal: "{net} · spendable {a} KAS · incoming {b} · outgoing {c}",
    economy: "{r} KAS per answer · one payment every {t} KAS · {h} human(s) per task",
    kip9_title: "Why payments are grouped (KIP-9 storage mass)", kip9_caption: "Storage mass of a payment by amount",
    th_out: "Amount", th_mass: "Storage mass", th_ok: "Accepted?", ok: "Yes", over: "No, over the limit ({l})",
    kip9_help: "Computed by the Kaspa SDK. Below about 0.2 KAS a payment is not standard, hence one grouped payment per worker.",
    payload: "Data stored in the transaction",

    w_title: "Earn KAS", w_intro: "Help an AI when it is not sure, and get paid in KAS (testnet).",
    w_s1: "Answer a short question.", w_s2: "Get a signed receipt at once.", w_s3: "Receive your KAS in seconds.",
    w_join: "Where should we pay you?", w_addr: "Your Kaspa testnet address (optional)",
    w_noaddr: "No wallet? Leave it empty: we create a demo testnet wallet for you.", w_start: "Start",
    w_balance: "Your earnings", w_owed: "owed", w_sent: "KAS sent on Kaspa",
    w_rule: "{r} testnet KAS per answer · paid automatically at {t} KAS",
    w_me: "reliability {p}% · {n} answer(s)", w_expert: "proven expert",
    w_payments: "Your payments",
    w_q_expert: "Expert question: today, you are the expert", w_q: "Quick question", w_look: "Look carefully…",
    w_none: "No question right now: the AI is sure about everything. Checking again…",
    w_blocked: "Your reliability score is too low: no more questions.",
    w_receipt: "Your last signed receipt", w_receipt_help: "Proof that this answer will be paid. Issued at once, before the payment.",
    w_signature: "signature:", w_offchain: "(off-chain mode)", w_noreward: "No reward for this answer: it was a quality check, or it was answered too fast.",
    w_key: "Your demo wallet key (testnet only)",
    s_sent: "Sent", s_sent_d: "Broadcast to Kaspa", s_pending: "Received", s_pending_d: "Seen by your wallet", s_mature: "Spendable", s_mature_d: "You can use it",
    d_submitted: "Sent. Waiting for your wallet to see it.", d_pending: "Received. It will be spendable in a few seconds.",
    d_mature: "Your payment is now spendable.", d_reorg: "The network is rechecking this payment.",
    progress: "Payment progress", w_proof: "The transaction contains the fingerprint of {n} signed receipt(s).", w_link: "See it on the Kaspa explorer",
  },
  fr: {
    v_title: "Proof of Human Work · Missions et gains",
    v_balance: "Versements dépensables",
    v_owed: "Récompenses dues",
    v_confirming: "En confirmation",
    v_balance_note: "Seuls les versements dépensables sont comptés ici.",
    v_review: "Vérifier une réponse d’IA",
    v_intro: "Choisissez la meilleure réponse à une question courte.",
    v_reward_intro: "Une réponse éligible rapporte {r} KAS de test.",
    v_offline_task: "Vous pouvez essayer les missions en mode hors chaîne.",
    v_start: "Commencer la première mission",
    v_starting: "Préparation de votre mission…",
    v_own_wallet: "Utiliser mon portefeuille testnet",
    v_demo_wallet: "Laissez le champ vide pour utiliser un portefeuille de démo.",
    v_retry_setup: "Réessayer la connexion",
    v_tasks: "Missions",
    v_earnings: "Gains",
    v_profile: "Profil",
    v_next: "Commencer la mission suivante",
    v_next_heading: "Prochaine mission",
    v_loading: "Recherche d’une mission…",
    v_answer_choices: "Choix de réponses",
    v_submit: "Envoyer la réponse",
    v_submitting: "Envoi…",
    v_retry_task: "Chercher une mission",
    v_recorded: "Récompense enregistrée",
    v_submitted: "Réponse envoyée",
    v_receipt_ready: "Votre reçu est disponible dans Gains.",
    v_not_earned: "Cette mission n’a pas donné de récompense.",
    v_view_earnings: "Voir mes gains",
    v_history: "Historique des versements",
    v_payout_empty: "Votre premier versement apparaîtra ici.",
    v_receipts: "Reçus de mission",
    v_receipt_latest: "Dernier reçu de mission",
    v_receipt_number: "Reçu de mission {n}",
    v_offchain_receipt: "Reçu hors chaîne",
    v_profile_title: "Profil contributeur",
    v_profile_empty: "Commencez une mission pour créer votre profil contributeur.",
    v_addr: "Adresse testnet",
    v_nav: "Navigation contributeur",
    v_eligible: "{r} KAS si éligible",
    v_offchain: "Mode hors chaîne",
    v_terms: "Une réponse éligible rapporte {r} KAS. Le versement part à partir de {m} KAS dus.",
    v_no_payout: "Les versements sont indisponibles en mode hors chaîne.",
    v_count_one: "{n} réponse envoyée",
    v_count_many: "{n} réponses envoyées",
    v_reliability: "Fiabilité {p} %",
    v_caught_up: "Vous êtes à jour",
    v_task_blocked: "Plus de missions pour le moment",
    v_check_later: "Les nouvelles missions apparaîtront ici.",
    v_blocked_detail: "Vos anciens versements restent visibles dans Gains.",
    v_task_expert: "Mission d’expert",
    v_task_quick: "Mission rapide",
    v_task_failed: "Impossible de charger la mission",
    v_check_connection: "Vérifiez votre connexion et réessayez.",
    v_submit_failed: "L’envoi a échoué. Réessayez.",
    v_unavailable: "La mission précédente n’est plus disponible.",
    v_start_failed: "Impossible de démarrer. Vérifiez l’adresse ou la connexion.",
    v_connect_failed: "Connexion à Proof of Human Work impossible.",
    v_broadcast: "Diffusé",
    v_seen: "Vu par le portefeuille",
    v_pending: "Reçu",
    v_mature: "Dépensable",

    skip: "Aller au contenu principal", settings: "Réglages d'affichage", language: "Langue",
    theme_to_light: "Passer au thème clair", theme_to_dark: "Passer au thème sombre",
    theme_light: "Clair", theme_dark: "Sombre", newtab: "(s'ouvre dans un nouvel onglet)",
    tagline: "L'IA fait le travail. Quand elle doute, un humain répond, et il est payé sur Kaspa en quelques secondes.",

    how_title: "Comment ça marche",
    how_1_t: "1. L'IA répond à tout", how_1_d: "Deux modèles bon marché répondent à chaque tâche. S'ils sont d'accord, on s'arrête là.",
    how_2_t: "2. Le doute part chez les humains", how_2_d: "Si les modèles ne sont pas d'accord, la tâche devient une question courte posée à de vraies personnes.",
    how_3_t: "3. Les humains sont payés sur Kaspa", how_3_d: "Chaque réponse donne un reçu signé, puis un vrai paiement en KAS, visible en moins d'une seconde.",

    submit_title: "Envoyer des tâches", submit_label: "Avis clients à classer, un par ligne",
    submit_ph: "Collez des avis clients ici…", run: "Lancer l'IA", seed: "Charger le lot de démo",
    router_info: "Une tâche part chez les humains quand l'IA est sûre à moins de {p} %.",

    cascade_title: "Où chaque tâche s'est arrêtée",
    cascade_help: "Une tâche s'arrête à l'étage le moins cher qui donne une réponse fiable.",
    stage_0: "Deux modèles IA d'accord", stage_1: "Un arbitre IA tranche", stage_2: "Des humains votent", stage_3: "Experts prouvés",
    tier: "Étage {n}", resolved: "{a} sur {b} traitées", ai_only: "IA", humans: "Humains",
    tasks_caption: "Les tâches et la façon dont chacune a été traitée",
    th_task: "Tâche", th_a: "Modèle A", th_b: "Modèle B", th_stop: "Réponse donnée par", th_final: "Réponse finale",
    no_tasks: "Aucune tâche. Chargez le lot de démo pour commencer.",
    wait_crowd: "En attente d'humains ({a}/{b})", wait_expert: "En attente d'experts ({a}/{b})",
    by_ai: "IA, étage {n}", by_humans: "Humains, étage {n}", votes: "{n} vote(s), {p} % d'accord",
    scripted: "exemple préparé", scripted_title: "Pour ce lot, les deux réponses des modèles ont été écrites à l'avance",
    ai_missing: "Ce qui manque à l'IA : {x}",

    qr_title: "Participer comme humain", qr_alt: "QR code qui ouvre la page du travailleur", qr_help: "Scannez avec un téléphone. Sans application ni wallet.",
    pay_title: "Comment un travailleur est payé",
    pay_1: "Il répond à une question courte.", pay_2: "Il reçoit aussitôt un reçu signé.",
    pay_3: "Le paiement en KAS part et il est visible en moins d'une seconde.", pay_4: "L'argent est dépensable environ 12 secondes plus tard.",
    pay_note: "Kaspa refuse les très petits paiements : les reçus sont donc regroupés en un paiement par travailleur.",

    people_title: "Personnes connectées", people_empty: "Personne pour l'instant. Scannez le QR code.",
    people_help: "Des questions de contrôle cachées distinguent les vrais humains de ceux qui recopient une IA. Un copieur présumé continue de répondre, mais son vote ne compte plus et ses gains sont retenus.",
    trust_trusted: "Humain fiable", trust_new: "Nouveau", trust_neutral: "En cours de contrôle", trust_watch: "Surveillé : plus de contrôles", trust_suspect: "Copie d'IA présumée",
    score: "score de preuves {x}", gauge: "Score de preuves {x}. Surveillé à partir de 2,3, suspect à partir de 4,5.",
    traps: "contrôles réussis {a}/{b}", decoys: "leurres cachés cliqués : {n}", held: "votes ignorés, {x} KAS retenus",

    money_title: "L'argent", m_owed: "dû (reçus signés)", m_paid: "payé sur Kaspa", m_fees: "frais de réseau",
    m_cost: "coût par réponse humaine payée, frais compris", m_tx: "paiements envoyés", m_people: "personnes connectées", m_flagged: "copieurs d'IA présumés", m_tasks: "tâches",

    payouts_title: "Paiements en direct", payouts_empty: "Aucun paiement pour l'instant.",
    to_worker: "au travailleur {w}", st_submitted: "Envoyé", st_pending: "Reçu", st_mature: "Dépensable", st_reorg: "En revérification",
    p_line: "Vu après {a} s · dépensable après {b} s · frais {f} KAS",
    p_proof: "Preuve dans la transaction : empreinte de {n} reçu(s) signé(s).", p_link: "Voir la transaction",

    tech_title: "Détails techniques (Kaspa)", treasury: "Trésorerie", offline: "Mode hors chaîne : pas de clé de trésorerie, donc aucun paiement n'est envoyé.",
    bal: "{net} · dépensable {a} KAS · entrant {b} · sortant {c}",
    economy: "{r} KAS par réponse · un paiement tous les {t} KAS · {h} humain(s) par tâche",
    kip9_title: "Pourquoi les paiements sont regroupés (storage mass KIP-9)", kip9_caption: "Storage mass d'un paiement selon le montant",
    th_out: "Montant", th_mass: "Storage mass", th_ok: "Accepté ?", ok: "Oui", over: "Non, au-dessus de la limite ({l})",
    kip9_help: "Calculé par le SDK Kaspa. En dessous d'environ 0,2 KAS un paiement n'est pas standard, d'où un paiement regroupé par travailleur.",
    payload: "Données inscrites dans la transaction",

    w_title: "Gagner des KAS", w_intro: "Aidez une IA quand elle n'est pas sûre, et soyez payé en KAS (testnet).",
    w_s1: "Répondez à une question courte.", w_s2: "Recevez aussitôt un reçu signé.", w_s3: "Recevez vos KAS en quelques secondes.",
    w_join: "Où devons-nous vous payer ?", w_addr: "Votre adresse Kaspa testnet (facultatif)",
    w_noaddr: "Pas de wallet ? Laissez vide : nous créons pour vous un wallet testnet de démonstration.", w_start: "Commencer",
    w_balance: "Vos gains", w_owed: "dus", w_sent: "KAS envoyés sur Kaspa",
    w_rule: "{r} KAS testnet par réponse · payé automatiquement à {t} KAS",
    w_me: "fiabilité {p} % · {n} réponse(s)", w_expert: "expert prouvé",
    w_payments: "Vos paiements",
    w_q_expert: "Question d'expert : aujourd'hui, l'expert c'est vous", w_q: "Question rapide", w_look: "Regardez bien…",
    w_none: "Pas de question pour l'instant : l'IA est sûre de tout. Nouvelle vérification…",
    w_blocked: "Votre score de fiabilité est trop bas : plus de questions.",
    w_receipt: "Votre dernier reçu signé", w_receipt_help: "La preuve que cette réponse sera payée. Émis aussitôt, avant le paiement.",
    w_signature: "signature :", w_offchain: "(mode hors chaîne)", w_noreward: "Pas de gain pour cette réponse : c'était un contrôle qualité, ou elle a été donnée trop vite.",
    w_key: "La clé de votre wallet de démonstration (testnet uniquement)",
    s_sent: "Envoyé", s_sent_d: "Diffusé sur Kaspa", s_pending: "Reçu", s_pending_d: "Vu par votre wallet", s_mature: "Dépensable", s_mature_d: "Vous pouvez l'utiliser",
    d_submitted: "Envoyé. En attente que votre wallet le voie.", d_pending: "Reçu. Il sera dépensable dans quelques secondes.",
    d_mature: "Votre paiement est maintenant dépensable.", d_reorg: "Le réseau revérifie ce paiement.",
    progress: "Progression du paiement", w_proof: "La transaction contient l'empreinte de {n} reçu(s) signé(s).", w_link: "Voir sur l'explorateur Kaspa",
  },
};

const store = { get: k => { try { return localStorage.getItem(k); } catch { return null; } },
                set: (k, v) => { try { localStorage.setItem(k, v); } catch {} } };
let LANG = store.get("pohw_lang") || ((navigator.language || "en").toLowerCase().startsWith("fr") ? "fr" : "en");
let THEME = store.get("pohw_theme") || (window.matchMedia && matchMedia("(prefers-color-scheme: light)").matches ? "light" : "dark");
document.documentElement.lang = LANG;
document.documentElement.dataset.theme = THEME;

/** Texte dans la langue courante ; {x} est remplacé par vars.x. */
function t(key, vars) {
  let s = (I18N[LANG] && I18N[LANG][key]) ?? I18N.en[key] ?? key;
  if (vars) for (const k in vars) s = s.split("{" + k + "}").join(vars[k]);
  return s;
}
/** Nombre de KAS (l'API parle en sompi : 1 KAS = 100 000 000 sompi), au format de la langue. */
function kas(sompi) { return (sompi / 1e8).toLocaleString(LANG, { maximumFractionDigits: 4 }); }
function num(n) { return Number(n).toLocaleString(LANG); }

/** Remplit les textes statiques : data-i18n (contenu), data-i18n-ph (placeholder), data-i18n-alt, data-i18n-label. */
function applyI18n() {
  document.documentElement.lang = LANG;
  document.querySelectorAll("[data-i18n]").forEach(e => e.textContent = t(e.dataset.i18n));
  document.querySelectorAll("[data-i18n-ph]").forEach(e => e.placeholder = t(e.dataset.i18nPh));
  document.querySelectorAll("[data-i18n-alt]").forEach(e => e.alt = t(e.dataset.i18nAlt));
  document.querySelectorAll("[data-i18n-label]").forEach(e => e.setAttribute("aria-label", t(e.dataset.i18nLabel)));
  renderToolbar();
}

function renderToolbar() {
  const bar = document.getElementById("toolbar");
  if (!bar) return;
  const toLight = THEME === "dark";
  bar.setAttribute("aria-label", t("settings"));
  bar.innerHTML = `<div class="seg" role="group" aria-label="${t("language")}">
      <button type="button" data-lang="fr" lang="fr" aria-pressed="${LANG === "fr"}">Français</button>
      <button type="button" data-lang="en" lang="en" aria-pressed="${LANG === "en"}">English</button></div>
    <button type="button" class="ghost" id="themeBtn" aria-label="${t(toLight ? "theme_to_light" : "theme_to_dark")}">
      <span aria-hidden="true">${toLight ? "☀" : "☾"}</span> ${t(toLight ? "theme_light" : "theme_dark")}</button>`;
  bar.querySelectorAll("[data-lang]").forEach(b => b.onclick = () => {
    LANG = b.dataset.lang; store.set("pohw_lang", LANG); applyI18n();
    const again = document.querySelector(`#toolbar [data-lang="${LANG}"]`); if (again) again.focus();
    document.dispatchEvent(new CustomEvent("pohw:lang"));   // les pages redessinent leurs textes dynamiques
  });
  document.getElementById("themeBtn").onclick = () => {
    THEME = toLight ? "light" : "dark"; store.set("pohw_theme", THEME);
    document.documentElement.dataset.theme = THEME; renderToolbar();
    document.getElementById("themeBtn").focus();           // le focus reste sur le bouton après redessin
  };
}
document.addEventListener("DOMContentLoaded", applyI18n);
