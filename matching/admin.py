from django.contrib import admin
from .models import (
    CategorieCompetence,
    PropositionCompetence,
)


@admin.register(CategorieCompetence)
class CategorieCompetenceAdmin(admin.ModelAdmin):
    list_display = ("id_categorie", "libelle_categorie")
    search_fields = ("libelle_categorie",)


@admin.register(PropositionCompetence)
class PropositionCompetenceAdmin(admin.ModelAdmin):
    list_display = (
        "id_proposition",
        "libelle_propose",
        "id_etudiant",
        "statut_proposition",
        "date_proposition",
    )
    list_filter = ("statut_proposition", "date_proposition")
    search_fields = (
        "libelle_propose",
        "id_etudiant__nom",
        "id_etudiant__prenom",
        "id_etudiant__matricule",
    )
    readonly_fields = ("date_proposition",)
