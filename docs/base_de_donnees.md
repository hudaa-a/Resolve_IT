# Base de données ResolvIT

SQLite (`data/resolvit.db`), clés étrangères activées, mode WAL. Les dates sont en UTC.

```mermaid
erDiagram
    sites ||--o{ utilisateurs : site
    sites ||--o{ equipements : site
    sites ||--o{ incidents : site
    utilisateurs ||--o{ equipements : attribue
    utilisateurs ||--o{ tickets : demande
    utilisateurs ||--o{ tickets : traite
    utilisateurs ||--o{ conversations : ouvre
    utilisateurs ||--o{ personnes_touchees : concerne
    services ||--o{ incidents : porte
    services ||--o{ tickets : concerne
    equipements ||--o{ tickets : concerne
    equipements ||--o{ equipements_logiciels : installe
    logiciels ||--o{ equipements_logiciels : present
    incidents ||--o{ personnes_touchees : touche
    incidents ||--o{ tickets : lie
    tickets ||--o{ historique_tickets : trace
    tickets ||--o{ interventions : recoit
    tickets ||--o{ commentaires : recoit
    conversations ||--o{ messages : contient
    conversations ||--o{ operations_agent : journalise
    documents ||--o{ metadonnees_documents : decrit
    utilisateurs ||--o{ operations_agent : declenche
    utilisateurs ||--o{ historique_tickets : auteur
    utilisateurs ||--o{ interventions : realise
    utilisateurs ||--o{ commentaires : redige
    utilisateurs ||--o{ documents : propose
```

- `sites` : villes du parc (Casablanca, Rabat, Marrakech).
- `utilisateurs` : comptes, rôle, site, télétravail et mot de passe haché.
- `services` : services informatiques, criticité et état courant.
- `equipements` : postes, imprimantes et matériels, éventuellement attribués à un utilisateur.
- `logiciels` : catalogue des logiciels installables.
- `equipements_logiciels` : logiciels présents sur chaque équipement.
- `incidents` : pannes globales d’un service sur un site (`PAN-007`).
- `personnes_touchees` : utilisateurs ajoutés à un incident sans créer de ticket.
- `tickets` : demandes `INC-1021`, avec priorité, statut, demandeur et affectation.
- `historique_tickets` : changements de statut et actions sur un ticket.
- `interventions` : comptes rendus saisis par un technicien.
- `commentaires` : échanges autour d’un ticket.
- `priorites` : matrice score → priorité et échéance cible.
- `conversations` : fils de discussion avec l’assistant, un par utilisateur.
- `messages` : messages d’une conversation, avec sources éventuelles.
- `documents` : procédures et guides du corpus, avec statut et version.
- `metadonnees_documents` : paires clé/valeur complémentaires d’un document.
- `operations_agent` : journal des appels d’outils de l’agent.
