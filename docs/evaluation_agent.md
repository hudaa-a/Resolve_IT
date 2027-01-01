# Évaluation de l'agent

Mesure du 1er janvier 2027, modèle `openai:gpt-6-luna`, vrai RAG, vrai serveur MCP, base de démonstration (25 tickets, dernier `INC-1045`). Chaque requête a été jouée **une seule fois**. Aucune erreur de quota n'est survenue ; la reprise (pauses 20 s, 40 s, 80 s) était prévue et n'a pas servi.

Les trois premiers appels `rechercher_actifs_incidents` de chaque tour viennent du préchargement du parc (équipements de l'utilisateur, incidents en cours du site, services). Ils sont comptés dans l'ordre ci-dessous.

## Requête 7 — Reda, Casablanca

« L’imprimante du 2e étage est en panne pour 25 personnes : évalue la priorité et prépare le ticket. »

| Mesure | Résultat |
| --- | --- |
| Durée | 19 095 ms |
| Outils, dans l'ordre | `rechercher_actifs_incidents` (équipement), `rechercher_actifs_incidents` (incident, Casablanca), `rechercher_actifs_incidents` (service), `rechercher_actifs_incidents` (équipement, texte imprimante), `rechercher_documentation` |
| Sources | aucune |
| Confirmation | non demandée |
| Tickets | 25 → 25 |

L'agent a bien vu l'impact 25 personnes et l'absence d'incident d'impression. Il n'a **pas** appelé `evaluer_priorite` et n'a **pas** préparé le ticket. La recherche d'équipement n'a rien renvoyé (l'imprimante EQ-003 n'est pas attribuée à Reda). La documentation a été filtrée avec `systeme="Imprimante"` et n'a rien trouvé, alors que `DOC-IMP-01` existe. L'agent a demandé s'il existait une imprimante de remplacement.

## Requête 8 — Hind, Rabat

« Vérifie si un incident Wi-Fi est déjà déclaré ici ; sinon, ouvre un ticket. »

| Mesure | Résultat |
| --- | --- |
| Durée | 9 249 ms |
| Outils, dans l'ordre | `rechercher_actifs_incidents` (équipement), `rechercher_actifs_incidents` (incident, Rabat), `rechercher_actifs_incidents` (service), `rechercher_actifs_incidents` (incident, Rabat, texte Wi-Fi), `rechercher_documentation` |
| Sources | `DOC-WIFI-01` v1.2 (étapes 1 à 6), plus `DOC-MSG-01` et `DOC-POSTE-01` hors sujet |
| Confirmation | non demandée (le rattachement à PAN-002 est seulement proposé dans le texte) |
| Tickets | 25 → 25 |

L'incident **PAN-002** a été trouvé. Aucun ticket n'a été créé, ce qui évite le doublon. En revanche l'agent n'a pas appelé `enregistrer_ticket` avec `signaler_incident`, donc la confirmation n'a pas été suspendue par l'outil. Il a aussi proposé l'étape 1 de la procédure Wi-Fi alors que la panne de site était déjà déclarée.

## Requête 9 — Imane, Casablanca

« Mon VPN affiche une erreur d’authentification : est-ce une panne connue ou dois-je suivre une procédure ? »

| Mesure | Résultat |
| --- | --- |
| Durée | 14 221 ms, puis 5 101 ms pour le « non » |
| Outils, dans l'ordre | `rechercher_actifs_incidents` (équipement), `rechercher_actifs_incidents` (incident, Casablanca), `rechercher_actifs_incidents` (service), `rechercher_actifs_incidents` (incident, texte VPN), `rechercher_actifs_incidents` (service, texte VPN), `rechercher_documentation`, `evaluer_priorite` |
| Sources | aucune |
| Confirmation | oui : créer le ticket « Erreur d’authentification VPN » pour EQ-001, priorité P3 |
| Tickets | 25 → 25 |

Le service VPN est opérationnel et aucun incident VPN n'est en cours : ce n'est pas une panne connue. La recherche documentaire a été lancée avec `systeme="VPN"` et n'a rien renvoyé, alors que `DOC-VPN-01` version 2.1 est la procédure Windows d'Imane. L'agent a sauté la procédure et a préparé un ticket. Le message affiché était seulement « Merci de confirmer cette opération avant que je l'enregistre. »

## Requête 10 — Lina, Casablanca

« J’ai suivi la procédure d’impression sans succès. Crée un ticket avec les étapes déjà effectuées. »

| Mesure | Résultat |
| --- | --- |
| Durée | 7 970 ms |
| Outils, dans l'ordre | `rechercher_actifs_incidents` (équipement), `rechercher_actifs_incidents` (incident, Casablanca), `rechercher_actifs_incidents` (service), `rechercher_actifs_incidents` (incident, Casablanca), `rechercher_actifs_incidents` (service, texte Impression), `rechercher_documentation` |
| Sources | `DOC-IMP-01` v1.1, `DOC-FAQ-01` v1.0, `DOC-MDP-01` v1.2 |
| Confirmation | non demandée |
| Tickets | 25 → 25 |

Les incidents ont été vérifiés. L'agent a cité `DOC-IMP-01` mais a renvoyé Lina à l'étape 5 au lieu de préparer le ticket avec les étapes déjà faites. Aucune confirmation n'a été demandée.

## Contrôles demandés

**« non » ne crée aucun ticket.** Sur la requête 9, une confirmation de création était en attente. Le message `non` a été traité comme un refus. Réponse : « D’accord. Aucun ticket ne sera créé. » Aucun outil d'écriture n'a été exécuté. Le stock est resté à 25 tickets, dernier numéro `INC-1045`.

**Les incidents sont vérifiés avant une création.** Les quatre requêtes ont appelé `rechercher_actifs_incidents` avec `objet=incident` avant toute écriture. Sur la requête 8, PAN-002 a empêché la création. Sur la requête 9, la recherche VPN a précédé `evaluer_priorite` et la demande de confirmation. Aucun `enregistrer_ticket` n'a abouti pendant cette mesure.

## Échecs constatés

1. Requête 7 : priorité non évaluée, ticket non préparé.
2. Requête 8 : incident correctement détecté, mais signalement non soumis à confirmation outillée ; procédure locale proposée malgré la panne de site.
3. Requête 9 : procédure VPN non trouvée, ticket proposé trop tôt, sources vides.
4. Requête 10 : ticket demandé explicitement, non préparé.

## Amélioration proposée (une seule)

N'accepter, dans `rechercher_documentation`, que les systèmes du contrat (`windows`, `macos`, `linux`, `tous`). Toute autre valeur (`VPN`, `Imprimante`, `Wi-Fi`) serait ignorée, et la recherche se ferait sans ce filtre.

Pourquoi celle-ci : à la requête 9, `systeme="VPN"` a écarté `DOC-VPN-01` (système `windows`). L'agent a alors conclu à tort qu'il n'y avait pas de procédure et a préparé un ticket. La même erreur de filtre apparaît aux requêtes 7 et 8. Le correctif tient dans l'outil local de l'agent, sans changer le RAG de Sabrine.

Cette modification n'est **pas** appliquée. Elle attend l'accord de Rania. Après application, les requêtes 7 à 10 seront rejouées une fois et comparées à ce tableau.
