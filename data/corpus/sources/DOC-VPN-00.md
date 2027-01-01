---
document_id: DOC-VPN-00
titre: Configurer le VPN sur Windows
type: procedure
categorie: vpn
systeme: windows
version: "1.0"
statut: obsolete
format: pdf
---

# Configurer le VPN sur Windows

Référence : DOC-VPN-00
Version : 1.0
Système : Windows 10
Statut : obsolète, remplacé par DOC-VPN-01
Public : ancienne procédure, ne plus appliquer

## Prérequis

- Un poste Windows 10.
- Internet Explorer 11.
- Le client PPTP hérité, distinct du Client VPN ResolvIT 5.1.
- L'ancien portail : ancien-vpn.resolvit.example

## Étapes

Étape 1 : Ouvrir Internet Explorer 11 et se rendre sur ancien-vpn.resolvit.example. Télécharger le paquet Client PPTP Windows 10.

Étape 2 : Exécuter le programme d'installation hérité en tant qu'administrateur local. Redémarrer le poste lorsque l'installateur le demande.
Attention : cette version 1.0 n'est plus maintenue. Elle ne doit plus être utilisée sur Windows 11.

Étape 3 : Ouvrir le Centre Réseau et partage, puis Créer une connexion d'accès distant. Choisir le type PPTP et saisir l'ancien nom de concentrateur vpn-pptp.resolvit.example.

Étape 4 : Composer la connexion héritée depuis la liste des réseaux Windows. Attendre le message Connecté du client PPTP.

Étape 5 : Vérifier l'accès à l'ancien intranet en ouvrant la page d'accueil interne dans Internet Explorer 11.

## Si le problème persiste

Si le problème persiste avec cette ancienne procédure, ne pas insister : basculer vers la procédure active DOC-VPN-01 pour Windows 11 et le Client VPN ResolvIT 5.1.
