from django.urls import path
from . import views

app_name = "mentoring"

urlpatterns = [
    path(
        "creer-profil/",
        views.creer_profil_accompagnement,
        name="creer_profil_accompagnement",
    ),
    path(
        "mon-profil/",
        views.mon_profil_accompagnement,
        name="mon_profil_accompagnement",
    ),
    path(
        "mon-profil/changer-statut/",
        views.changer_statut_profil,
        name="changer_statut_profil",
    ),
    path(
        "accompagnateurs/",
        views.liste_accompagnateurs,
        name="liste_accompagnateurs",
    ),
    path(
        "demande/<int:id_profil>/",
        views.envoyer_demande_accompagnement,
        name="envoyer_demande_accompagnement",
    ),
    path(
        "demandes-recues/",
        views.demandes_recues,
        name="demandes_recues",
    ),
    path(
        "mes-demandes/",
        views.mes_demandes_accompagnement,
        name="mes_demandes_accompagnement",
    ),
    path(
        "demande/<int:id_demande>/renouveler/",
        views.renouveler_demande_accompagnement,
        name="renouveler_demande_accompagnement",
    ),
    path(
        "demande/<int:id_demande>/traiter/",
        views.traiter_demande,
        name="traiter_demande",
    ),
    path(
        "accompagnement/<int:id_accompagnement>/terminer/",
        views.terminer_accompagnement,
        name="terminer_accompagnement",
    ),
    path(
        "accompagnement/<int:id_accompagnement>/annuler/",
        views.annuler_accompagnement,
        name="annuler_accompagnement",
    ),
]
