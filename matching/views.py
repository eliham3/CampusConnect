from django.contrib.auth.decorators import login_required
from django.contrib.auth import logout
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.utils import timezone
from django.db import transaction
from django.views.decorators.http import require_POST
from functools import wraps
from django.core.files.storage import default_storage

from accounts.models import (
    Etudiant, Maitriser, Administrateur, Competence,
    AvoirInteret, Rechercher, CreneauDisponibilite,
)
from .forms import (
    MaitriserForm,
    ModifierMaitriseForm,
    PropositionCompetenceForm,
    TraiterPropositionCompetenceForm,
)
from matching.models import PropositionCompetence, Classer
from core.models import Notification


def etudiant_actif_requis(view_func):
    """Réserve les pages de profils aux étudiants dont le compte est actif."""
    @wraps(view_func)
    @login_required
    def wrapper(request, *args, **kwargs):
        if getattr(request.user, "type_compte", None) != "ETUDIANT":
            messages.error(
                request,
                "Cette fonctionnalité est réservée aux étudiants dont le compte est validé.",
            )
            return redirect("connexion_etudiant")

        etudiant = Etudiant.objects.filter(
            id_utilisateur=request.user,
            statut_compte="ACTIF",
        ).first()

        if etudiant is None:
            # Ferme la session d'un étudiant suspendu/désactivé avant
            # de le rediriger vers la connexion. Sinon, la vue de connexion
            # le renverrait immédiatement vers le tableau de bord.
            if getattr(request.user, "type_compte", None) == "ETUDIANT":
                logout(request)
            messages.error(
                request,
                "Votre compte étudiant doit être actif pour accéder à cette fonctionnalité.",
            )
            return redirect("connexion_etudiant")

        request.etudiant = etudiant
        return view_func(request, *args, **kwargs)

    return wrapper


@etudiant_actif_requis
def mon_profil(request):
    etudiant = request.etudiant

    photo_profil_url = None

    if etudiant.afficher_photo_profil and etudiant.photo_profil:
        photo_profil_url = default_storage.url(etudiant.photo_profil)

    context = {
        "etudiant": etudiant,
        "photo_profil_url": photo_profil_url,
    }

    return render(request, "matching/mon_profil.html", context)


@etudiant_actif_requis
def profil_etudiant(request, id_etudiant):
    etudiant_connecte = request.etudiant

    etudiant = get_object_or_404(
        Etudiant.objects.select_related(
            "id_programme", "id_niveau",
            "id_programme__filiere", "id_programme__filiere__structure",
        ),
        id_etudiant=id_etudiant,
        statut_compte="ACTIF",
    )

    if etudiant == etudiant_connecte:
        return redirect("mon_profil")

    competences = Maitriser.objects.filter(id_etudiant=etudiant).select_related("id_competence")
    afficher_interets = etudiant.afficher_centres_interet
    afficher_disponibilites = etudiant.afficher_disponibilites
    afficher_competences_recherchees = etudiant.afficher_competences_recherchees

    centres_interet = (AvoirInteret.objects.filter(id_etudiant=etudiant).select_related("id_centre_interet") if afficher_interets else AvoirInteret.objects.none())
    disponibilites = (CreneauDisponibilite.objects.filter(id_etudiant=etudiant).order_by("jour", "heure_debut") if afficher_disponibilites else CreneauDisponibilite.objects.none())
    competences_recherchees = (Rechercher.objects.filter(id_etudiant=etudiant).select_related("id_competence") if afficher_competences_recherchees else Rechercher.objects.none())
    photo_profil_url = None

    if etudiant.afficher_photo_profil and etudiant.photo_profil:
        photo_profil_url = default_storage.url(etudiant.photo_profil)

    return render(request, "matching/profil_etudiant.html", {
        "etudiant": etudiant,
        "competences": competences,
        "afficher_photo": etudiant.afficher_photo_profil and bool(etudiant.photo_profil),
        "afficher_interets": afficher_interets,
        "centres_interet": centres_interet,
        "afficher_disponibilites": afficher_disponibilites,
        "disponibilites": disponibilites,
        "afficher_competences_recherchees": afficher_competences_recherchees,
        "competences_recherchees": competences_recherchees,
        "photo_profil_url": photo_profil_url,
    })


@login_required
def mes_competences(request):
    try:
        etudiant = request.user.etudiant
    except Etudiant.DoesNotExist:
        messages.error(request, "Cette page est réservée aux étudiants.")
        return redirect("accueil")

    competences = Maitriser.objects.filter(id_etudiant=etudiant).select_related(
        "id_competence"
    )

    if request.method == "POST":
        form = MaitriserForm(request.POST)

        # Ne proposer que les compétences que l'étudiant ne possède pas encore.
        deja_maitrisees = competences.values_list("id_competence_id", flat=True)
        form.fields["id_competence"].queryset = form.fields[
            "id_competence"
        ].queryset.exclude(id_competence__in=deja_maitrisees)

        if form.is_valid():
            maitrise = form.save(commit=False)
            maitrise.id_etudiant = etudiant
            maitrise.save()

            messages.success(request, "Compétence ajoutée à votre profil.")
            return redirect("mes_competences")

    else:
        form = MaitriserForm()

        deja_maitrisees = competences.values_list("id_competence_id", flat=True)
        form.fields["id_competence"].queryset = form.fields[
            "id_competence"
        ].queryset.exclude(id_competence__in=deja_maitrisees)

    return render(
        request,
        "matching/mes_competences.html",
        {
            "form": form,
            "competences": competences,
        },
    )


@login_required
def modifier_competence(request, id_competence):
    try:
        etudiant = request.user.etudiant
    except Etudiant.DoesNotExist:
        messages.error(request, "Cette page est réservée aux étudiants.")
        return redirect("accueil")

    maitrise = get_object_or_404(
        Maitriser, id_etudiant=etudiant, id_competence_id=id_competence
    )

    if request.method == "POST":
        form = ModifierMaitriseForm(request.POST, instance=maitrise)

        if form.is_valid():
            form.save()
            messages.success(request, "Votre niveau de maîtrise a été modifié.")
            return redirect("mes_competences")
    else:
        form = ModifierMaitriseForm(instance=maitrise)

    return render(
        request,
        "matching/modifier_competence.html",
        {"form": form, "maitrise": maitrise},
    )


@login_required
def supprimer_competence(request, id_competence):
    try:
        etudiant = request.user.etudiant
    except Etudiant.DoesNotExist:
        messages.error(request, "Cette page est réservée aux étudiants.")
        return redirect("accueil")

    maitrise = get_object_or_404(
        Maitriser, id_etudiant=etudiant, id_competence_id=id_competence
    )

    if request.method == "POST":
        maitrise.delete()
        messages.success(request, "La compétence a été retirée de votre profil.")

    return redirect("mes_competences")


@login_required
def proposer_competence(request):
    try:
        etudiant = request.user.etudiant
    except Etudiant.DoesNotExist:
        messages.error(request, "Cette page est réservée aux étudiants.")
        return redirect("accueil")

    if request.method == "POST":
        form = PropositionCompetenceForm(request.POST)

        if form.is_valid():
            proposition = form.save(commit=False)

            proposition.id_etudiant = etudiant
            proposition.date_proposition = timezone.now()
            proposition.statut_proposition = "EN_ATTENTE"
            proposition.id_admin = None

            proposition.save()

            messages.success(
                request, "Votre proposition a été envoyée à l'administration."
            )
            return redirect("mes_competences")

    else:
        form = PropositionCompetenceForm()

    return render(request, "matching/proposer_competence.html", {"form": form})


@login_required
def gerer_propositions_competences(request):

    # Vérifier le type de compte
    if request.user.type_compte != "ADMINISTRATEUR":
        messages.error(request, "Accès réservé aux administrateurs.")
        return redirect("accueil")

    # Vérifier que le profil administrateur existe
    try:
        administrateur = request.user.administrateur
    except Administrateur.DoesNotExist:
        messages.error(request, "Profil administrateur introuvable.")
        return redirect("accueil")

    # Récupérer les propositions en attente
    propositions = (
        PropositionCompetence.objects.filter(statut_proposition="EN_ATTENTE")
        .select_related("id_etudiant")
        .order_by("-date_proposition")
    )

    return render(
        request,
        "matching/gerer_propositions_competences.html",
        {
            "propositions": propositions,
            "administrateur": administrateur,
            "form": TraiterPropositionCompetenceForm(),
        },
    )


@login_required
@require_POST
def accepter_proposition_competence(request, id_proposition):

    # Vérifier que l'utilisateur est administrateur
    if request.user.type_compte != "ADMINISTRATEUR":
        messages.error(request, "Accès réservé aux administrateurs.")
        return redirect("accueil")

    # Vérifier que le profil administrateur existe
    try:
        administrateur = request.user.administrateur
    except Administrateur.DoesNotExist:
        messages.error(request, "Profil administrateur introuvable.")
        return redirect("accueil")

    # Récupérer uniquement une proposition en attente
    proposition = get_object_or_404(
        PropositionCompetence,
        id_proposition=id_proposition,
        statut_proposition="EN_ATTENTE",
    )

    form = TraiterPropositionCompetenceForm(request.POST)

    if form.is_valid():

        # Éviter de créer une compétence déjà existante
        competence_existante = Competence.objects.filter(
            libelle__iexact=proposition.libelle_propose
        ).exists()

        if competence_existante:
            messages.error(request, "Cette compétence existe déjà dans le catalogue.")
            return redirect("gerer_propositions_competences")

        # Créer la compétence et son association à la catégorie
        with transaction.atomic():

            competence = Competence.objects.create(
                libelle=proposition.libelle_propose, description=proposition.description
            )

            Classer.objects.create(
                id_categorie=form.cleaned_data["categorie"], id_competence=competence
            )

            proposition.statut_proposition = "ACCEPTEE"
            proposition.id_admin = administrateur
            proposition.save()

            Notification.objects.create(
                type_notification="COMPETENCE",
                contenu=(
                    f"Votre proposition de compétence "
                    f"« {proposition.libelle_propose} » a été acceptée."
                ),
                date_creation=timezone.now(),
                id_etudiant=proposition.id_etudiant,
            )

        messages.success(
            request, "La compétence a été acceptée et ajoutée au catalogue."
        )

    else:
        messages.error(request, "Veuillez sélectionner une catégorie valide.")

    return redirect("gerer_propositions_competences")


@login_required
@require_POST
def refuser_proposition_competence(request, id_proposition):

    if request.user.type_compte != "ADMINISTRATEUR":
        messages.error(request, "Accès réservé aux administrateurs.")
        return redirect("accueil")

    try:
        administrateur = request.user.administrateur
    except Administrateur.DoesNotExist:
        messages.error(request, "Profil administrateur introuvable.")
        return redirect("accueil")

    proposition = get_object_or_404(
        PropositionCompetence,
        id_proposition=id_proposition,
        statut_proposition="EN_ATTENTE",
    )

    proposition.statut_proposition = "REFUSEE"
    proposition.id_admin = administrateur
    proposition.save()

    Notification.objects.create(
        type_notification="COMPETENCE",
        contenu=(
            f"Votre proposition de compétence "
            f"« {proposition.libelle_propose} » a été refusée."
        ),
        date_creation=timezone.now(),
        id_etudiant=proposition.id_etudiant,
    )

    messages.success(request, "La proposition de compétence a été refusée.")

    return redirect("gerer_propositions_competences")


@etudiant_actif_requis
def signaler_etudiant(request, id_etudiant):
    etudiant_connecte = request.etudiant

    etudiant_cible = get_object_or_404(
        Etudiant,
        id_etudiant=id_etudiant,
        statut_compte="ACTIF",
    )

    if etudiant_cible == etudiant_connecte:
        messages.error(request, "Vous ne pouvez pas vous signaler vous-même.")
        return redirect("mon_profil")

    if request.method == "POST":
        from core.models import Signalement

        motif = request.POST.get("motif", "").strip()
        description = request.POST.get("description", "").strip()

        if motif and description and len(motif) <= 100:
            Signalement.objects.create(
                motif=motif,
                description=description,
                date_signalement=timezone.now(),
                statut_traitement="EN_ATTENTE",
                id_etudiant_auteur=etudiant_connecte,
                id_etudiant_cible=etudiant_cible,
            )

            messages.success(
                request,
                "Votre signalement a été transmis à l'administration.",
            )
            return redirect("profil_etudiant", id_etudiant=id_etudiant)

        messages.error(
            request,
            "Veuillez remplir correctement tous les champs.",
        )

    return render(
        request,
        "matching/signaler_etudiant.html",
        {"etudiant": etudiant_cible},
    )


@etudiant_actif_requis
def rechercher_etudiants(request):
    """Annuaire des étudiants actifs avec filtres académiques combinables."""
    from django.db.models import Prefetch, Q
    from accounts.models import Programme, Niveau, Competence, Filiere, StructureUniversitaire

    recherche = request.GET.get("q", "").strip()
    structure_id = request.GET.get("structure", "").strip()
    filiere_id = request.GET.get("filiere", "").strip()
    programme_id = request.GET.get("programme", "").strip()
    niveau_id = request.GET.get("niveau", "").strip()
    competence_id = request.GET.get("competence", "").strip()
    competence_recherchee_id = request.GET.get("competence_recherchee", "").strip()

    competences_maitrisees = Maitriser.objects.select_related("id_competence")
    competences_recherchees_visibles = Rechercher.objects.select_related("id_competence")

    etudiants = (
        Etudiant.objects.filter(statut_compte="ACTIF")
        .exclude(id_etudiant=request.etudiant.id_etudiant)
        .select_related(
            "id_programme", "id_niveau",
            "id_programme__filiere", "id_programme__filiere__structure",
        )
        .prefetch_related(
            Prefetch("maitriser_set", queryset=competences_maitrisees, to_attr="competences_maitrisees_visibles"),
            Prefetch("rechercher_set", queryset=competences_recherchees_visibles, to_attr="toutes_competences_recherchees"),
        )
        .order_by("nom", "prenom")
    )

    if recherche:
        etudiants = etudiants.filter(
            Q(nom__icontains=recherche)
            | Q(prenom__icontains=recherche)
            | Q(id_programme__libelle_programme__icontains=recherche)
            | Q(id_programme__filiere__nom__icontains=recherche)
            | Q(id_programme__filiere__structure__nom__icontains=recherche)
            | Q(id_niveau__libelle_niveau__icontains=recherche)
            | Q(maitriser__id_competence__libelle__icontains=recherche)
            | Q(rechercher__id_competence__libelle__icontains=recherche, afficher_competences_recherchees=True)
        )

    if structure_id.isdigit():
        etudiants = etudiants.filter(id_programme__filiere__structure_id=int(structure_id))
    if filiere_id.isdigit():
        etudiants = etudiants.filter(id_programme__filiere_id=int(filiere_id))
    if programme_id.isdigit():
        etudiants = etudiants.filter(id_programme_id=int(programme_id))
    if niveau_id.isdigit():
        etudiants = etudiants.filter(id_niveau_id=int(niveau_id))
    if competence_id.isdigit():
        etudiants = etudiants.filter(maitriser__id_competence_id=int(competence_id))
    if competence_recherchee_id.isdigit():
        etudiants = etudiants.filter(
            rechercher__id_competence_id=int(competence_recherchee_id),
            afficher_competences_recherchees=True,
        )

    structures = StructureUniversitaire.objects.order_by("nom")
    filieres = Filiere.objects.select_related("structure").order_by("nom")
    programmes = Programme.objects.select_related("filiere", "filiere__structure").order_by("libelle_programme")

    if structure_id.isdigit():
        filieres = filieres.filter(structure_id=int(structure_id))
        programmes = programmes.filter(filiere__structure_id=int(structure_id))
    if filiere_id.isdigit():
        programmes = programmes.filter(filiere_id=int(filiere_id))

    return render(
        request,
        "matching/rechercher_etudiants.html",
        {
            "etudiants": etudiants.distinct(),
            "recherche": recherche,
            "structure_selectionnee": structure_id,
            "filiere_selectionnee": filiere_id,
            "programme_selectionne": programme_id,
            "niveau_selectionne": niveau_id,
            "competence_selectionnee": competence_id,
            "competence_recherchee_selectionnee": competence_recherchee_id,
            "structures": structures,
            "filieres": filieres,
            "programmes": programmes,
            "niveaux": Niveau.objects.order_by("libelle_niveau"),
            "competences": Competence.objects.order_by("libelle"),
        },
    )
