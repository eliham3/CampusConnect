
import os
import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from django.utils import timezone
from accounts.models import Utilisateur, Etudiant, Programme, Niveau

programme = Programme.objects.get(libelle_programme="Informatique")

niveaux = {
    "Licence 1": Niveau.objects.get(libelle_niveau="Licence 1"),
    "Licence 2": Niveau.objects.get(libelle_niveau="Licence 2"),
    "Licence 3": Niveau.objects.get(libelle_niveau="Licence 3"),
}

etudiants = [
    {
        "email": "gr1cenguessan@gmail.com",
        "password": "N@tgr1ce2",
        "nom": "Kouassi",
        "prenom": "Amina",
        "matricule": "CC2026001",
        "niveau": niveaux["Licence 1"],
    },
    {
        "email": "gr1ceelicama@gmail.com",
        "password": "N@tgr1ce2",
        "nom": "Koffi",
        "prenom": "Yann",
        "matricule": "CC2026002",
        "niveau": niveaux["Licence 2"],
    },
    {
        "email": "eli2@gmail.com",
        "password": "N@tgr1ce2",
        "nom": "N'Guessan",
        "prenom": "Sarah",
        "matricule": "CC2026003",
        "niveau": niveaux["Licence 3"],
    },
]

for data in etudiants:
    utilisateur, cree = Utilisateur.objects.get_or_create(
        email=data["email"],
        defaults={
            "type_compte": "ETUDIANT",
            "is_active": True,
        },
    )

    if cree:
        utilisateur.set_password(data["password"])
        utilisateur.save()

    Etudiant.objects.get_or_create(
        id_utilisateur=utilisateur,
        defaults={
            "nom": data["nom"],
            "prenom": data["prenom"],
            "matricule": data["matricule"],
            "statut_compte": "ACTIF",
            "date_inscription": timezone.now(),
            "id_programme": programme,
            "id_niveau": data["niveau"],
        },
    )

print("Nombre d'étudiants :", Etudiant.objects.count())

from accounts.models import Competence, CentreInteret

competences = [
    "Python",
    "Java",
    "JavaScript",
    "HTML",
    "CSS",
    "Django",
    "SQL",
    "C",
    "C++",
    "PHP",
    "Développement web",
    "Développement mobile",
    "Réseaux informatiques",
    "Intelligence artificielle",
    "Analyse de données",
]

for libelle in competences:
    Competence.objects.get_or_create(libelle=libelle)

centres_interet = [
    "Développement logiciel",
    "Intelligence artificielle",
    "Cybersécurité",
    "Entrepreneuriat",
    "Design UI/UX",
    "Robotique",
    "Data Science",
    "Réseaux informatiques",
]

for libelle in centres_interet:
    CentreInteret.objects.get_or_create(libelle=libelle)

print("Compétences :", Competence.objects.count())
print("Centres d'intérêt :", CentreInteret.objects.count())

from accounts.models import AvoirInteret, Maitriser, Rechercher

# Récupération des étudiants
amina = Etudiant.objects.get(matricule="CC2026001")
yann = Etudiant.objects.get(matricule="CC2026002")
sarah = Etudiant.objects.get(matricule="CC2026003")

# Récupération des compétences
competences = {
    c.libelle: c
    for c in Competence.objects.all()
}

# Récupération des centres d'intérêt
interets = {
    i.libelle: i
    for i in CentreInteret.objects.all()
}

# Compétences maîtrisées
competences_maitrisees = [
    (amina, "HTML", "AVANCE"),
    (amina, "CSS", "INTERMEDIAIRE"),
    (amina, "Python", "DEBUTANT"),
    (yann, "Python", "AVANCE"),
    (yann, "Django", "INTERMEDIAIRE"),
    (yann, "SQL", "AVANCE"),
    (sarah, "JavaScript", "AVANCE"),
    (sarah, "HTML", "AVANCE"),
    (sarah, "Développement web", "INTERMEDIAIRE"),
]

for etudiant, competence, niveau in competences_maitrisees:
    Maitriser.objects.get_or_create(
        id_etudiant=etudiant,
        id_competence=competences[competence],
        defaults={"niveau_maitrise": niveau},
    )

# Compétences recherchées
competences_recherchees = [
    (amina, "Django"),
    (amina, "JavaScript"),
    (yann, "Intelligence artificielle"),
    (yann, "Analyse de données"),
    (sarah, "Python"),
    (sarah, "SQL"),
]

for etudiant, competence in competences_recherchees:
    Rechercher.objects.get_or_create(
        id_etudiant=etudiant,
        id_competence=competences[competence],
    )

# Centres d'intérêt
interets_etudiants = [
    (amina, "Design UI/UX"),
    (amina, "Développement logiciel"),
    (yann, "Intelligence artificielle"),
    (yann, "Data Science"),
    (sarah, "Cybersécurité"),
    (sarah, "Réseaux informatiques"),
]

for etudiant, interet in interets_etudiants:
    AvoirInteret.objects.get_or_create(
        id_etudiant=etudiant,
        id_centre_interet=interets[interet],
    )

print("Compétences maîtrisées :", Maitriser.objects.count())
print("Compétences recherchées :", Rechercher.objects.count())
print("Centres d'intérêt attribués :", AvoirInteret.objects.count())

amina = Etudiant.objects.get(matricule="CC2026001")
yann = Etudiant.objects.get(matricule="CC2026002")
sarah = Etudiant.objects.get(matricule="CC2026003")

from datetime import time
from accounts.models import CreneauDisponibilite

creneaux = [
    # Amina
    (amina, 1, time(14, 0), time(16, 0)),
    (amina, 3, time(10, 0), time(12, 0)),
    (amina, 6, time(9, 0), time(11, 0)),

    # Yann
    (yann, 2, time(15, 0), time(17, 0)),
    (yann, 4, time(10, 0), time(12, 0)),
    (yann, 6, time(14, 0), time(16, 0)),

    # Sarah
    (sarah, 1, time(9, 0), time(11, 0)),
    (sarah, 4, time(14, 0), time(16, 0)),
    (sarah, 7, time(10, 0), time(12, 0)),
]

for etudiant, jour, debut, fin in creneaux:
    CreneauDisponibilite.objects.get_or_create(
        id_etudiant=etudiant,
        jour=jour,
        heure_debut=debut,
        heure_fin=fin,
    )

print("Créneaux de disponibilité :", CreneauDisponibilite.objects.count())