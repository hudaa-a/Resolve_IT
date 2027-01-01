---
document_id: DOC-VPN-01
titre: Configurer le VPN sur Windows
type: procedure
categorie: vpn
systeme: windows
version: "2.1"
statut: actif
format: pdf
---

# Configurer le VPN sur Windows

Référence : DOC-VPN-01
Version : 2.1
Système : Windows 11
Public : utilisateurs en télétravail ou hors site

## Prérequis

- Un portable Windows 11 fourni par l'entreprise, par exemple le poste d'Imane.
- Le Client VPN ResolvIT 5.1 déjà installé.
- Un compte professionnel actif.
- Une connexion Internet opérationnelle, Wi-Fi ou partage de connexion.
- L'adresse du concentrateur : vpn.resolvit.example

## Étapes

Étape 1 : Vérifier que le poste accède à Internet. Ouvrir le navigateur et charger une page externe. Si aucune page ne s'affiche, traiter d'abord la connexion Wi-Fi ou filaire, puis revenir à cette procédure.

Étape 2 : Ouvrir le menu Démarrer, puis lancer Client VPN ResolvIT. Attendre que la fenêtre principale affiche l'état Déconnecté.
Attention : ne pas installer un autre client VPN personnel. Seul le Client VPN ResolvIT 5.1 est autorisé sur les postes Windows de l'entreprise.

Étape 3 : Dans le champ Concentrateur, saisir vpn.resolvit.example. Laisser le profil Teletravail sélectionné. Cliquer sur Enregistrer si le profil n'était pas déjà présent.

Étape 4 : Cliquer sur Connecter. Saisir l'identifiant professionnel dans la fenêtre du client VPN, puis le mot de passe uniquement dans cette fenêtre locale du poste.
Attention : l'assistant ResolvIT ne demande jamais de mot de passe. Ne jamais communiquer son mot de passe par message, ticket ou conversation.

Étape 5 : Attendre que l'état passe à Connecté. L'icône du client dans la barre des tâches doit rester stable pendant au moins une minute.

Étape 6 : Tester l'accès à l'intranet interne et à la messagerie. Ouvrir ensuite un dossier métier habituel pour confirmer que le tunnel VPN fonctionne.

## Si le problème persiste

Si le problème persiste après ces étapes, noter le message d'erreur affiché par le Client VPN ResolvIT, l'heure de l'échec et le réseau utilisé, puis demander la création d'un ticket. Ne pas désinstaller le client sans consigne du support.
