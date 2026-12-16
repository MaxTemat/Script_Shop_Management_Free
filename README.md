<p align="center">
  <img src="script_shop_management/static/description/icon.png" alt="Script Shop Management" width="140">
</p>

<h1 align="center">Script Shop Management</h1>
<p align="center"><b>Version gratuite</b> &middot; Odoo 19.0 &middot; LGPL-3</p>

Gérez vos **boutiques locales** (points de vente) depuis une seule application Odoo : les produits de chaque boutique,
les achats et les dépenses par boutique, deux profils (Utilisateur et Responsable) et un tableau de bord avec graphiques.

## Fonctionnalités

- **Boutiques locales** : tout point de vente peut être marqué « Est une boutique » et recevoir une image.
- **Produits par boutique** : la caisse d'une boutique ne charge que les produits qui lui sont assignés.
- **Boutique de destination** sur les bons de commande d'achat et sur les transferts de stock.
- **Un entrepôt, une boutique** : un entrepôt ne peut être le stock que d'une seule boutique.
- **Menus Achats et Commandes** : les achats qui ont une boutique de destination et les ventes en caisse des boutiques,
  avec recherche rapide par boutique, par article et par auteur (« Enregistré par »).
- **Dépenses diverses** : loyer, électricité, réparations, transport… saisis boutique par boutique, avec leur type,
  leur fournisseur et leur montant. Six types par défaut, modifiables (Configuration › Types de dépenses).
  Une dépense est créée en brouillon puis confirmée ; seul le Responsable peut l'annuler ou la remettre en brouillon.
- **Deux profils** :
  - *Utilisateur* (le personnel de la boutique) : enregistre les ventes, les achats et les dépenses, et ne voit que ce
    qu'il a enregistré dans les menus du module. Pas de tableau de bord ni de configuration.
  - *Responsable* (le gérant) : voit tout, toutes boutiques confondues, ouvre le tableau de bord, annule, configure.
  - Les applications natives (Point de vente, Achats) restent inchangées : clôture de caisse, remboursements et
    réceptions fonctionnent normalement, même avec plusieurs vendeurs.
- **Graphiques** : courbes du CA, des achats et des dépenses, CA par boutique, dépenses par type, détail par
  boutique, produits les plus et les moins vendus.
- **Tableau de bord** (Responsable) : une carte par boutique et une carte « Toutes les boutiques », sélecteur de période,
  quatre indicateurs (achats, ventes locales, stock, dépenses diverses). Un clic ouvre la liste filtrée.
- **Langues** : anglais et français.

## Besoin de plus ?

**Script Shop Management Pro** (extension payante) ajoute les boutiques en ligne liées à vos boutiques locales, le stock
partagé, le menu Commandes unifié (caisse + site), le tableau de bord du stock, la comparaison
en ligne contre local, et surtout la **comptabilité** : dépenses avec facture fournisseur et paiement, pertes de produits
sorties du stock, dettes clients et fournisseurs, CA réel encaissé et **bénéfice net estimé**.

## Installation

1. Copier le dossier `script_shop_management` dans le chemin des addons d'Odoo.
2. Mettre à jour la liste des applications et installer **Script Shop Management**.

Dépendances : `point_of_sale`, `purchase`, `stock`.

## Prise en main

1. Donner à chaque personne son profil *Script Shop Management* : Utilisateur (vendeur) ou Responsable (gérant).
2. Configuration du point de vente : cocher **Est une boutique** et ajouter une image. Donner à chaque boutique son entrepôt.
3. Sur les produits, renseigner **Disponible dans les boutiques**.
4. Saisir les dépenses dans **Script Shop Management › Dépenses**, puis les confirmer.
5. Le Responsable ouvre **Script Shop Management › Tableau de bord**.

> Ce module contient du code Python : il n'est pas compatible avec Odoo Online (Odoo.sh ou installation sur serveur).

## Auteur

**Script Consulting** &middot; licence LGPL-3.
