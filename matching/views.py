from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.utils import timezone
from django.db import transaction
from django.views.decorators.http import require_POST

from accounts.models import Etudiant, Maitriser, Administrateur, Competence
from .forms import (
    MaitriserForm,
    ModifierMaitriseForm,
    PropositionCompetenceForm,
    TraiterPropositionCompetenceForm,
)
from matching.models import PropositionCompetence, Classer
from core.models import Notification


@login_required
def mon_profil(request):
    try:
        etudiant = request.user.etudiant
    except Etudiant.DoesNotExist:
        messages.error(request, "Cette page est réservée aux étudiants.")
        return redirect("accueil")

    context = {
        "etudiant": etudiant,
    }

    return render(request, "matching/mon_profil.html", context)


@login_required
def profil_etudiant(request, id_etudiant):
    try:
        etudiant_connecte = request.user.etudiant
    except Etudiant.DoesNotExist:
        messages.error(request, "Cette page est réservée aux étudiants.")
        return redirect("accueil")

    etudiant = get_object_or_404(
        Etudiant.objects.select_related("id_programme", "id_niveau"),
        id_etudiant=id_etudiant,
        statut_compte="ACTIF",
    )

    if etudiant == etudiant_connecte:
        return redirect("mon_profil")

    competences = Maitriser.objects.filter(id_etudiant=etudiant).select_related(
        "id_competence"
    )

    return render(
        request,
        "matching/profil_etudiant.html",
        {
            "etudiant": etudiant,
            "competences": competences,
        },
    )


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


@login_required
def signaler_etudiant(request, id_etudiant):
    try:
        etudiant_connecte = request.user.etudiant
    except Etudiant.DoesNotExist:
        messages.error(request, "Cette page est réservée aux étudiants.")
        return redirect("accueil")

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
