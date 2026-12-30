import os
import io
import hmac
import secrets
from functools import wraps
from datetime import date, datetime, timedelta
from decimal import Decimal

import mysql.connector
from mysql.connector import Error, IntegrityError
from flask import Flask, render_template, request, redirect, url_for, flash, session



def charger_env(chemin=".env"):
    """Lit un fichier .env (CLE=valeur) s'il existe. Ce fichier n'est JAMAIS mis dans le ZIP ni sur GitHub."""
    chemin = os.path.join(os.path.dirname(os.path.abspath(__file__)), chemin)
    if not os.path.exists(chemin):
        return
    with open(chemin, encoding="utf-8") as f:
        for ligne in f:
            ligne = ligne.strip()
            if ligne and not ligne.startswith("#") and "=" in ligne:
                cle, valeur = ligne.split("=", 1)
                os.environ.setdefault(cle.strip(), valeur.strip().strip('"').strip("'"))


charger_env()

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024  # photos : 10 Mo max
DOSSIER_PLATS = os.path.join(app.root_path, "static", "img", "plats")
# Clé de session : définie dans .env, sinon générée au hasard à chaque démarrage (aucune clé écrite dans le code)
app.secret_key = os.environ.get("SECRET_KEY") or secrets.token_hex(32)

# Paramètres MySQL (XAMPP par défaut : root sans mot de passe).
# Vous pouvez aussi les définir avec les variables d'environnement DB_HOST, DB_USER, DB_PASSWORD, DB_NAME.
DB_CONFIG = {
    "host": os.environ.get("DB_HOST", "localhost"),
    "user": os.environ.get("DB_USER", "root"),
    "password": os.environ.get("DB_PASSWORD", ""),
    "database": os.environ.get("DB_NAME", "restaurant_db"),
}

DUREE_RESERVATION = timedelta(hours=2)  # une table est occupée 2h après l'heure de réservation


# Informations du restaurant (affichées sur toutes les pages) : modifiez ici.
SITE = {
    "nom": "Food",
    "ville": "Berkane, Maroc",
    "instagram_nom": "@food.berkane",
    "instagram_url": "https://www.instagram.com/",   # mettre le lien exact du compte
    "facebook_nom": "Food Berkane",
    "facebook_url": "https://www.facebook.com/",     # mettre le lien exact de la page
    "carte_url": "https://www.google.com/maps?q=Berkane,Maroc&output=embed",
}


@app.context_processor
def infos_site():
    return {"site": SITE}


# ---------- Authentification (espace gestion) ----------
# Le mot de passe n'est PAS dans le code : il vient de la variable ADMIN_PASSWORD (fichier .env).
def admin_requis(vue):
    @wraps(vue)
    def enveloppe(*args, **kwargs):
        if not session.get("admin"):
            flash("Connectez-vous pour accéder à l'espace gestion.", "error")
            return redirect(url_for("connexion", next=request.path))
        return vue(*args, **kwargs)
    return enveloppe


@app.route("/connexion", methods=["GET", "POST"])
def connexion():
    suivant = request.args.get("next", "")
    if not suivant.startswith("/") or suivant.startswith("//"):
        suivant = url_for("index")
    if request.method == "POST":
        attendu = os.environ.get("ADMIN_PASSWORD", "")
        saisi = request.form.get("mot_de_passe", "")
        if not attendu:
            flash("Aucun mot de passe n'est configuré (voir le fichier .env).", "error")
        elif hmac.compare_digest(saisi.encode(), attendu.encode()):
            session.clear()
            session["admin"] = True
            flash("Connexion réussie.", "success")
            return redirect(suivant)
        else:
            flash("Mot de passe incorrect.", "error")
    return render_template("connexion.html", suivant=suivant)


@app.route("/deconnexion", methods=["POST"])
def deconnexion():
    session.clear()
    flash("Vous êtes déconnecté.", "success")
    return redirect(url_for("accueil"))


def sauver_photo(fichier, plat_id):
    """Enregistre la photo envoyée dans static/img/plats/<id>.jpg (redimensionnée). Retourne True si OK."""
    if not fichier or not fichier.filename:
        return True  # pas de photo envoyée : rien à faire
    try:
        from PIL import Image
        img = Image.open(io.BytesIO(fichier.read())).convert("RGB")
        img.thumbnail((900, 900))
        os.makedirs(DOSSIER_PLATS, exist_ok=True)
        img.save(os.path.join(DOSSIER_PLATS, f"{plat_id}.jpg"), "JPEG", quality=85, optimize=True)
        return True
    except Exception:
        return False


@app.errorhandler(Error)
def erreur_base_de_donnees(err):
    """Message clair si MySQL est éteint ou si la base n'existe pas."""
    return render_template("erreur.html", detail=str(err)), 500

def get_db():
    return mysql.connector.connect(**DB_CONFIG)

@app.route("/")
def accueil():
    """Page d'accueil : uniquement la photo « Bienvenue chez Food »."""
    return render_template("accueil.html")


@app.route("/menu")
def menu():
    """Page du menu : les plats, puis « Notre ambiance »."""
    conn = get_db()
    cur = conn.cursor(dictionary=True)
    cur.execute("SELECT * FROM plat WHERE disponible=1 ORDER BY id")
    plats = cur.fetchall()
    cur.close()
    conn.close()
    return render_template("menu.html", plats=plats)


@app.route("/gestion")
@admin_requis
def index():
    conn = get_db()
    cur = conn.cursor(dictionary=True)
    cur.execute("SELECT * FROM plat ORDER BY id DESC")
    plats = cur.fetchall()
    cur.execute("SELECT * FROM table_resto ORDER BY numero")
    tables = cur.fetchall()
    cur.execute("""
        SELECT r.*, t.numero
        FROM reservation r
        JOIN table_resto t ON r.id_table = t.id
        ORDER BY r.date_resa DESC, r.heure_resa DESC
    """)
    reservations = cur.fetchall()
    # Statut des tables AUJOURD'HUI : réservée si une réservation existe ce jour-là
    cur.execute("SELECT DISTINCT id_table FROM reservation WHERE date_resa = CURDATE()")
    reservees = {row["id_table"] for row in cur.fetchall()}
    for t in tables:
        t["statut"] = "reservee" if t["id"] in reservees else "libre"
    cur.close()
    conn.close()
    return render_template("index.html", plats=plats, tables=tables, reservations=reservations)

@app.route("/plats/ajouter", methods=["GET", "POST"])
@admin_requis
def ajouter_plat():
    if request.method == "POST":
        nom = request.form.get("nom", "").strip()
        prix = request.form.get("prix", "").strip()
        disponible = 1 if request.form.get("disponible") else 0
        if not nom or not prix:
            flash("Veuillez remplir le nom et le prix.", "error")
            return redirect(url_for("ajouter_plat"))
        try:
            prix = Decimal(prix)
            if prix <= 0:
                raise ValueError
        except Exception:
            flash("Le prix doit être un nombre positif.", "error")
            return redirect(url_for("ajouter_plat"))
        conn = get_db()
        cur = conn.cursor()
        cur.execute("INSERT INTO plat (nom, prix, disponible) VALUES (%s, %s, %s)",
                    (nom, prix, disponible))
        conn.commit()
        nouveau_id = cur.lastrowid
        cur.close()
        conn.close()
        if not sauver_photo(request.files.get("photo"), nouveau_id):
            flash("Plat ajouté, mais la photo n'est pas une image valide.", "error")
            return redirect(url_for("index"))
        flash("Plat ajouté avec succès.", "success")
        return redirect(url_for("index"))
    return render_template("plat_form.html", titre="Ajouter un plat", plat=None)

@app.route("/plats/modifier/<int:plat_id>", methods=["GET", "POST"])
@admin_requis
def modifier_plat(plat_id):
    conn = get_db()
    cur = conn.cursor(dictionary=True)
    cur.execute("SELECT * FROM plat WHERE id = %s", (plat_id,))
    plat = cur.fetchone()
    if not plat:
        cur.close()
        conn.close()
        flash("Plat introuvable.", "error")
        return redirect(url_for("index"))
    if request.method == "POST":
        nom = request.form.get("nom", "").strip()
        prix = request.form.get("prix", "").strip()
        disponible = 1 if request.form.get("disponible") else 0
        try:
            prix = Decimal(prix)
            if not nom or prix <= 0:
                raise ValueError
        except Exception:
            cur.close()
            conn.close()
            flash("Vérifiez le nom et le prix.", "error")
            return redirect(url_for("modifier_plat", plat_id=plat_id))
        cur.execute("UPDATE plat SET nom=%s, prix=%s, disponible=%s WHERE id=%s",
                    (nom, prix, disponible, plat_id))
        conn.commit()
        cur.close()
        conn.close()
        if not sauver_photo(request.files.get("photo"), plat_id):
            flash("Plat modifié, mais la photo n'est pas une image valide.", "error")
            return redirect(url_for("index"))
        flash("Plat modifié avec succès.", "success")
        return redirect(url_for("index"))
    cur.close()
    conn.close()
    return render_template("plat_form.html", titre="Modifier un plat", plat=plat)

@app.route("/plats/supprimer/<int:plat_id>", methods=["POST"])
@admin_requis
def supprimer_plat(plat_id):
    conn = get_db()
    cur = conn.cursor()
    try:
        cur.execute("DELETE FROM plat WHERE id = %s", (plat_id,))
        conn.commit()
        flash("Plat supprimé.", "success")
    except IntegrityError:
        # Le plat figure dans des commandes : on le garde mais on le rend indisponible
        conn.rollback()
        cur.execute("UPDATE plat SET disponible = 0 WHERE id = %s", (plat_id,))
        conn.commit()
        flash("Ce plat est utilisé dans des commandes : il ne peut pas être supprimé, "
              "il a été marqué comme indisponible.", "error")
    cur.close()
    conn.close()
    return redirect(url_for("index"))

@app.route("/reservations/ajouter", methods=["GET", "POST"])
def ajouter_reservation():
    conn = get_db()
    cur = conn.cursor(dictionary=True)
    cur.execute("SELECT * FROM table_resto ORDER BY numero")
    tables = cur.fetchall()
    form = {}
    if request.method == "POST":
        form = request.form
        nom = request.form.get("nom_client", "").strip()
        date_resa = request.form.get("date_resa", "")
        heure_resa = request.form.get("heure_resa", "")
        nb = request.form.get("nb_personnes", type=int)
        id_table = request.form.get("id_table", type=int)
        erreur = None
        debut = None
        try:
            debut = datetime.strptime(f"{date_resa} {heure_resa[:5]}", "%Y-%m-%d %H:%M")
        except ValueError:
            erreur = "Date ou heure invalide."
        table = next((t for t in tables if t["id"] == id_table), None)
        if not erreur and (not nom or not nb or not table):
            erreur = "Tous les champs sont obligatoires."
        if not erreur and nb <= 0:
            erreur = "Le nombre de personnes doit être positif."
        if not erreur and debut < datetime.now() - timedelta(minutes=1):
            erreur = "La date et l'heure doivent être dans le futur."
        if not erreur and nb > table["places"]:
            erreur = f"La table {table['numero']} n'a que {table['places']} places."
        if not erreur:
            # conflit : même table, même jour, créneaux de 2h qui se chevauchent
            cur.execute("SELECT heure_resa FROM reservation WHERE id_table=%s AND date_resa=%s",
                        (id_table, date_resa))
            for r in cur.fetchall():
                h = r["heure_resa"]
                if isinstance(h, timedelta):  # mysql-connector renvoie TIME en timedelta
                    autre = datetime.strptime(date_resa, "%Y-%m-%d") + h
                else:
                    autre = datetime.strptime(f"{date_resa} {str(h)[:5]}", "%Y-%m-%d %H:%M")
                if abs(autre - debut) < DUREE_RESERVATION:
                    erreur = "Cette table est déjà réservée à ce créneau. Choisissez une autre heure ou table."
                    break
        if erreur:
            flash(erreur, "error")
        else:
            cur.execute("""
                INSERT INTO reservation (nom_client, date_resa, heure_resa, nb_personnes, id_table)
                VALUES (%s, %s, %s, %s, %s)
            """, (nom, date_resa, heure_resa, nb, id_table))
            conn.commit()
            flash("Réservation enregistrée. Merci, à bientôt !", "success")
            cur.close()
            conn.close()
            return redirect(url_for("accueil"))
    cur.close()
    conn.close()
    return render_template("reservation_form.html", tables=tables, form=form,
                           aujourdhui=date.today().isoformat())

@app.route("/reservations/annuler/<int:reservation_id>", methods=["POST"])
@admin_requis
def annuler_reservation(reservation_id):
    conn = get_db()
    cur = conn.cursor()
    cur.execute("DELETE FROM reservation WHERE id=%s", (reservation_id,))
    conn.commit()
    cur.close()
    conn.close()
    flash("Réservation annulée.", "success")
    return redirect(url_for("index"))

@app.route("/commandes/ajouter", methods=["GET", "POST"])
def ajouter_commande():
    conn = get_db()
    cur = conn.cursor(dictionary=True)
    cur.execute("SELECT * FROM table_resto ORDER BY numero")
    tables = cur.fetchall()
    cur.execute("SELECT * FROM plat WHERE disponible=1 ORDER BY nom")
    plats = cur.fetchall()
    if request.method == "POST":
        id_table = request.form.get("id_table", type=int)
        choix = []
        total = Decimal("0.00")
        for plat in plats:
            qte = request.form.get(f"qte_{plat['id']}", type=int, default=0)
            if qte and qte > 0:
                choix.append((plat["id"], qte))
                total += Decimal(str(plat["prix"])) * qte
        if not id_table or not choix:
            flash("Choisissez une table et au moins un plat.", "error")
        else:
            cur.execute("INSERT INTO commande (id_table, total, statut_commande, payee) VALUES (%s,%s,'en cours',0)",
                        (id_table, total))
            commande_id = cur.lastrowid
            for plat_id, qte in choix:
                cur.execute("INSERT INTO commande_detail (id_commande, id_plat, quantite) VALUES (%s,%s,%s)",
                            (commande_id, plat_id, qte))
            conn.commit()
            flash(f"Commande #{commande_id} créée. Total : {total} DH.", "success")
            cur.close()
            conn.close()
            return redirect(url_for("liste_commandes"))
    cur.close()
    conn.close()
    return render_template("commande_form.html", tables=tables, plats=plats)

@app.route("/commandes")
def liste_commandes():
    conn = get_db()
    cur = conn.cursor(dictionary=True)
    cur.execute("""
        SELECT c.*, t.numero
        FROM commande c JOIN table_resto t ON c.id_table=t.id
        ORDER BY c.id DESC
    """)
    commandes = cur.fetchall()
    cur.execute("""
        SELECT d.id_commande, d.quantite, p.nom, p.prix
        FROM commande_detail d JOIN plat p ON d.id_plat = p.id
        ORDER BY d.id
    """)
    details = {}
    for d in cur.fetchall():
        details.setdefault(d["id_commande"], []).append(d)
    for c in commandes:
        c["lignes"] = details.get(c["id"], [])
    cur.close()
    conn.close()
    return render_template("commandes.html", commandes=commandes)

@app.route("/commandes/<int:commande_id>/statut", methods=["POST"])
def changer_statut(commande_id):
    statut = request.form.get("statut")
    if statut not in ("en cours", "terminee"):
        flash("Statut invalide.", "error")
        return redirect(url_for("liste_commandes"))
    conn = get_db()
    cur = conn.cursor()
    cur.execute("UPDATE commande SET statut_commande=%s WHERE id=%s", (statut, commande_id))
    conn.commit()
    cur.close()
    conn.close()
    flash("Statut de la commande mis à jour.", "success")
    return redirect(url_for("liste_commandes"))

@app.route("/commandes/<int:commande_id>/paiement", methods=["POST"])
def payer_commande(commande_id):
    conn = get_db()
    cur = conn.cursor()
    cur.execute("UPDATE commande SET payee=1 WHERE id=%s", (commande_id,))
    conn.commit()
    cur.close()
    conn.close()
    flash("Paiement marqué comme effectué.", "success")
    return redirect(url_for("liste_commandes"))

if __name__ == "__main__":
    app.run(debug=os.environ.get("FLASK_DEBUG", "1") == "1")
