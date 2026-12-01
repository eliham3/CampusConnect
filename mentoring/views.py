from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from django.db import transaction, models
from datetime import timedelta

from accounts.models import Etudiant, Maitriser
from .models import (
    ProfilAccompagnement,
    DemandeAccompagnement,
    Accompagnement,
    Concerner,
)
from messaging.models import Conversation, ParticipationConversation
from .forms import (
    ProfilAccompagnementForm,
    RechercheAccompagnateurForm,
    DemandeAccompagnementForm,
    ReponseDemandeForm,
)


def promouvoir_demande_suivante(profil):
    # Le profil doit être actif
    if profil.statut_profil != "ACTIF":
        return

    # Vérifier qu'une place est disponible
    accompagnements_actifs = Accompagnement.objects.filter(
        id_demande_accompagnement__id_profil_accompagnement=profil,
        statut_accompagnement="EN_COURS",
    ).count()

    if accompagnements_actifs >= profil.capacite_max:
        return

    # Rechercher la demande la plus ancienne de la liste d'attente
    demande_suivante = (
        DemandeAccompagnement.objects.filter(
            id_profil_accompagnement=profil,
            statut_demande="EN_LISTE_ATTENTE",
            date_expiration__gt=timezone.now(),
        )
        .order_by(
            "date_demande",
            "id_demande_accompagnement",
        )
        .first()
    )

    if demande_suivante is not None:
        demande_suivante.statut_demande = "EN_ATTENTE"
        demande_suivante.save(update_fields=["statut_demande"])


@login_required
def creer_profil_accompagnement(request):

    # Vérifier que l'utilisateur possède un profil étudiant
    try:
        etudiant = Etudiant.objects.get(
            id_utilisateur=request.user,
            statut_compte="ACTIF",
        )
    except Etudiant.DoesNotExist:
        messages.error(
            request,
            "Seuls les étudiants dont le compte est actif peuvent proposer un accompagnement.",
        )
        return redirect("core:accueil")

    # Vérifier si l'étudiant possède déjà un profil
    if ProfilAccompagnement.objects.filter(id_etudiant=etudiant).exists():
        messages.warning(
            request,
            "Tu possèdes déjà un profil d'accompagnement.",
        )
        return redirect("mentoring:mon_profil_accompagnement")

    if request.method == "POST":
        form = ProfilAccompagnementForm(request.POST)

        if form.is_valid():
            profil = form.save(commit=False)
            profil.id_etudiant = etudiant
            profil.statut_profil = "ACTIF"
            profil.save()

            messages.success(
                request,
                "Ton profil d'accompagnement a été créé avec succès.",
            )

            return redirect("mentoring:mon_profil_accompagnement")

    else:
        form = ProfilAccompagnementForm()

    return render(
        request,
        "mentoring/creer_profil.html",
        {"form": form},
    )


@login_required
def mon_profil_accompagnement(request):
    try:
        etudiant = Etudiant.objects.get(
            id_utilisateur=request.user,
            statut_compte="ACTIF",
        )
    except Etudiant.DoesNotExist:
        messages.error(
            request,
            "Tu ne possèdes pas de profil étudiant actif.",
        )
        return redirect("accueil")

    try:
        profil = ProfilAccompagnement.objects.get(id_etudiant=etudiant)
    except ProfilAccompagnement.DoesNotExist:
        messages.info(
            request,
            "Tu n'as pas encore créé de profil d'accompagnement.",
        )
        return redirect("mentoring:creer_profil_accompagnement")

    accompagnements = (
        Accompagnement.objects.filter(
            statut_accompagnement="EN_COURS",
        )
        .filter(
            models.Q(id_demande_accompagnement__id_etudiant=etudiant)
            | models.Q(
                id_demande_accompagnement__id_profil_accompagnement__id_etudiant=etudiant
            )
        )
        .select_related(
            "id_demande_accompagnement",
            "id_demande_accompagnement__id_etudiant",
            "id_demande_accompagnement__id_profil_accompagnement__id_etudiant",
        )
    )

    return render(
        request,
        "mentoring/mon_profil.html",
        {
            "profil": profil,
            "accompagnements": accompagnements,
        },
    )


@login_required
def liste_accompagnateurs(request):
    try:
        etudiant = Etudiant.objects.get(
            id_utilisateur=request.user,
            statut_compte="ACTIF",
        )
    except Etudiant.DoesNotExist:
        messages.error(
            request,
            "Seuls les étudiants ayant un compte actif peuvent rechercher un accompagnateur.",
        )
        return redirect("accueil")

    form = RechercheAccompagnateurForm(request.GET or None)

    profils = (
        ProfilAccompagnement.objects.filter(
            statut_profil="ACTIF",
            id_etudiant__statut_compte="ACTIF",
        )
        .exclude(id_etudiant=etudiant)
        .select_related(
            "id_etudiant",
            "id_etudiant__id_programme",
            "id_etudiant__id_niveau",
        )
        .order_by("id_profil_accompagnement")
    )

    if form.is_valid():
        type_accompagnement = form.cleaned_data.get("type_accompagnement")
        competence = form.cleaned_data.get("competence")

        if type_accompagnement:
            profils = profils.filter(type_accompagnement=type_accompagnement)

        if competence:
            etudiants_competents = Maitriser.objects.filter(
                id_competence=competence
            ).values("id_etudiant_id")

            profils = profils.filter(id_etudiant_id__in=etudiants_competents)

    return render(
        request,
        "mentoring/liste_accompagnateurs.html",
        {
            "profils": profils,
            "form": form,
        },
    )


@login_required
def envoyer_demande_accompagnement(request, id_profil):
    try:
        etudiant = Etudiant.objects.get(
            id_utilisateur=request.user,
            statut_compte="ACTIF",
        )
    except Etudiant.DoesNotExist:
        messages.error(request, "Tu dois posséder un compte étudiant actif.")
        return redirect("accueil")

    try:
        profil = ProfilAccompagnement.objects.select_related("id_etudiant").get(
            id_profil_accompagnement=id_profil,
            statut_profil="ACTIF",
            id_etudiant__statut_compte="ACTIF",
        )
    except ProfilAccompagnement.DoesNotExist:
        messages.error(request, "Cet accompagnateur n'est pas disponible.")
        return redirect("mentoring:liste_accompagnateurs")

    if profil.id_etudiant == etudiant:
        messages.error(
            request, "Tu ne peux pas te demander un accompagnement à toi-même."
        )
        return redirect("mentoring:liste_accompagnateurs")

    if request.method == "POST":
        form = DemandeAccompagnementForm(request.POST)

        if form.is_valid():

            # Compter les accompagnements actuellement en cours
            nombre_accompagnements = Accompagnement.objects.filter(
                id_demande_accompagnement__id_profil_accompagnement=profil,
                statut_accompagnement="EN_COURS",
            ).count()

            # Déterminer le statut selon la capacité disponible
            if nombre_accompagnements >= profil.capacite_max:
                statut = "EN_LISTE_ATTENTE"
            else:
                statut = "EN_ATTENTE"

            demande = form.save(commit=False)
            demande.date_demande = timezone.now()
            demande.date_expiration = demande.date_demande + timedelta(days=7)
            demande.statut_demande = statut
            demande.id_etudiant = etudiant
            demande.id_profil_accompagnement = profil
            demande.save()

            for competence in form.cleaned_data["competences"]:
                Concerner.objects.create(
                    id_demande_accompagnement=demande,
                    id_competence=competence,
                )

            if statut == "EN_LISTE_ATTENTE":
                messages.success(
                    request,
                    "Ta demande a été ajoutée à la liste d'attente.",
                )
            else:
                messages.success(
                    request,
                    "Ta demande a été envoyée avec succès.",
                )

            return redirect("mentoring:liste_accompagnateurs")

    else:
        form = DemandeAccompagnementForm()

    return render(
        request,
        "mentoring/envoyer_demande.html",
        {
            "form": form,
            "profil": profil,
        },
    )


@login_required
def demandes_recues(request):
    try:
        etudiant = Etudiant.objects.get(
            id_utilisateur=request.user,
            statut_compte="ACTIF",
        )
    except Etudiant.DoesNotExist:
        messages.error(request, "Tu dois posséder un compte étudiant actif.")
        return redirect("accueil")

    try:
        profil = ProfilAccompagnement.objects.get(id_etudiant=etudiant)
    except ProfilAccompagnement.DoesNotExist:
        messages.error(request, "Tu ne possèdes pas de profil d'accompagnement.")
        return redirect("mentoring:creer_profil_accompagnement")

    DemandeAccompagnement.objects.filter(
        id_profil_accompagnement=profil,
        statut_demande__in=["EN_ATTENTE", "EN_LISTE_ATTENTE"],
        date_expiration__lte=timezone.now(),
    ).update(statut_demande="ANNULEE")
    promouvoir_demande_suivante(profil)
    demandes = (
        DemandeAccompagnement.objects.filter(id_profil_accompagnement=profil)
        .select_related("id_etudiant", "id_etudiant__id_niveau")
        .prefetch_related("concerner_set__id_competence")
        .order_by("date_demande")
    )

    return render(
        request,
        "mentoring/demandes_recues.html",
        {
            "demandes": demandes,
        },
    )


@login_required
def traiter_demande(request, id_demande):
    if request.method != "POST":
        return redirect("mentoring:demandes_recues")

    try:
        etudiant = Etudiant.objects.get(
            id_utilisateur=request.user,
            statut_compte="ACTIF",
        )
    except Etudiant.DoesNotExist:
        messages.error(request, "Tu dois posséder un compte étudiant actif.")
        return redirect("accueil")

    try:
        profil = ProfilAccompagnement.objects.get(id_etudiant=etudiant)
        demande = DemandeAccompagnement.objects.select_related(
            "id_profil_accompagnement"
        ).get(
            id_demande_accompagnement=id_demande,
            id_profil_accompagnement=profil,
        )
    except (
        ProfilAccompagnement.DoesNotExist,
        DemandeAccompagnement.DoesNotExist,
    ):
        messages.error(request, "Cette demande est introuvable.")
        return redirect("mentoring:demandes_recues")

    if demande.statut_demande != "EN_ATTENTE":
        messages.warning(request, "Cette demande a déjà été traitée.")
        return redirect("mentoring:demandes_recues")

    if timezone.now() >= demande.date_expiration:
        demande.statut_demande = "ANNULEE"
        demande.save(update_fields=["statut_demande"])
        promouvoir_demande_suivante(profil)
        messages.warning(request, "Cette demande a expiré.")
        return redirect("mentoring:demandes_recues")

    action = request.POST.get("action")

    if action == "REFUSER":
        demande.statut_demande = "REFUSEE"
        demande.save(update_fields=["statut_demande"])
        promouvoir_demande_suivante(profil)
        messages.success(request, "La demande a été refusée.")

    elif action == "ACCEPTER":
        form = ReponseDemandeForm(request.POST)

        if form.is_valid():
            demande_prioritaire = (
                DemandeAccompagnement.objects.filter(
                    id_profil_accompagnement=profil,
                    statut_demande="EN_ATTENTE",
                    date_expiration__gt=timezone.now(),
                    date_demande__lte=demande.date_demande,
                )
                .exclude(
                    id_demande_accompagnement=demande.id_demande_accompagnement,
                )
                .order_by(
                    "date_demande",
                    "id_demande_accompagnement",
                )
                .first()
            )

            if demande_prioritaire is not None:
                messages.warning(
                    request,
                    "Tu dois d'abord traiter les demandes les plus anciennes.",
                )
                return redirect("mentoring:demandes_recues")

            accompagnements_actifs = Accompagnement.objects.filter(
                id_demande_accompagnement__id_profil_accompagnement=profil,
                statut_accompagnement="EN_COURS",
            ).count()

            if accompagnements_actifs >= profil.capacite_max:
                messages.error(
                    request,
                    "Ta capacité maximale est atteinte. Tu ne peux pas accepter cette demande.",
                )
                return redirect("mentoring:demandes_recues")

            with transaction.atomic():
                demande.statut_demande = "ACCEPTEE"
                demande.save(update_fields=["statut_demande"])

                # Créer l'accompagnement
                accompagnement = Accompagnement.objects.create(
                    date_creation=timezone.now(),
                    modalite=form.cleaned_data["modalite"],
                    statut_accompagnement="EN_COURS",
                    id_demande_accompagnement=demande,
                )

                # Créer la conversation privée
                conversation = Conversation.objects.create(
                    type_conversation="PRIVEE",
                    date_creation=timezone.now(),
                    id_accompagnement=accompagnement,
                )

                # Ajouter l'étudiant demandeur
                ParticipationConversation.objects.create(
                    date_adhesion=timezone.now(),
                    statut_participation="ACTIF",
                    id_etudiant=demande.id_etudiant,
                    id_conversation=conversation,
                )

                # Ajouter l'étudiant accompagnateur
                ParticipationConversation.objects.create(
                    date_adhesion=timezone.now(),
                    statut_participation="ACTIF",
                    id_etudiant=etudiant,
                    id_conversation=conversation,
                )

            messages.success(request, "La demande a été acceptée.")

        else:
            messages.error(request, "La modalité choisie est invalide.")

    else:
        messages.error(request, "Action non reconnue.")

    return redirect("mentoring:demandes_recues")


@login_required
def changer_statut_profil(request):
    if request.method != "POST":
        return redirect("mentoring:mon_profil_accompagnement")

    etudiant = Etudiant.objects.filter(
        id_utilisateur=request.user, statut_compte="ACTIF"
    ).first()

    if etudiant is None:
        messages.error(request, "Votre compte étudiant n'est pas actif.")
        return redirect("mentoring:mon_profil_accompagnement")

    profil = ProfilAccompagnement.objects.filter(id_etudiant=etudiant).first()

    if profil is None:
        messages.error(request, "Vous ne possédez aucun profil d'accompagnement.")
        return redirect("mentoring:mon_profil_accompagnement")

    if profil.statut_profil == "ACTIF":
        profil.statut_profil = "EN_PAUSE"
        messages.success(request, "Votre profil est maintenant en pause.")
    else:
        profil.statut_profil = "ACTIF"
        messages.success(request, "Votre profil est maintenant actif.")

    profil.save(update_fields=["statut_profil"])

    return redirect("mentoring:mon_profil_accompagnement")


@login_required
def terminer_accompagnement(request, id_accompagnement):
    if request.method != "POST":
        return redirect("mentoring:mon_profil_accompagnement")

    etudiant = Etudiant.objects.filter(
        id_utilisateur=request.user,
        statut_compte="ACTIF",
    ).first()

    if etudiant is None:
        messages.error(request, "Votre compte étudiant n'est pas actif.")
        return redirect("accueil")

    accompagnement = (
        Accompagnement.objects.filter(
            id_accompagnement=id_accompagnement,
            statut_accompagnement="EN_COURS",
        )
        .filter(
            models.Q(id_demande_accompagnement__id_etudiant=etudiant)
            | models.Q(
                id_demande_accompagnement__id_profil_accompagnement__id_etudiant=etudiant
            )
        )
        .first()
    )

    if accompagnement is None:
        messages.error(
            request,
            "Cet accompagnement est introuvable ou ne vous concerne pas.",
        )
        return redirect("mentoring:mon_profil_accompagnement")

    accompagnement.statut_accompagnement = "TERMINE"
    accompagnement.date_fin = timezone.localdate()
    accompagnement.save(update_fields=["statut_accompagnement", "date_fin"])

    # Rechercher le profil de l'accompagnateur
    profil = accompagnement.id_demande_accompagnement.id_profil_accompagnement

    # Vérifier que le profil est actif avant de libérer une demande
    if profil.statut_profil == "ACTIF":

        # Récupérer la demande valide la plus ancienne
        demande_suivante = (
            DemandeAccompagnement.objects.filter(
                id_profil_accompagnement=profil,
                statut_demande="EN_LISTE_ATTENTE",
                date_expiration__gt=timezone.now(),
            )
            .order_by(
                "date_demande",
                "id_demande_accompagnement",
            )
            .first()
        )

        # La faire sortir de la liste d'attente
        if demande_suivante:
            demande_suivante.statut_demande = "EN_ATTENTE"
            demande_suivante.save(update_fields=["statut_demande"])

    messages.success(request, "L'accompagnement a été clôturé.")

    return redirect("mentoring:mon_profil_accompagnement")


@login_required
def annuler_accompagnement(request, id_accompagnement):
    if request.method != "POST":
        return redirect("mentoring:mon_profil_accompagnement")

    etudiant = Etudiant.objects.filter(
        id_utilisateur=request.user,
        statut_compte="ACTIF",
    ).first()

    if etudiant is None:
        messages.error(request, "Votre compte étudiant n'est pas actif.")
        return redirect("accueil")

    accompagnement = (
        Accompagnement.objects.filter(
            id_accompagnement=id_accompagnement,
            statut_accompagnement="EN_COURS",
        )
        .filter(
            models.Q(id_demande_accompagnement__id_etudiant=etudiant)
            | models.Q(
                id_demande_accompagnement__id_profil_accompagnement__id_etudiant=etudiant
            )
        )
        .first()
    )

    if accompagnement is None:
        messages.error(
            request,
            "Cet accompagnement est introuvable ou ne vous concerne pas.",
        )
        return redirect("mentoring:mon_profil_accompagnement")

    accompagnement.statut_accompagnement = "ANNULE"
    accompagnement.date_fin = timezone.localdate()
    accompagnement.save(update_fields=["statut_accompagnement", "date_fin"])

    profil = accompagnement.id_demande_accompagnement.id_profil_accompagnement

    promouvoir_demande_suivante(profil)

    messages.success(request, "L'accompagnement a été annulé.")

    return redirect("mentoring:mon_profil_accompagnement")


@login_required
def mes_demandes_accompagnement(request):
    try:
        etudiant = Etudiant.objects.get(
            id_utilisateur=request.user,
            statut_compte="ACTIF",
        )
    except Etudiant.DoesNotExist:
        messages.error(request, "Tu dois posséder un compte étudiant actif.")
        return redirect("accueil")

    demandes = (
        DemandeAccompagnement.objects.filter(id_etudiant=etudiant)
        .select_related(
            "id_profil_accompagnement",
            "id_profil_accompagnement__id_etudiant",
        )
        .order_by("-date_demande")
    )

    return render(
        request,
        "mentoring/mes_demandes.html",
        {"demandes": demandes},
    )


@login_required
def renouveler_demande_accompagnement(request, id_demande):
    if request.method != "POST":
        return redirect("mentoring:mes_demandes_accompagnement")

    try:
        etudiant = Etudiant.objects.get(
            id_utilisateur=request.user,
            statut_compte="ACTIF",
        )
    except Etudiant.DoesNotExist:
        messages.error(request, "Tu dois posséder un compte étudiant actif.")
        return redirect("accueil")

    try:
        ancienne_demande = DemandeAccompagnement.objects.get(
            id_demande_accompagnement=id_demande,
            id_etudiant=etudiant,
        )
    except DemandeAccompagnement.DoesNotExist:
        messages.error(request, "Cette demande est introuvable.")
        return redirect("mentoring:mes_demandes_accompagnement")

    if ancienne_demande.statut_demande != "ANNULEE":
        messages.error(
            request, "Seules les demandes expirées peuvent être renouvelées."
        )
        return redirect("mentoring:mes_demandes_accompagnement")

    if ancienne_demande.date_expiration > timezone.now():
        messages.error(request, "Cette demande n'est pas encore expirée.")
        return redirect("mentoring:mes_demandes_accompagnement")

    if ancienne_demande.renouvellement_effectue:
        messages.error(request, "Cette demande a déjà été renouvelée.")
        return redirect("mentoring:mes_demandes_accompagnement")

    with transaction.atomic():
        ancienne_demande.renouvellement_effectue = True
        ancienne_demande.save(update_fields=["renouvellement_effectue"])

        nouvelle_demande = DemandeAccompagnement.objects.create(
            objectifs=ancienne_demande.objectifs,
            date_demande=timezone.now(),
            date_expiration=timezone.now() + timedelta(days=7),
            statut_demande="EN_ATTENTE",
            id_etudiant=etudiant,
            id_profil_accompagnement=ancienne_demande.id_profil_accompagnement,
            renouvellement_effectue=True,
        )

        competences = Concerner.objects.filter(
            id_demande_accompagnement=ancienne_demande
        )

        for competence in competences:
            Concerner.objects.create(
                id_demande_accompagnement=nouvelle_demande,
                id_competence=competence.id_competence,
            )

    messages.success(request, "Ta demande a été renouvelée pour 7 jours.")

    return redirect("mentoring:mes_demandes_accompagnement")
