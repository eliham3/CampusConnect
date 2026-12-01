from django.urls import path
from . import views

urlpatterns = [
    path("inscription/", views.inscription_etudiant, name="inscription_etudiant"),
    path("connexion/", views.connexion_etudiant, name="connexion_etudiant"),
    path("deconnexion/", views.deconnexion_etudiant, name="deconnexion_etudiant"),
]
