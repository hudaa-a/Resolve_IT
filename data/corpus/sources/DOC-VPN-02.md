---
document_id: DOC-VPN-02
titre: Configurer le VPN sur macOS
type: procedure
categorie: vpn
systeme: macos
version: "1.4"
statut: actif
format: pdf
---

# Configurer le VPN sur macOS

Référence : DOC-VPN-02
Version : 1.4
Système : macOS 14
Public : utilisateurs Mac, sur site ou en télétravail

## Prérequis

- Un Mac fourni par l'entreprise, par exemple le portable d'Omar.
- macOS 14 ou version ultérieure autorisée.
- Le Client VPN ResolvIT pour macOS déjà installé depuis le catalogue interne.
- Un compte professionnel actif.
- L'adresse du concentrateur : vpn.resolvit.example

## Étapes

Étape 1 : Vérifier la connexion Internet du Mac. Ouvrir Safari et charger une page externe. Si le Wi-Fi est coupé, rétablir d'abord le réseau local.

Étape 2 : Ouvrir le Launchpad, puis lancer Client VPN ResolvIT. Autoriser l'extension réseau si macOS affiche une demande système.
Attention : n'accepter l'extension que si la fenêtre indique Client VPN ResolvIT. Refuser toute extension d'un éditeur inconnu.

Étape 3 : Choisir le profil Teletravail et vérifier que le concentrateur affiché est vpn.resolvit.example. Ne pas créer de profil IKEv2 manuel dans Réglages Système.

Étape 4 : Cliquer sur Connecter. Saisir l'identifiant professionnel, puis le mot de passe uniquement dans la fenêtre du client VPN.
Attention : l'assistant ResolvIT ne demande jamais de mot de passe. Le mot de passe reste dans la fenêtre locale du Mac.

Étape 5 : Attendre l'état Connecté dans la barre des menus. Patienter une minute pour confirmer que le tunnel reste stable.

Étape 6 : Ouvrir l'intranet interne et la messagerie pour vérifier que les ressources de l'entreprise répondent.

## Si le problème persiste

Si le problème persiste, relever le message du Client VPN ResolvIT, la version de macOS et le réseau utilisé, puis demander un ticket. Ne pas supprimer le profil VPN sans consigne du support.
