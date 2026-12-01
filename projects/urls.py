from django.urls import path

from . import views

urlpatterns = [
    path("", views.liste_projets, name="liste_projets"),
    path("creer/", views.creer_projet, name="creer_projet"),
    path("<int:id_projet>/", views.detail_projet, name="detail_projet"),
    path(
        "<int:id_projet>/signaler/",
        views.signaler_projet,
        name="signaler_projet",
    ),
    path(
        "<int:id_projet>/candidater/",
        views.candidater_projet,
        name="candidater_projet",
    ),
    path(
        "<int:id_projet>/candidatures/",
        views.liste_candidatures,
        name="liste_candidatures",
    ),
    path(
        "candidatures/<int:id_candidature>/<str:decision>/",
        views.traiter_candidature,
        name="traiter_candidature",
    ),
    path(
        "<int:id_projet>/retirer-membre/<int:id_etudiant>/",
        views.retirer_membre,
        name="retirer_membre",
    ),
    path(
        "<int:id_projet>/quitter/",
        views.quitter_projet,
        name="quitter_projet",
    ),
    path(
        "<int:id_projet>/transfert/",
        views.demander_transfert,
        name="demander_transfert",
    ),
    path(
        "transferts/<int:id_transfert>/<str:decision>/",
        views.traiter_transfert,
        name="traiter_transfert",
    ),
    path(
        "<int:id_projet>/changer-statut/",
        views.changer_statut_projet,
        name="changer_statut_projet",
    ),
]
