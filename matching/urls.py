from django.urls import path
from . import views

urlpatterns = [
    path("etudiants/", views.rechercher_etudiants, name="rechercher_etudiants"),
    path("profil/", views.mon_profil, name="mon_profil"),
    path(
        "profil/<int:id_etudiant>/",
        views.profil_etudiant,
        name="profil_etudiant",
    ),
    path(
        "profil/<int:id_etudiant>/signaler/",
        views.signaler_etudiant,
        name="signaler_etudiant",
    ),
    path("competences/", views.mes_competences, name="mes_competences"),
    path(
        "competences/modifier/<int:id_competence>/",
        views.modifier_competence,
        name="modifier_competence",
    ),
    path(
        "competences/supprimer/<int:id_competence>/",
        views.supprimer_competence,
        name="supprimer_competence",
    ),
    path(
        "competences/proposer/",
        views.proposer_competence,
        name="proposer_competence",
    ),
    path(
        "admin/propositions-competences/",
        views.gerer_propositions_competences,
        name="gerer_propositions_competences",
    ),
    path(
        "admin/propositions-competences/<int:id_proposition>/accepter/",
        views.accepter_proposition_competence,
        name="accepter_proposition_competence",
    ),
    path(
        "admin/propositions-competences/<int:id_proposition>/refuser/",
        views.refuser_proposition_competence,
        name="refuser_proposition_competence",
    ),
]
