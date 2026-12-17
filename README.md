<p align="center">
  <img src="script_shop_management/static/description/icon.png" alt="Script Shop Management" width="140">
</p>

<h1 align="center">Script Shop Management</h1>
<p align="center"><b>Version gratuite</b> &middot; Odoo 19.0 &middot; LGPL-3</p>

Gérez vos **boutiques locales** (points de vente) depuis une seule application Odoo : produits, achats, stock, dépenses
et dettes reliées à la comptabilité, et un tableau de bord qui dit ce que chaque boutique vous rapporte vraiment.

## Fonctionnalités

- **Boutiques locales** : tout point de vente peut être marqué « Est une boutique » et recevoir une image.
- **Produits par boutique** : la caisse d'une boutique ne charge que les produits qui lui sont assignés.
- **Boutique de destination** sur les bons de commande d'achat et sur les transferts de stock.
- **Un entrepôt, une boutique** : un entrepôt ne peut être le stock que d'une seule boutique.
- **Menus Achats et Commandes** : les achats et les ventes en caisse des boutiques, avec recherche rapide par boutique,
  par article et par auteur (« Enregistré par »).
- **Menu Stock** : les articles de chaque boutique en cartes (en stock, stock faible, rupture), vue liste, et historique
  des **Transferts**.
- **Dépenses reliées à la comptabilité** : facture fournisseur et paiement créés automatiquement, pertes de produits
  sorties du stock (détails plus bas).
- **Dettes clients et fournisseurs reliées à la comptabilité** (détails plus bas).
- **Tableau de bord** (Responsable) : une carte par boutique et une carte « Toutes les boutiques », sélecteur de période,
  achats, ventes locales, CA réel encaissé, stock, **bénéfice net estimé**, dépenses et dettes à ce jour. Les
  indicateurs ouvrent les listes filtrées.
- **Graphiques** : courbes du CA, des achats et des dépenses, CA par boutique, dépenses par type, détail par
  boutique avec ses dettes, produits les plus et les moins vendus.
- **Deux profils** : *Utilisateur* (le personnel) et *Responsable* (le gérant), voir le tableau des droits.
- **Multi-sociétés** et **langues** : anglais et français.

## Dépenses reliées à la comptabilité

- **Compte de charge** sur chaque type de dépense (menu *Configuration*, Responsable). Sans compte, la facture prend le
  compte par défaut du journal des achats.
- **À la confirmation** : une **facture fournisseur** est créée et validée (fournisseur, montant tel que payé, sans taxe),
  puis son **paiement** est enregistré dans le journal choisi (espèces, Orange Money, MTN MoMo, banque) et lettré avec
  la facture.
- **Payée plus tard** : la facture reste à payer et une **dette de la boutique** est créée sur cette facture.
- **Annulation** (Responsable) : le paiement et la facture sont annulés aussi. Refusée si la dette de la dépense a
  déjà reçu des paiements.
- **Perte de produits** : produit et quantité ; le montant proposé vaut quantité × prix de revient (modifiable).
  *Sortir du stock* crée un rebut Odoo depuis l'entrepôt de la boutique. Si le stock est insuffisant ou si la boutique
  n'a pas d'entrepôt, rien n'est confirmé. Une sortie de stock est irréversible : la dépense ne peut plus être annulée.

## Dettes

Menu **Dettes** : **À recevoir** (un client doit de l'argent à la boutique : vente à crédit) et **À payer** (la
boutique doit de l'argent : fournisseur, prêteur, dépense réglée plus tard).

- **Dette liée à une commande** (caisse ou achat) : elle réutilise la facture de la commande. Si la commande
  n'est pas encore facturée, elle est facturée par la méthode native d'Odoo. Pas de double comptage : la vente reste
  dans le CA, la dette dit seulement qu'elle n'est pas encore encaissée.
- **Dette sans commande** (crédit au comptoir, prêt, réparation…) : elle crée sa propre facture client ou fournisseur.
- **Paiements partiels** : bouton *Enregistrer un paiement* avec le journal (espèces, mobile money, banque). Chaque
  paiement est un paiement comptable lettré avec la facture. Un paiement saisi directement en comptabilité réduit
  aussi le reste à payer.
- États **Ouverte**, **Partiellement payée**, **Payée**, **Annulée** ; une dette échue non soldée est **en retard**
  (en rouge). Filtres *En retard* et *Échéance dans 7 jours*.
- Une commande déjà entièrement payée et un remboursement de caisse sont refusés comme dettes, avec un message clair.

## CA réel encaissé et bénéfice net estimé

- **Ventes** : ventes hors taxes, nettes des remboursements.
- **CA réel (encaissé)** = ventes HT + ventes à crédit HT (dettes clients sans commande) − ce que les clients doivent
  encore, HT. Une vente à crédit ne compte qu'au fur et à mesure de l'encaissement ; le montant non encaissé est
  affiché sous la carte.
- **Bénéfice net estimé** = CA réel − coût des produits vendus − dépenses confirmées de la période. Négatif, la carte
  devient **Perte nette estimée**, en rouge. Les achats de stock ne sont pas retranchés : la marchandise invendue reste
  dans la carte Stock.
- **Coût des produits vendus** : coût enregistré sur chaque vente en caisse, sinon prix de revient du produit.
- **Dettes à ce jour** : à recevoir et à payer, à la date du jour (pas des chiffres de période), avec le montant en retard.
- C'est une estimation de gestion, pas le résultat comptable officiel (ni amortissements, ni impôt).

## Droits : Utilisateur et Responsable

| | Utilisateur | Responsable |
|---|---|---|
| Ventes en caisse | Oui | Oui |
| Achats, dépenses, dettes et paiements | Enregistre, confirme ses dépenses | Tout |
| Voit (menus du module) | Ses commandes, achats, dépenses et dettes | Tout le monde, toutes les boutiques |
| Quantités en stock | Oui | Oui |
| Tableau de bord (CA, bénéfice) | Non, refusé aussi côté serveur | Oui |
| Corriger, annuler, supprimer, montant d'une dette | Non | Oui |
| Configuration (types de dépenses, boutiques) | Non | Oui |

Les applications natives (Point de vente, Achats, Comptabilité) gardent leurs propres droits. Le filtre et le
regroupement **Enregistré par** permettent au Responsable de suivre chaque utilisateur.

## Vous vendez aussi en ligne ?

**Script Shop Management Pro** (extension payante) gère ensemble vos **boutiques locales et en ligne** : sites web
marqués comme boutiques, stock partagé, commandes de caisse et du site sur une seule liste, ventes en ligne dans le
tableau de bord et comparaison en ligne contre local.

## Installation

1. Copier le dossier `script_shop_management` dans le chemin des addons d'Odoo.
2. Mettre à jour la liste des applications et installer **Script Shop Management**.

Dépendances : `point_of_sale`, `purchase`, `stock`, `account`.

**Mise à jour depuis une version 3.x :** si le Pro est installé, mettez à jour les deux modules en même temps (gratuit
4.0 et Pro 3.0). Les dettes, les dépenses et leurs factures sont conservées. Les dépenses déjà confirmées avec le gratuit
seul restent confirmées, sans facture.

## Prise en main

1. Donner à chaque personne son profil *Script Shop Management* : Utilisateur (vendeur) ou Responsable (gérant).
2. Configuration du point de vente : cocher **Est une boutique** et ajouter une image. Donner à chaque boutique son entrepôt.
3. Sur les produits, renseigner **Disponible dans les boutiques**.
4. Vérifier qu'il existe un journal **Espèces** (et vos journaux de mobile money ou de banque) et un journal des achats.
5. Saisir les **Dépenses** et les **Dettes** dans les menus du module.
6. Le Responsable ouvre **Script Shop Management › Tableau de bord**.

> Ce module contient du code Python : il n'est pas compatible avec Odoo Online (Odoo.sh ou installation sur serveur).

## Auteur

**Script Consulting** &middot; licence LGPL-3.
