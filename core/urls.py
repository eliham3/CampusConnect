from django.urls import path
from . import views

urlpatterns = [
    path("", views.accueil, name="accueil"),
    path("dashboard/", views.dashboard, name="dashboard"),
    path("notifications/", views.mes_notifications, name="mes_notifications"),
    path(
        "notifications/<int:id_notification>/lue/",
        views.marquer_notification_lue,
        name="marquer_notification_lue",
    ),
    path(
        "favoris/etudiant/<int:id_etudiant>/ajouter/",
        views.ajouter_favori_etudiant,
        name="ajouter_favori_etudiant",
    ),
    path(
        "favoris/etudiants/",
        views.mes_favoris_etudiants,
        name="mes_favoris_etudiants",
    ),
    path(
        "favoris/etudiant/<int:id_etudiant>/retirer/",
        views.retirer_favori_etudiant,
        name="retirer_favori_etudiant",
    ),
    path(
        "favoris/projet/<int:id_projet>/ajouter/",
        views.ajouter_favori_projet,
        name="ajouter_favori_projet",
    ),
    path(
        "favoris/projets/",
        views.mes_favoris_projets,
        name="mes_favoris_projets",
    ),
    path(
        "favoris/projets/<int:id_favori_projet>/retirer/",
        views.retirer_favori_projet,
        name="retirer_favori_projet",
    ),
]
