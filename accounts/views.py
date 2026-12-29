
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse
from django.contrib import messages
from django.db import transaction
from django.utils import timezone
from django.conf import settings
from django.core.files.storage import FileSystemStorage, default_storage
from django.contrib.auth.decorators import login_required
from django.contrib.auth import login, logout, update_session_auth_hash
from django.contrib.auth.forms import PasswordChangeForm
from django.core import signing

from .forms import (
    InscriptionEtudiantForm,
    ConnexionForm,
    ProfilEtudiantForm,
    CompetencesEtudiantForm,
    CompetencesRechercheesForm,
    CentresInteretForm,
    CreneauxDisponibiliteFormSet,
    DemandeSuppressionCompteForm,
    DesactivationCompteForm,
    DemandeModificationMatriculeForm,
)

from .models import (
    Utilisateur,
    Etudiant,
    DemandeInscription,
    DemandeSuppressionCompte,
    DemandeModificationMatricule,
    Maitriser,
    Rechercher,
    AvoirInteret,
)
from .services import (
    generer_jeton_reactivation_inactivite,
    envoyer_email_reactivation_inactivite,
)


# ==========================================================
# OUTILS COMMUNS
# ==========================================================

def obtenir_etudiant_actif(request):
    """
    Récupère le profil de l'étudiant connecté.
    Refuse l'accès si le compte n'est pas un compte étudiant actif.
    """
    if request.user.type_compte != "ETUDIANT":
        return None

    etudiant = Etudiant.objects.filter(
        id_utilisateur=request.user
    ).first()

    if etudiant is None or etudiant.statut_compte != "ACTIF":
        return None

    return etudiant


def acces_etudiant_requis(view_func):
    """
    Décorateur réservé aux étudiants ayant un compte actif.
    """
    from functools import wraps

    @wraps(view_func)
    @login_required
    def wrapper(request, *args, **kwargs):
        etudiant = obtenir_etudiant_actif(request)

        if etudiant is None:
            messages.error(
                request,
                "Votre compte ne permet pas d'accéder à cette fonctionnalité."
            )
            return redirect("connexion_etudiant")

        request.etudiant = etudiant
        return view_func(request, *args, **kwargs)

    return wrapper


# ==========================================================
# INSCRIPTION
# ==========================================================

def inscription_etudiant(request):
    if request.method == "POST":
        form = InscriptionEtudiantForm(request.POST, request.FILES)

        if form.is_valid():
            etudiant_existant = form.etudiant_existant

            stockage_prive = FileSystemStorage(
                location=settings.PRIVATE_MEDIA_ROOT
            )

            chemin_photo = None

            try:
                with transaction.atomic():

                    if etudiant_existant is None:
                        utilisateur = Utilisateur.objects.create_user(
                            email=form.cleaned_data["email"],
                            password=form.cleaned_data["password"],
                            type_compte="ETUDIANT",
                            is_active=False,
                        )

                        etudiant = Etudiant.objects.create(
                            nom=form.cleaned_data["nom"],
                            prenom=form.cleaned_data["prenom"],
                            matricule=form.cleaned_data["matricule"],
                            statut_compte="EN_ATTENTE",
                            date_inscription=timezone.now(),
                            id_programme=form.cleaned_data["programme"],
                            id_niveau=form.cleaned_data["niveau"],
                            id_utilisateur=utilisateur,
                        )

                    else:
                        etudiant = Etudiant.objects.select_for_update().get(
                            pk=etudiant_existant.pk
                        )

                        utilisateur = Utilisateur.objects.select_for_update().get(
                            pk=etudiant.id_utilisateur_id
                        )

                        etudiant.nom = form.cleaned_data["nom"]
                        etudiant.prenom = form.cleaned_data["prenom"]
                        etudiant.id_programme = form.cleaned_data["programme"]
                        etudiant.id_niveau = form.cleaned_data["niveau"]
                        etudiant.statut_compte = "EN_ATTENTE"
                        etudiant.save()

                        utilisateur.set_password(
                            form.cleaned_data["password"]
                        )
                        utilisateur.is_active = False
                        utilisateur.save()

                    photo = form.cleaned_data["photo_carte_etudiant"]

                    chemin_photo = stockage_prive.save(
                        f"verification_cards/{photo.name}",
                        photo,
                    )

                    DemandeInscription.objects.create(
                        id_etudiant=etudiant,
                        date_demande=timezone.now(),
                        statut_demande="EN_ATTENTE",
                        photo_carte_etudiant=chemin_photo,
                        cgu_acceptee=form.cleaned_data["acceptation_cgu"],
                        politique_confidentialite_acceptee=form.cleaned_data[
                            "acceptation_confidentialite"
                        ],
                        informations_exactes_confirmees=form.cleaned_data[
                            "acceptation_informations"
                        ],
                        date_consentement=timezone.now(),
                    )

            except Exception:
                if chemin_photo and stockage_prive.exists(chemin_photo):
                    stockage_prive.delete(chemin_photo)
                raise

            messages.success(
                request,
                "Votre demande d'inscription a été envoyée."
            )
            return redirect("inscription_confirmation")

    else:
        form = InscriptionEtudiantForm()

    return render(
        request,
        "accounts/inscription.html",
        {"form": form},
    )


def inscription_confirmation(request):
    return render(
        request,
        "accounts/inscription_confirmation.html"
    )


# ==========================================================
# CONNEXION / DÉCONNEXION
# ==========================================================

def connexion_etudiant(request):
    if request.user.is_authenticated:
        return redirect("dashboard")

    if request.method == "POST":
        form = ConnexionForm(request, data=request.POST)

        if form.is_valid():
            utilisateur = form.get_user()

            if utilisateur.type_compte != "ETUDIANT":
                form.add_error(
                    None,
                    "Cette page est réservée aux étudiants."
                )

            elif not utilisateur.is_active:
                form.add_error(
                    None,
                    "Votre compte n'est pas encore activé."
                )

            else:
                etudiant = Etudiant.objects.filter(
                    id_utilisateur=utilisateur
                ).first()

                if etudiant is None:
                    form.add_error(
                        None,
                        "Aucun profil étudiant n'est associé à ce compte."
                    )

                elif etudiant.statut_compte != "ACTIF":
                    form.add_error(
                        None,
                        "Votre compte étudiant n'est pas autorisé à accéder à la plateforme."
                    )

                else:
                    login(request, utilisateur)

                    utilisateur.date_derniere_activite = timezone.now()
                    utilisateur.save(
                        update_fields=["date_derniere_activite"]
                    )

                    messages.success(request, "Connexion réussie.")
                    return redirect("dashboard")

    else:
        form = ConnexionForm()

    return render(
        request,
        "accounts/connexion.html",
        {"form": form},
    )


def deconnexion_etudiant(request):
    if request.method == "POST":
        logout(request)
        messages.success(
            request,
            "Vous avez été déconnecté avec succès."
        )

    return redirect("connexion_etudiant")


# ==========================================================
# MOT DE PASSE
# ==========================================================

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
        {"form": form},
    )


# ==========================================================
# PROFIL ÉTUDIANT
# ==========================================================

@acces_etudiant_requis
def mon_profil(request):
    etudiant = request.etudiant

    if request.method == "POST":
        form = ProfilEtudiantForm(
            request.POST,
            request.FILES,
            etudiant=etudiant,
        )

        if form.is_valid():
            ancien_chemin = etudiant.photo_profil
            nouvelle_photo = form.cleaned_data.get("photo_profil")
            nouveau_chemin = None

            try:
                with transaction.atomic():
                    etudiant.nom = form.cleaned_data["nom"]
                    etudiant.prenom = form.cleaned_data["prenom"]
                    etudiant.id_programme = form.cleaned_data["programme"]
                    etudiant.id_niveau = form.cleaned_data["niveau"]

                    etudiant.afficher_photo_profil = form.cleaned_data[
                        "afficher_photo_profil"
                    ]
                    etudiant.afficher_centres_interet = form.cleaned_data[
                        "afficher_centres_interet"
                    ]
                    etudiant.afficher_disponibilites = form.cleaned_data[
                        "afficher_disponibilites"
                    ]
                    etudiant.afficher_competences_recherchees = form.cleaned_data[
                        "afficher_competences_recherchees"
                    ]

                    if nouvelle_photo:
                        nouveau_chemin = default_storage.save(
                            f"profiles/{nouvelle_photo.name}",
                            nouvelle_photo,
                        )
                        etudiant.photo_profil = nouveau_chemin

                    etudiant.save()

            except Exception:
                if nouveau_chemin:
                    default_storage.delete(nouveau_chemin)
                raise

            if nouveau_chemin and ancien_chemin:
                default_storage.delete(ancien_chemin)

            messages.success(
                request,
                "Votre profil a été mis à jour."
            )
            return redirect("modifier_mon_profil")

    else:
        form = ProfilEtudiantForm(etudiant=etudiant)

    photo_profil_url = (
        default_storage.url(etudiant.photo_profil)
        if etudiant.photo_profil
        else None
    )

    return render(
        request,
        "accounts/mon_profil.html",
        {
            "form": form,
            "etudiant": etudiant,
            "photo_profil_url": photo_profil_url,
        }
    )


# ==========================================================
# COMPÉTENCES MAÎTRISÉES
# ==========================================================

@acces_etudiant_requis
def mes_competences(request):
    etudiant = request.etudiant

    if request.method == "POST":
        form = CompetencesEtudiantForm(
            request.POST,
            etudiant=etudiant,
        )

        if form.is_valid():
            competences = form.cleaned_data["competences"]

            with transaction.atomic():
                Maitriser.objects.filter(
                    id_etudiant=etudiant
                ).delete()

                relations = []

                for competence in competences:
                    niveau = form.cleaned_data[
                        f"niveau_{competence.pk}"
                    ]

                    relations.append(
                        Maitriser(
                            id_etudiant=etudiant,
                            id_competence=competence,
                            niveau_maitrise=niveau,
                        )
                    )

                Maitriser.objects.bulk_create(relations)

            messages.success(
                request,
                "Vos compétences ont été mises à jour."
            )
            return redirect("mes_competences")

    else:
        form = CompetencesEtudiantForm(etudiant=etudiant)

    return render(
        request,
        "accounts/mes_competences.html",
        {
            "form": form,
            "etudiant": etudiant,
        },
    )


# ==========================================================
# COMPÉTENCES RECHERCHÉES
# ==========================================================

@acces_etudiant_requis
def mes_competences_recherchees(request):
    etudiant = request.etudiant

    if request.method == "POST":
        form = CompetencesRechercheesForm(
            request.POST,
            etudiant=etudiant,
        )

        if form.is_valid():
            competences = form.cleaned_data[
                "competences_recherchees"
            ]

            with transaction.atomic():
                Rechercher.objects.filter(
                    id_etudiant=etudiant
                ).delete()

                relations = [
                    Rechercher(
                        id_etudiant=etudiant,
                        id_competence=competence,
                    )
                    for competence in competences
                ]

                Rechercher.objects.bulk_create(relations)

            messages.success(
                request,
                "Vos compétences recherchées ont été mises à jour."
            )
            return redirect("mes_competences_recherchees")

    else:
        form = CompetencesRechercheesForm(etudiant=etudiant)

    return render(
        request,
        "accounts/mes_competences_recherchees.html",
        {
            "form": form,
            "etudiant": etudiant,
        },
    )


# ==========================================================
# CENTRES D'INTÉRÊT
# ==========================================================

@acces_etudiant_requis
def mes_centres_interet(request):
    etudiant = request.etudiant

    if request.method == "POST":
        form = CentresInteretForm(
            request.POST,
            etudiant=etudiant,
        )

        if form.is_valid():
            centres = form.cleaned_data["centres_interet"]

            with transaction.atomic():
                AvoirInteret.objects.filter(
                    id_etudiant=etudiant
                ).delete()

                relations = [
                    AvoirInteret(
                        id_etudiant=etudiant,
                        id_centre_interet=centre,
                    )
                    for centre in centres
                ]

                AvoirInteret.objects.bulk_create(relations)

            messages.success(
                request,
                "Vos centres d'intérêt ont été mis à jour."
            )
            return redirect("mes_centres_interet")

    else:
        form = CentresInteretForm(etudiant=etudiant)

    return render(
        request,
        "accounts/mes_centres_interet.html",
        {
            "form": form,
            "etudiant": etudiant,
        },
    )


# ==========================================================
# DISPONIBILITÉS
# ==========================================================

@acces_etudiant_requis
def mes_disponibilites(request):
    etudiant = request.etudiant

    formset = CreneauxDisponibiliteFormSet(
        request.POST or None,
        instance=etudiant,
    )

    if request.method == "POST" and formset.is_valid():
        with transaction.atomic():
            formset.save()

        messages.success(
            request,
            "Vos disponibilités ont été mises à jour."
        )
        return redirect("mes_disponibilites")

    return render(
        request,
        "accounts/mes_disponibilites.html",
        {
            "formset": formset,
            "etudiant": etudiant,
        },
    )


# ==========================================================
# DÉSACTIVATION TEMPORAIRE
# ==========================================================

@acces_etudiant_requis
def desactiver_mon_compte(request):
    etudiant = request.etudiant

    if request.method == "POST":
        form = DesactivationCompteForm(request.POST)

        if form.is_valid():
            utilisateur = request.user

            utilisateur.is_active = False
            utilisateur.desactive_par_etudiant = True
            utilisateur.save(
                update_fields=[
                    "is_active",
                    "desactive_par_etudiant",
                ]
            )

            logout(request)

            messages.success(
                request,
                "Votre compte a été désactivé temporairement."
            )
            return redirect("connexion_etudiant")

    else:
        form = DesactivationCompteForm()

    return render(
        request,
        "accounts/desactiver_compte.html",
        {
            "form": form,
            "etudiant": etudiant,
        },
    )


# ==========================================================
# DEMANDE DE SUPPRESSION DÉFINITIVE
# ==========================================================

@acces_etudiant_requis
def demander_suppression_compte(request):
    etudiant = request.etudiant

    demande_existante = DemandeSuppressionCompte.objects.filter(
        id_etudiant=etudiant,
        statut="EN_ATTENTE",
    ).first()

    if request.method == "POST":
        form = DemandeSuppressionCompteForm(request.POST)

        if form.is_valid():
            if demande_existante:
                messages.warning(
                    request,
                    "Une demande de suppression est déjà en attente."
                )
            else:
                DemandeSuppressionCompte.objects.create(
                    id_etudiant=etudiant,
                    date_demande=timezone.now(),
                )

                messages.success(
                    request,
                    "Votre demande de suppression a été enregistrée. "
                    "Vous disposez de 30 jours pour l'annuler."
                )

            return redirect("demander_suppression_compte")

    else:
        form = DemandeSuppressionCompteForm()

    return render(
        request,
        "accounts/demander_suppression_compte.html",
        {
            "form": form,
            "demande": demande_existante,
        },
    )


@acces_etudiant_requis
def annuler_suppression_compte(request):

    if request.method == "POST":

        with transaction.atomic():

            demande = DemandeSuppressionCompte.objects.select_for_update().filter(
                id_etudiant=request.etudiant,
                statut="EN_ATTENTE",
            ).first()

            if demande is None:
                messages.warning(
                    request,
                    "Aucune demande de suppression en attente n'a été trouvée."
                )

            elif demande.date_suppression_prevue <= timezone.now():
                messages.error(
                    request,
                    "Le délai d'annulation de votre demande est expiré."
                )

            else:
                demande.statut = "ANNULEE"
                demande.date_annulation = timezone.now()

                demande.save(
                    update_fields=[
                        "statut",
                        "date_annulation",
                    ]
                )

                messages.success(
                    request,
                    "Votre demande de suppression a été annulée."
                )

    return redirect("demander_suppression_compte")


# ==========================================================
# MODIFICATION DU MATRICULE
# ==========================================================

@acces_etudiant_requis
def demander_modification_matricule(request):
    etudiant = request.etudiant

    demande_existante = DemandeModificationMatricule.objects.filter(
        id_etudiant=etudiant,
        statut_demande="EN_ATTENTE",
    ).first()

    if request.method == "POST":
        form = DemandeModificationMatriculeForm(
            request.POST,
            request.FILES,
            etudiant=etudiant,
        )

        if form.is_valid():
            if demande_existante:
                form.add_error(
                    None,
                    "Une demande de modification est déjà en attente."
                )
            else:
                stockage_prive = FileSystemStorage(
                    location=settings.PRIVATE_MEDIA_ROOT
                )

                photo = form.cleaned_data["photo_nouvelle_carte"]
                chemin_photo = None

                try:
                    with transaction.atomic():
                        chemin_photo = stockage_prive.save(
                            f"verification_cards/{photo.name}",
                            photo,
                        )

                        DemandeModificationMatricule.objects.create(
                            id_etudiant=etudiant,
                            nouveau_matricule=form.cleaned_data[
                                "nouveau_matricule"
                            ],
                            photo_nouvelle_carte=chemin_photo,
                            date_demande=timezone.now(),
                            statut_demande="EN_ATTENTE",
                        )

                except Exception:
                    if chemin_photo and stockage_prive.exists(chemin_photo):
                        stockage_prive.delete(chemin_photo)
                    raise

                messages.success(
                    request,
                    "Votre demande de modification du matricule a été envoyée."
                )
                return redirect("demander_modification_matricule")

    else:
        form = DemandeModificationMatriculeForm(
            etudiant=etudiant
        )

    return render(
        request,
        "accounts/demander_modification_matricule.html",
        {
            "form": form,
            "demande": demande_existante,
        },
    )

# ==========================================================
# RÉACTIVATION APRÈS INACTIVITÉ
# ==========================================================

def demander_reactivation_inactivite(request):
    """Envoie un lien uniquement pour un compte désactivé pour inactivité.

    Le même message est affiché dans tous les cas afin de ne pas révéler
    l'existence ou le statut d'une adresse e-mail.
    """
    if request.method == "POST":
        email = request.POST.get("email", "").strip().lower()
        utilisateur = Utilisateur.objects.filter(
            email=email,
            type_compte="ETUDIANT",
            is_active=False,
            desactive_par_etudiant=False,
            date_notification_inactivite__isnull=False,
            date_limite_confirmation_inactivite__lte=timezone.now(),
        ).first()

        if utilisateur:
            etudiant = Etudiant.objects.filter(
                id_utilisateur=utilisateur, statut_compte="ACTIF"
            ).first()
            if etudiant:
                token = generer_jeton_reactivation_inactivite(utilisateur)
                lien = request.build_absolute_uri(
                    reverse("confirmer_reactivation_inactivite", kwargs={"token": token})
                )
                envoyer_email_reactivation_inactivite(utilisateur, lien)

        return render(request, "accounts/reactivation_demande_envoyee.html")

    return render(request, "accounts/demander_reactivation_inactivite.html")


def confirmer_reactivation_inactivite(request, token):
    """Réactive uniquement un compte désactivé par le traitement d'inactivité."""
    try:
        donnees = signing.loads(
            token,
            salt="campusconnect.reactivation_inactivite",
            max_age=7 * 24 * 60 * 60,
        )
    except signing.SignatureExpired:
        return render(request, "accounts/reactivation_invalide.html", status=400)
    except signing.BadSignature:
        return render(request, "accounts/reactivation_invalide.html", status=400)

    with transaction.atomic():
        utilisateur = Utilisateur.objects.select_for_update().filter(
            pk=donnees.get("utilisateur_id"),
            type_compte="ETUDIANT",
            is_active=False,
            desactive_par_etudiant=False,
        ).first()

        if utilisateur is None:
            return render(request, "accounts/reactivation_invalide.html", status=400)

        date_notification = utilisateur.date_notification_inactivite
        date_limite = utilisateur.date_limite_confirmation_inactivite
        etudiant = Etudiant.objects.filter(
            id_utilisateur=utilisateur, statut_compte="ACTIF"
        ).first()

        if (
            etudiant is None
            or date_notification is None
            or date_limite is None
            or date_limite > timezone.now()
            or int(date_notification.timestamp()) != donnees.get("date_notification")
        ):
            return render(request, "accounts/reactivation_invalide.html", status=400)

        if request.method == "GET":
            return render(request, "accounts/confirmer_reactivation_inactivite.html")
        if request.method != "POST":
            return redirect("connexion_etudiant")

        utilisateur.is_active = True
        utilisateur.date_derniere_activite = timezone.now()
        utilisateur.date_notification_inactivite = None
        utilisateur.date_limite_confirmation_inactivite = None
        utilisateur.save(update_fields=[
            "is_active",
            "date_derniere_activite",
            "date_notification_inactivite",
            "date_limite_confirmation_inactivite",
        ])

    return render(request, "accounts/reactivation_reussie.html")


# ==========================================================
# CONFIRMATION DE L'ACTIVITÉ DU COMPTE
# ==========================================================

def confirmer_activite(request, token):
    """
    Permet à un étudiant de confirmer son activité
    grâce au lien sécurisé reçu par e-mail.

    La confirmation est effectuée uniquement en POST.
    """

    salt = "campusconnect.confirmation_activite"

    # Vérification de la signature et de la durée de validité.
    try:
        donnees = signing.loads(
            token,
            salt=salt,
            max_age=30 * 24 * 60 * 60,
        )

    except signing.SignatureExpired:
        return render(
            request,
            "accounts/confirmation_activite_expiree.html",
        )

    except signing.BadSignature:
        return render(
            request,
            "accounts/confirmation_activite_invalide.html",
        )

    # Vérification de l'identifiant contenu dans le jeton.
    utilisateur_id = donnees.get("utilisateur_id")
    date_notification = donnees.get("date_notification")

    with transaction.atomic():
        utilisateur = Utilisateur.objects.select_for_update().filter(
            pk=utilisateur_id,
            type_compte="ETUDIANT",
        ).first()

        if utilisateur is None:
            return render(
                request,
                "accounts/confirmation_activite_invalide.html",
            )

        # Le compte doit être actif et avoir une confirmation en attente.
        if (
            not utilisateur.is_active
            or utilisateur.date_notification_inactivite is None
            or utilisateur.date_limite_confirmation_inactivite is None
            or int(utilisateur.date_notification_inactivite.timestamp())
            != int(date_notification)
        ):
            return render(
                request,
                "accounts/confirmation_activite_invalide.html",
            )

        if utilisateur.date_limite_confirmation_inactivite <= timezone.now():
            return render(
                request,
                "accounts/confirmation_activite_expiree.html",
            )

        # Affichage de la page : aucune modification en GET.
        if request.method == "GET":
            return render(
                request,
                "accounts/confirmer_activite.html",
            )

        if request.method != "POST":
            return redirect("connexion_etudiant")

        # Confirmation effective de l'activité.
        utilisateur.date_derniere_activite = timezone.now()
        utilisateur.date_notification_inactivite = None
        utilisateur.date_limite_confirmation_inactivite = None

        utilisateur.save(
            update_fields=[
                "date_derniere_activite",
                "date_notification_inactivite",
                "date_limite_confirmation_inactivite",
            ]
        )

    messages.success(
        request,
        "Votre activité a été confirmée. "
        "Votre compte CampusConnect reste actif."
    )

    return render(
        request,
        "accounts/confirmation_activite_reussie.html",
    )