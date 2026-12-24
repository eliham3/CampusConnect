
import os
import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from matching.models import CategorieCompetence, Classer
from accounts.models import Competence

associations = {
    "Programmation": [
        "Python", "C", "Java", "Algorithmique",
        "Structures de données"
    ],
    "Développement web": [
        "HTML", "CSS", "JavaScript", "Django"
    ],
    "Bases de données": [
        "SQL", "PostgreSQL", "MariaDB (MySQL)", "MERISE"
    ],
    "Intelligence artificielle et Data": [
        "Intelligence artificielle", "Machine Learning",
        "Analyse de données", "NumPy", "Pandas"
    ],
    "Réseaux et systèmes": [
        "Réseaux informatiques", "Linux",
        "Administration système"
    ],
    "Bureautique": [
        "Word", "Excel", "PowerPoint"
    ],
    "Design et multimédia": [
        "Figma", "Canva", "Design graphique"
    ],
}

for nom_categorie, competences in associations.items():
    try:
        categorie = CategorieCompetence.objects.get(
            libelle_categorie=nom_categorie
        )
    except CategorieCompetence.DoesNotExist:
        print(f"Catégorie introuvable : {nom_categorie}")
        continue

    for nom_competence in competences:
        try:
            competence = Competence.objects.get(libelle=nom_competence)
            Classer.objects.get_or_create(
                id_categorie=categorie,
                id_competence=competence
            )
            print(f"Associée : {nom_competence}")
        except Competence.DoesNotExist:
            print(f"Compétence introuvable : {nom_competence}")

print("Terminé !")
