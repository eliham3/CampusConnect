from django.shortcuts import render, redirect
from django.contrib import messages
from django.db import transaction
from django.utils import timezone
from django.conf import settings
from django.core.files.storage import FileSystemStorage
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth import login, logout
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.forms import PasswordChangeForm

from .forms import InscriptionEtudiantForm, ConnexionForm
from .models import Utilisateur, Etudiant, DemandeInscription



def inscription_etudiant(request):

    if request.method == "POST":
        form = InscriptionEtudiantForm(request.POST, request.FILES)

        if form.is_valid():

            email = form.cleaned_data["email"]
            matricule = form.cleaned_data["matricule"]

            if Utilisateur.objects.filter(email=email).exists():
                form.add_error("email", "Cette adresse e-mail est déjà utilisée.")

            if Etudiant.objects.filter(matricule=matricule).exists():
                form.add_error("matricule", "Ce matricule est déjà utilisé.")

            if not form.errors:

                stockage_prive = FileSystemStorage(
                    location=settings.PRIVATE_MEDIA_ROOT
                )
                chemin_photo = None

                try:
                    with transaction.atomic():

                        utilisateur = Utilisateur.objects.create_user(
                            email=email,
                            password=form.cleaned_data["password"],
                            type_compte="ETUDIANT",
                            is_active=False,
                        )

                        etudiant = Etudiant.objects.create(
                            nom=form.cleaned_data["nom"],
                            prenom=form.cleaned_data["prenom"],
                            matricule=matricule,
                            statut_compte="EN_ATTENTE",
                            date_inscription=timezone.now(),
                            id_programme=form.cleaned_data["programme"],
                            id_niveau=form.cleaned_data["niveau"],
                            id_utilisateur=utilisateur,
                        )

                        photo = form.cleaned_data["photo_carte_etudiant"]

                        chemin_photo = stockage_prive.save(
                            f"verification_cards/{photo.name}", photo
                        )

                        DemandeInscription.objects.create(
                            id_etudiant=etudiant,
                            date_demande=timezone.now(),
                            statut_demande="EN_ATTENTE",
                            photo_carte_etudiant=chemin_photo,

                            cgu_acceptee=form.cleaned_data["acceptation_cgu"],
                            politique_confidentialite_acceptee=form.cleaned_data["acceptation_confidentialite"],
                            informations_exactes_confirmees=form.cleaned_data["acceptation_informations"],
                            date_consentement=timezone.now(),
                        )

                except Exception:
                    if chemin_photo and stockage_prive.exists(chemin_photo):
                        stockage_prive.delete(chemin_photo)

                    raise
                
                return redirect("inscription_confirmation")

    else:
        form = InscriptionEtudiantForm()

    return render(request, "accounts/inscription.html", {"form": form})


def connexion_etudiant(request):
    if request.user.is_authenticated:
        return redirect("dashboard")

    if request.method == "POST":
        form = ConnexionForm(request, data=request.POST)

        if form.is_valid():
            utilisateur = form.get_user()

            if utilisateur.type_compte != "ETUDIANT":
                form.add_error(None, "Cette page est réservée aux étudiants.")
            elif not utilisateur.is_active:
                form.add_error(None, "Votre compte n'est pas encore activé.")
            else:
                login(request, utilisateur)
                messages.success(request, "Connexion réussie.")
                return redirect("dashboard")
    else:
        form = ConnexionForm()

    return render(request, "accounts/connexion.html", {"form": form})


def deconnexion_etudiant(request):
    if request.method == "POST":
        logout(request)
        messages.success(request, "Vous avez été déconnecté avec succès.")
        return redirect("connexion_etudiant")

    return redirect("connexion_etudiant")

def inscription_confirmation(request):
    return render(request, "accounts/inscription_confirmation.html")

@login_required
def changer_mot_de_passe(request):

    if request.user.type_compte != "ETUDIANT":
        messages.error(
            request,
            "Cette fonctionnalité est réservée aux étudiants."
        )
        return redirect("dashboard")

    if request.method == "POST":
        form = PasswordChangeForm(
            user=request.user,
            data=request.POST
        )

        if form.is_valid():
            utilisateur = form.save()

            update_session_auth_hash(request, utilisateur)

            messages.success(
                request,
                "Votre mot de passe a été modifié avec succès."
            )

            return redirect("dashboard")

    else:
        form = PasswordChangeForm(user=request.user)

    return render(
        request,
        "accounts/changer_mot_de_passe.html",
        {"form": form}
    )