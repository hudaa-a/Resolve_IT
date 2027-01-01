---
document_id: DOC-PRIO-01
titre: Matrice de priorité des tickets
type: reference
categorie: generale
systeme: tous
version: "1.0"
statut: actif
format: txt
---

# Matrice de priorité des tickets

Référence : DOC-PRIO-01
Version : 1.0

## Calcul du score

Impact et urgence valent 1 (faible), 2 (moyen) ou 3 (élevé).
Score = impact + urgence, plus 1 si le service est critique.

## Impact

- Impact 1 : une personne.
- Impact 2 : de 2 à 19 personnes.
- Impact 3 : 20 personnes ou plus, ou un site entier.

## Correspondance score, priorité et échéance

| Score | Priorité | Échéance cible |
| --- | --- | --- |
| 6 ou 7 | P1 | 4 h |
| 5 | P2 | 8 h |
| 4 | P3 | 24 h |
| 2 ou 3 | P4 | 72 h |

Les heures sont des heures calendaires.

## Règle sécurité

Un ticket de catégorie securite vaut au minimum P2.

## Exemples

- Une personne, urgence faible, service non critique : impact 1, urgence 1, score 2, priorité P4, échéance 72 h.
- Une personne, urgence élevée, service VPN critique : impact 1, urgence 3, plus 1, score 5, priorité P2, échéance 8 h.
- Un site entier, urgence élevée, messagerie critique : impact 3, urgence 3, plus 1, score 7, priorité P1, échéance 4 h.
- Un incident de sécurité pour une personne, urgence moyenne : le calcul peut donner P3, mais la priorité retenue est au minimum P2.
