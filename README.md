# Application Web Restaurant

Application de gestion simple d'un restaurant réalisée avec Python, Flask, HTML/CSS et MySQL.

## Fonctionnalités
- Ajouter, modifier, supprimer et consulter les plats.
- Consulter les tables et enregistrer/annuler une réservation.
- Créer une commande avec plusieurs plats et quantités.
- Calculer le total automatiquement.
- Modifier le statut d'une commande et marquer son paiement.

## Installation
1. Installer Python et MySQL.
2. Ouvrir MySQL Workbench ou phpMyAdmin et exécuter le contenu de `schema.sql`.
3. Ouvrir un terminal dans ce dossier.
4. Créer un environnement virtuel : `python -m venv venv`
5. Activer-le sous Windows : `venv\\Scripts\\activate`
6. Installer les dépendances : `pip install -r requirements.txt`
7. Créer le fichier `.env` (voir ci-dessous).
8. Lancer : `python app.py`
9. Ouvrir `http://127.0.0.1:5000`

## Configuration (mot de passe de l'espace gestion)
1. Copier `.env.example` en `.env` et remplir `ADMIN_PASSWORD` (et `SECRET_KEY`, ainsi que `DB_PASSWORD` si MySQL en a un).
2. Le fichier `.env` n'est pas versionné (voir `.gitignore`) : aucun mot de passe n'est dans le code.
3. Sur un hébergement cloud, définir ces mêmes noms comme variables d'environnement de la plateforme.

## Pages
- Publiques : Accueil (`/`), Menu et ambiance (`/menu`), Réserver, Nouvelle commande, Commandes.
- Protégée par mot de passe (`/connexion`) : Gestion (`/gestion`) : plats, tables, réservations.

## Remarques
- Avec XAMPP : démarrer Apache + MySQL, puis importer `schema.sql` dans phpMyAdmin (onglet Importer).
- Une table est considérée occupée 2 h après l'heure de réservation ; le nombre de personnes ne doit pas dépasser les places de la table.
- Un plat déjà utilisé dans une commande ne peut pas être supprimé : il est marqué « indisponible ».

## Important
Ce projet est une base de départ pédagogique. Avant une utilisation réelle, renforcer l'authentification, les validations, la gestion des erreurs et la sécurité de configuration. Ne jamais publier un mot de passe ou une clé secrète dans un dépôt public.
