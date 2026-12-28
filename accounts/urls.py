
from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

urlpatterns = [
    # Inscription
    path(
        "inscription/",
        views.inscription_etudiant,
        name="inscription_etudiant",
    ),
    path(
        "inscription/confirmation/",
        views.inscription_confirmation,
        name="inscription_confirmation",
    ),

    # Connexion et déconnexion
    path(
        "connexion/",
        views.connexion_etudiant,
        name="connexion_etudiant",
    ),
    path(
        "deconnexion/",
        views.deconnexion_etudiant,
        name="deconnexion_etudiant",
    ),


    # Mot de passe
    path(
        "changer-mot-de-passe/",
        views.changer_mot_de_passe,
        name="changer_mot_de_passe",
    ),

    # Réinitialisation du mot de passe
    path(
        "password-reset/",
        auth_views.PasswordResetView.as_view(
            template_name="accounts/password_reset_form.html"
        ),
        name="password_reset",
    ),
    path(
        "password-reset/done/",
        auth_views.PasswordResetDoneView.as_view(
            template_name="accounts/password_reset_done.html"
        ),
        name="password_reset_done",
    ),
    path(
        "reset/<uidb64>/<token>/",
        auth_views.PasswordResetConfirmView.as_view(
            template_name="accounts/password_reset_confirm.html"
        ),
        name="password_reset_confirm",
    ),
    path(
        "reset/done/",
        auth_views.PasswordResetCompleteView.as_view(
            template_name="accounts/password_reset_complete.html"
        ),
        name="password_reset_complete",
    ),

    # Profil étudiant
    path(
        "mon-profil/",
        views.mon_profil,
        name="modifier_mon_profil",
    ),

    # Compétences
    path(
        "mes-competences/",
        views.mes_competences,
        name="mes_competences",
    ),
    path(
        "mes-competences-recherchees/",
        views.mes_competences_recherchees,
        name="mes_competences_recherchees",
    ),

    # Centres d'intérêt
    path(
        "mes-centres-interet/",
        views.mes_centres_interet,
        name="mes_centres_interet",
    ),

    # Disponibilités
    path(
        "mes-disponibilites/",
        views.mes_disponibilites,
        name="mes_disponibilites",
    ),

    # Gestion du compte
    path(
        "desactiver-mon-compte/",
        views.desactiver_mon_compte,
        name="desactiver_mon_compte",
    ),
    path(
        "demander-suppression/",
        views.demander_suppression_compte,
        name="demander_suppression_compte",
    ),
    path(
        "annuler-suppression/",
        views.annuler_suppression_compte,
        name="annuler_suppression_compte",
    ),

    # Modification du matricule
    path(
        "modifier-matricule/",
        views.demander_modification_matricule,
        name="demander_modification_matricule",
    ),

        # Réactivation après désactivation pour inactivité
    path(
        "reactivation-inactivite/",
        views.demander_reactivation_inactivite,
        name="demander_reactivation_inactivite",
    ),
    path(
        "reactivation-inactivite/confirmer/<str:token>/",
        views.confirmer_reactivation_inactivite,
        name="confirmer_reactivation_inactivite",
    ),

    # Confirmation de l'activité du compte
    path(
        "confirmer-activite/<str:token>/",
        views.confirmer_activite,
        name="confirmer_activite",
    ),
]
