
from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

urlpatterns = [
    path("inscription/", views.inscription_etudiant, name="inscription_etudiant"),
    path(
        "inscription/confirmation/",
        views.inscription_confirmation,
        name="inscription_confirmation",
    ),
    path("connexion/", views.connexion_etudiant, name="connexion_etudiant"),
    path("deconnexion/", views.deconnexion_etudiant, name="deconnexion_etudiant"),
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
]
