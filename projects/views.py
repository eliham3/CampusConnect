from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from django.db import transaction
from django.contrib import messages

from messaging.models import Conversation, ParticipationConversation
from .models import (
    Projet,
    Equipe,
    Participer,
    RechercherProjetCompetence,
    Candidature,
    TransfertResponsabilite,
)
from .forms import (
    ProjetForm,
    CandidatureForm,
    TransfertResponsabiliteForm,
    ChangerStatutProjetForm,
)
from core.models import Notification, FavoriProjet
from accounts.models import Etudiant


def liste_projets(request):
    from django.db.models import Q
    from accounts.models import Competence

    recherche = request.GET.get("q", "").strip()
    categorie = request.GET.get("categorie", "").strip()
    modalite = request.GET.get("modalite", "").strip()
    statut = request.GET.get("statut", "").strip()
    competence_id = request.GET.get("competence", "").strip()

    projets = (
        Projet.objects.select_related("id_etudiant", "id_equipe")
        .prefetch_related(
            "rechercherprojetcompetence_set__id_competence",
            "id_equipe__participer_set",
        )
        .exclude(statut="EN_ATTENTE_ADMIN")
        .order_by("-date_publication")
    )

    if recherche:
        projets = projets.filter(
            Q(titre__icontains=recherche)
            | Q(description__icontains=recherche)
            | Q(objectifs__icontains=recherche)
            | Q(categorie__icontains=recherche)
        )
    if categorie:
        projets = projets.filter(categorie__icontains=categorie)
    if modalite in {choix[0] for choix in Projet.MODALITES}:
        projets = projets.filter(modalite=modalite)
    if statut in {choix[0] for choix in Projet.STATUTS if choix[0] != "EN_ATTENTE_ADMIN"}:
        projets = projets.filter(statut=statut)
    if competence_id.isdigit():
        projets = projets.filter(
            rechercherprojetcompetence__id_competence_id=int(competence_id)
        )

    projets = projets.distinct()
    for projet in projets:
        projet.nombre_membres = sum(
            1
            for participation in projet.id_equipe.participer_set.all()
            if participation.statut_participation == "ACTIF"
        )

    return render(
        request,
        "projects/liste_projets.html",
        {
            "projets": projets,
            "recherche": recherche,
            "categorie_selectionnee": categorie,
            "modalite_selectionnee": modalite,
            "statut_selectionne": statut,
            "competence_selectionnee": competence_id,
            "competences": Competence.objects.order_by("libelle"),
            "modalites": Projet.MODALITES,
            "statuts": [c for c in Projet.STATUTS if c[0] != "EN_ATTENTE_ADMIN"],
        },
    )

@login_required
def detail_projet(request, id_projet):
    projet = get_object_or_404(
        Projet.objects.select_related(
            "id_etudiant",
            "id_equipe",
        ).prefetch_related(
            "rechercherprojetcompetence_set__id_competence",
            "id_equipe__participer_set__id_etudiant",
        ),
        id_projet=id_projet,
    )

    participations = projet.id_equipe.participer_set.filter(
        statut_participation="ACTIF"
    )

    form_transfert = TransfertResponsabiliteForm(equipe=projet.id_equipe)

    deja_candidat = False
    peut_candidater = False
    est_favori = False

    if request.user.is_authenticated and request.user.type_compte == "ETUDIANT":
        try:
            etudiant = request.user.etudiant

            deja_candidat = Candidature.objects.filter(
                id_projet=projet, id_etudiant=etudiant
            ).exists()

            peut_candidater = (
                etudiant.statut_compte == "ACTIF"
                and projet.statut == "RECRUTEMENT"
                and projet.id_etudiant != etudiant
                and not deja_candidat
            )

            est_favori = FavoriProjet.objects.filter(
                id_etudiant=etudiant,
                id_projet=projet,
            ).exists()

        except Exception:
            pass

    transferts_recus = []

    if request.user.is_authenticated:
        try:
            etudiant_connecte = request.user.etudiant

            transferts_recus = TransfertResponsabilite.objects.filter(
                id_equipe=projet.id_equipe,
                successeur=etudiant_connecte,
                statut="EN_ATTENTE",
            )

        except Exception:
            pass

    est_responsable = False

    if request.user.is_authenticated:
        try:
            etudiant_connecte = request.user.etudiant

            est_responsable = Participer.objects.filter(
                id_equipe=projet.id_equipe,
                id_etudiant=etudiant_connecte,
                statut_participation="ACTIF",
                role_membre="RESPONSABLE",
            ).exists()

        except Exception:
            pass

    form_statut = ChangerStatutProjetForm(initial={"statut": projet.statut})

    return render(
        request,
        "projects/detail_projet.html",
        {
            "projet": projet,
            "participations": participations,
            "deja_candidat": deja_candidat,
            "peut_candidater": peut_candidater,
            "form_transfert": form_transfert,
            "transferts_recus": transferts_recus,
            "est_responsable": est_responsable,
            "form_statut": form_statut,
            "est_favori": est_favori,
        },
    )


@login_required


def candidater_projet(request, id_projet):
    try:
        etudiant = request.user.etudiant
    except Exception:
        return redirect("accueil")

    if etudiant.statut_compte != "ACTIF":
        messages.error(request, "Votre compte doit être actif pour candidater.")
        return redirect("liste_projets")

    projet = get_object_or_404(Projet, id_projet=id_projet)

    if projet.statut != "RECRUTEMENT":
        messages.error(request, "Ce projet n'accepte plus de candidatures.")
        return redirect("detail_projet", id_projet=id_projet)

    if projet.id_etudiant == etudiant:
        messages.error(request, "Vous ne pouvez pas candidater à votre propre projet.")
        return redirect("detail_projet", id_projet=id_projet)

    if Candidature.objects.filter(id_projet=projet, id_etudiant=etudiant).exists():
        messages.warning(request, "Vous avez déjà candidaté à ce projet.")
        return redirect("detail_projet", id_projet=id_projet)

    if request.method == "POST":
        form = CandidatureForm(request.POST)

        if form.is_valid():
            with transaction.atomic():
                # Sérialiser les candidatures vers un même projet et revérifier
                # son état avant l'insertion (double clic / requêtes simultanées).
                projet = Projet.objects.select_for_update().get(pk=projet.pk)
                if projet.statut != "RECRUTEMENT":
                    messages.error(
                        request,
                        "Ce projet n'accepte plus de candidatures.",
                    )
                    return redirect("detail_projet", id_projet=id_projet)

                if Candidature.objects.filter(
                    id_projet=projet,
                    id_etudiant=etudiant,
                ).exists():
                    messages.warning(request, "Vous avez déjà candidaté à ce projet.")
                    return redirect("detail_projet", id_projet=id_projet)

                candidature = form.save(commit=False)
                candidature.id_projet = projet
                candidature.id_etudiant = etudiant
                candidature.date_candidature = timezone.now()
                candidature.statut_candidature = "EN_ATTENTE"
                candidature.save()

                Notification.objects.create(
                    type_notification="NOUVELLE_CANDIDATURE",
                    contenu=(
                        f"{etudiant.prenom} {etudiant.nom} "
                        f"a candidaté à votre projet « {projet.titre} »."
                    ),
                    date_creation=timezone.now(),
                    date_lecture=None,
                    id_etudiant=projet.id_etudiant,
                )

            messages.success(request, "Votre candidature a été envoyée avec succès.")
            return redirect("detail_projet", id_projet=id_projet)

    else:
        form = CandidatureForm()

    return render(
        request,
        "projects/candidater.html",
        {
            "form": form,
            "projet": projet,
        },
    )


@login_required
def creer_projet(request):
    try:
        etudiant = request.user.etudiant
    except Exception:
        return redirect("accueil")

    if etudiant.statut_compte != "ACTIF":
        messages.error(request, "Votre compte doit être actif pour publier un projet.")
        return redirect("liste_projets")

    if request.method == "POST":
        form = ProjetForm(request.POST)

        if form.is_valid():
            competences = form.cleaned_data["competences_recherchees"]

            with transaction.atomic():
                # Verrouiller l'étudiant pour sérialiser les créations simultanées.
                etudiant = Etudiant.objects.select_for_update().get(pk=etudiant.pk)
                projets_actifs = Projet.objects.filter(
                    id_etudiant=etudiant,
                    statut__in=["RECRUTEMENT", "EN_COURS"],
                ).count()

                if projets_actifs >= 5:
                    messages.error(
                        request,
                        "Vous ne pouvez pas avoir plus de cinq projets actifs.",
                    )
                    return redirect("liste_projets")

                equipe = Equipe.objects.create(
                    date_creation=timezone.now(), statut_equipe="ACTIVE"
                )

                projet = form.save(commit=False)
                projet.id_etudiant = etudiant
                projet.id_equipe = equipe
                projet.date_publication = timezone.now()
                projet.statut = "RECRUTEMENT"
                projet.save()

                Participer.objects.create(
                    id_etudiant=etudiant,
                    id_equipe=equipe,
                    date_adhesion=timezone.now(),
                    role_membre="RESPONSABLE",
                    statut_participation="ACTIF",
                )

                for competence in competences:
                    RechercherProjetCompetence.objects.create(
                        id_projet=projet, id_competence=competence
                    )

            messages.success(request, "Votre projet a été publié avec succès.")
            return redirect("liste_projets")

    else:
        form = ProjetForm()

    return render(request, "projects/creer_projet.html", {"form": form})


@login_required
def liste_candidatures(request, id_projet):
    try:
        etudiant = request.user.etudiant
    except Exception:
        return redirect("accueil")
    if etudiant.statut_compte != "ACTIF":
        messages.error(
            request,
            "Votre compte doit être actif pour consulter les candidatures.",
        )
        return redirect("liste_projets")

    projet = get_object_or_404(Projet, id_projet=id_projet)

    # Vérifier que l'étudiant est le responsable actuel
    est_responsable = Participer.objects.filter(
        id_equipe=projet.id_equipe,
        id_etudiant=etudiant,
        statut_participation="ACTIF",
        role_membre="RESPONSABLE",
    ).exists()

    if not est_responsable:
        messages.error(
            request,
            "Seul le responsable actuel peut consulter les candidatures.",
        )
        return redirect("detail_projet", id_projet=id_projet)

    candidatures = (
        Candidature.objects.filter(id_projet=projet)
        .select_related("id_etudiant")
        .order_by("-date_candidature")
    )

    return render(
        request,
        "projects/liste_candidatures.html",
        {
            "projet": projet,
            "candidatures": candidatures,
        },
    )


@login_required
def traiter_candidature(request, id_candidature, decision):
    if request.method != "POST":
        return redirect("liste_projets")

    try:
        etudiant = request.user.etudiant
    except Exception:
        return redirect("accueil")
    if etudiant.statut_compte != "ACTIF":
        messages.error(
            request,
            "Votre compte doit être actif pour traiter les candidatures.",
        )
        return redirect("liste_projets")

    candidature = get_object_or_404(
        Candidature.objects.select_related(
            "id_projet",
            "id_etudiant",
            "id_projet__id_equipe",
        ),
        id_candidature=id_candidature,
    )

    projet = candidature.id_projet
    if projet.statut != "RECRUTEMENT":
        messages.error(
            request,
            "Ce projet n'accepte plus de candidatures.",
        )
        return redirect(
            "liste_candidatures",
            id_projet=projet.id_projet,
        )

    # Vérifier que l'étudiant est le responsable actuel
    est_responsable = Participer.objects.filter(
        id_equipe=projet.id_equipe,
        id_etudiant=etudiant,
        statut_participation="ACTIF",
        role_membre="RESPONSABLE",
    ).exists()

    if not est_responsable:
        messages.error(
            request,
            "Seul le responsable actuel peut traiter les candidatures.",
        )
        return redirect("detail_projet", id_projet=projet.id_projet)

    if candidature.statut_candidature != "EN_ATTENTE":
        messages.warning(request, "Cette candidature a déjà été traitée.")
        return redirect(
            "liste_candidatures",
            id_projet=projet.id_projet,
        )

    if decision not in ["accepter", "refuser"]:
        messages.error(request, "Décision invalide.")
        return redirect(
            "liste_candidatures",
            id_projet=projet.id_projet,
        )

    with transaction.atomic():
        # Le verrou sur l'équipe empêche deux acceptations simultanées
        # de lire la même capacité disponible.
        equipe = Equipe.objects.select_for_update().get(
            pk=projet.id_equipe_id
        )
        projet = Projet.objects.select_for_update().get(pk=projet.pk)
        candidature = Candidature.objects.select_for_update().select_related(
            "id_etudiant"
        ).get(pk=candidature.pk)

        if candidature.statut_candidature != "EN_ATTENTE":
            messages.warning(request, "Cette candidature a déjà été traitée.")
            return redirect("liste_candidatures", id_projet=projet.id_projet)

        if projet.statut != "RECRUTEMENT":
            messages.error(request, "Ce projet n'accepte plus de candidatures.")
            return redirect("liste_candidatures", id_projet=projet.id_projet)

        est_responsable = Participer.objects.filter(
            id_equipe=equipe,
            id_etudiant=etudiant,
            statut_participation="ACTIF",
            role_membre="RESPONSABLE",
        ).exists()
        if not est_responsable:
            messages.error(
                request,
                "Seul le responsable actuel peut traiter les candidatures.",
            )
            return redirect("detail_projet", id_projet=projet.id_projet)

        if decision == "accepter":
            if candidature.id_etudiant is None or candidature.id_etudiant.statut_compte != "ACTIF":
                messages.error(
                    request,
                    "Impossible d'accepter : le compte de cet étudiant n'est pas actif.",
                )
                return redirect(
                    "liste_candidatures",
                    id_projet=projet.id_projet,
                )
            participation_existante = Participer.objects.filter(
                id_etudiant=candidature.id_etudiant,
                id_equipe=equipe,
            ).first()

            if participation_existante:
                if participation_existante.statut_participation == "ACTIF":
                    messages.error(
                        request,
                        "Cet étudiant appartient déjà à l'équipe.",
                    )
                    return redirect(
                        "liste_candidatures",
                        id_projet=projet.id_projet,
                    )

            nombre_membres = Participer.objects.filter(
                id_equipe=equipe,
                statut_participation="ACTIF",
            ).count()

            if nombre_membres >= projet.taille_equipe_max:
                messages.error(
                    request,
                    "Impossible d'accepter : l'équipe a atteint sa capacité maximale.",
                )
                return redirect(
                    "liste_candidatures",
                    id_projet=projet.id_projet,
                )

            candidature.statut_candidature = "ACCEPTEE"

            if participation_existante:
                participation_existante.date_adhesion = timezone.now()
                participation_existante.role_membre = "MEMBRE"
                participation_existante.statut_participation = "ACTIF"

                participation_existante.save(
                    update_fields=[
                        "date_adhesion",
                        "role_membre",
                        "statut_participation",
                    ]
                )
            else:
                Participer.objects.create(
                    id_etudiant=candidature.id_etudiant,
                    id_equipe=equipe,
                    date_adhesion=timezone.now(),
                    role_membre="MEMBRE",
                    statut_participation="ACTIF",
                )

            # Récupérer ou créer la conversation de l'équipe
            conversation, creee = Conversation.objects.get_or_create(
                id_equipe=equipe,
                defaults={
                    "type_conversation": "EQUIPE",
                    "date_creation": timezone.now(),
                    "id_accompagnement": None,
                },
            )

            # Ajouter le responsable à la conversation
            ParticipationConversation.objects.get_or_create(
                id_etudiant=etudiant,
                id_conversation=conversation,
                statut_participation="ACTIF",
                defaults={
                    "date_adhesion": timezone.now(),
                    "date_depart": None,
                },
            )

            # Ajouter le nouveau membre à la conversation
            ParticipationConversation.objects.get_or_create(
                id_etudiant=candidature.id_etudiant,
                id_conversation=conversation,
                statut_participation="ACTIF",
                defaults={
                    "date_adhesion": timezone.now(),
                    "date_depart": None,
                },
            )

            # Synchroniser les autres membres actifs de l'équipe
            membres_actifs = (
                Participer.objects.filter(
                    id_equipe=equipe,
                    statut_participation="ACTIF",
                )
                .exclude(id_etudiant=etudiant)
                .exclude(id_etudiant=candidature.id_etudiant)
            )

            for membre in membres_actifs:
                ParticipationConversation.objects.get_or_create(
                    id_etudiant=membre.id_etudiant,
                    id_conversation=conversation,
                    statut_participation="ACTIF",
                    defaults={
                        "date_adhesion": timezone.now(),
                        "date_depart": None,
                    },
                )

            contenu = (
                f"Votre candidature au projet « {projet.titre} » "
                "a été acceptée. Vous avez été ajouté à l'équipe."
            )

            type_notification = "CANDIDATURE_ACCEPTEE"

        else:
            candidature.statut_candidature = "REFUSEE"

            contenu = (
                f"Votre candidature au projet « {projet.titre} » " "a été refusée."
            )

            type_notification = "CANDIDATURE_REFUSEE"

        candidature.date_decision = timezone.now()
        candidature.save()

        Notification.objects.create(
            type_notification=type_notification,
            contenu=contenu,
            date_creation=timezone.now(),
            date_lecture=None,
            id_etudiant=candidature.id_etudiant,
        )

    messages.success(request, "La candidature a été traitée avec succès.")

    return redirect(
        "liste_candidatures",
        id_projet=projet.id_projet,
    )


@login_required
def retirer_membre(request, id_projet, id_etudiant):
    if request.method != "POST":
        return redirect("liste_projets")

    try:
        etudiant = request.user.etudiant
    except Exception:
        return redirect("accueil")

    if etudiant.statut_compte != "ACTIF":
        messages.error(
            request,
            "Votre compte doit être actif pour gérer l'équipe.",
        )
        return redirect("liste_projets")

    projet = get_object_or_404(Projet, id_projet=id_projet)

    # Vérifier que l'utilisateur est le responsable actuel
    est_responsable = Participer.objects.filter(
        id_equipe=projet.id_equipe,
        id_etudiant=etudiant,
        statut_participation="ACTIF",
        role_membre="RESPONSABLE",
    ).exists()

    if not est_responsable:
        messages.error(
            request,
            "Seul le responsable actuel peut retirer un membre.",
        )
        return redirect("detail_projet", id_projet=id_projet)

    participation = get_object_or_404(
        Participer,
        id_equipe=projet.id_equipe,
        id_etudiant_id=id_etudiant,
        statut_participation="ACTIF",
    )

    if participation.role_membre == "RESPONSABLE":
        messages.error(
            request,
            "Le responsable ne peut pas être retiré de son équipe.",
        )
        return redirect("detail_projet", id_projet=id_projet)

    participation.statut_participation = "RETIRE"
    participation.save(update_fields=["statut_participation"])
    # Désactiver la participation du membre à la conversation d'équipe
    conversation = Conversation.objects.filter(
        id_equipe=projet.id_equipe,
        type_conversation="EQUIPE",
    ).first()

    if conversation:
        ParticipationConversation.objects.filter(
            id_conversation=conversation,
            id_etudiant=participation.id_etudiant,
            statut_participation="ACTIF",
        ).update(
            statut_participation="INACTIF",
            date_depart=timezone.now(),
        )

    messages.success(request, "Le membre a été retiré de l'équipe.")

    return redirect("detail_projet", id_projet=id_projet)


@login_required
def quitter_projet(request, id_projet):
    if request.method != "POST":
        return redirect("liste_projets")

    try:
        etudiant = request.user.etudiant
    except Exception:
        return redirect("accueil")

    if etudiant.statut_compte != "ACTIF":
        messages.error(
            request,
            "Votre compte doit être actif pour effectuer cette action.",
        )
        return redirect("liste_projets")

    projet = get_object_or_404(Projet, id_projet=id_projet)

    participation = get_object_or_404(
        Participer,
        id_equipe=projet.id_equipe,
        id_etudiant=etudiant,
        statut_participation="ACTIF",
    )

    if participation.role_membre == "RESPONSABLE":
        messages.error(
            request,
            "Vous devez transférer la responsabilité avant de quitter le projet.",
        )
        return redirect("detail_projet", id_projet=id_projet)

    participation.statut_participation = "QUITTE"
    participation.save(update_fields=["statut_participation"])
    # Désactiver la participation à la conversation d'équipe
    conversation = Conversation.objects.filter(
        id_equipe=projet.id_equipe,
        type_conversation="EQUIPE",
    ).first()

    if conversation:
        ParticipationConversation.objects.filter(
            id_conversation=conversation,
            id_etudiant=etudiant,
            statut_participation="ACTIF",
        ).update(
            statut_participation="INACTIF",
            date_depart=timezone.now(),
        )

    messages.success(
        request,
        "Vous avez quitté l'équipe avec succès.",
    )

    return redirect("detail_projet", id_projet=id_projet)


@login_required
def demander_transfert(request, id_projet):
    if request.method != "POST":
        return redirect("liste_projets")

    try:
        etudiant = request.user.etudiant
    except Exception:
        return redirect("accueil")
    if etudiant.statut_compte != "ACTIF":
        messages.error(
            request,
            "Votre compte doit être actif pour effectuer cette action.",
        )
        return redirect("liste_projets")
    projet = get_object_or_404(Projet, id_projet=id_projet)
    if projet.statut not in ["RECRUTEMENT", "EN_COURS"]:
        messages.error(
            request,
            "Le transfert est impossible pour un projet terminé ou annulé.",
        )
        return redirect("detail_projet", id_projet=id_projet)
    # Vérifier que l'étudiant est le responsable actuel
    participation = get_object_or_404(
        Participer,
        id_equipe=projet.id_equipe,
        id_etudiant=etudiant,
        statut_participation="ACTIF",
        role_membre="RESPONSABLE",
    )

    # Vérifier qu'aucun transfert n'est déjà en attente
    transfert_en_attente = TransfertResponsabilite.objects.filter(
        id_equipe=projet.id_equipe,
        statut="EN_ATTENTE",
    ).exists()

    if transfert_en_attente:
        messages.error(request, "Une demande de transfert est déjà en attente.")
        return redirect("detail_projet", id_projet=id_projet)

    form = TransfertResponsabiliteForm(
        request.POST,
        equipe=projet.id_equipe,
    )

    if form.is_valid():
        successeur = form.cleaned_data["successeur"].id_etudiant

        transfert = TransfertResponsabilite.objects.create(
            id_equipe=projet.id_equipe,
            responsable_actuel=etudiant,
            successeur=successeur,
            statut="EN_ATTENTE",
            date_demande=timezone.now(),
        )

        Notification.objects.create(
            type_notification="TRANSFERT_RESPONSABILITE",
            contenu=(
                f"{etudiant.prenom} {etudiant.nom} vous propose de devenir "
                f"responsable de l'équipe du projet « {projet.titre} ». "
                "Consultez le projet pour accepter ou refuser."
            ),
            date_creation=timezone.now(),
            date_lecture=None,
            id_etudiant=successeur,
        )

        messages.success(
            request,
            "Votre demande de transfert a été envoyée au membre choisi.",
        )
    else:
        messages.error(request, "Veuillez sélectionner un membre valide.")

    return redirect("detail_projet", id_projet=id_projet)


@login_required
def traiter_transfert(request, id_transfert, decision):
    if request.method != "POST" or decision not in ["accepter", "refuser"]:
        return redirect("liste_projets")

    try:
        etudiant = request.user.etudiant
    except Exception:
        return redirect("accueil")
    if etudiant.statut_compte != "ACTIF":
        messages.error(
            request,
            "Votre compte doit être actif pour traiter ce transfert.",
        )
        return redirect("liste_projets")
    transfert = get_object_or_404(
        TransfertResponsabilite,
        id_transfert=id_transfert,
        successeur=etudiant,
        statut="EN_ATTENTE",
    )

    equipe = transfert.id_equipe
    projet = get_object_or_404(Projet, id_equipe=equipe)

    if projet.statut not in ["RECRUTEMENT", "EN_COURS"]:
        messages.error(
            request,
            "Ce transfert n'est plus possible pour ce projet.",
        )
        return redirect("detail_projet", id_projet=projet.id_projet)
    ancien_responsable_actif = Participer.objects.filter(
        id_equipe=equipe,
        id_etudiant=transfert.responsable_actuel,
        statut_participation="ACTIF",
        role_membre="RESPONSABLE",
    ).exists()

    if not ancien_responsable_actif:
        messages.error(
            request,
            "Ce transfert n'est plus valide : le responsable a changé.",
        )
        return redirect("liste_projets")
    nouveau_responsable_actif = Participer.objects.filter(
        id_equipe=equipe,
        id_etudiant=etudiant,
        statut_participation="ACTIF",
        role_membre="MEMBRE",
    ).exists()

    if not nouveau_responsable_actif:
        messages.error(
            request,
            "Ce transfert n'est plus valide : vous ne faites plus partie de l'équipe.",
        )
        return redirect("liste_projets")

    if decision == "accepter":
        with transaction.atomic():
            ancien_responsable = Participer.objects.get(
                id_equipe=equipe,
                id_etudiant=transfert.responsable_actuel,
                statut_participation="ACTIF",
                role_membre="RESPONSABLE",
            )

            nouveau_responsable = Participer.objects.get(
                id_equipe=equipe,
                id_etudiant=etudiant,
                statut_participation="ACTIF",
                role_membre="MEMBRE",
            )

            ancien_responsable.role_membre = "MEMBRE"
            ancien_responsable.save(update_fields=["role_membre"])

            nouveau_responsable.role_membre = "RESPONSABLE"
            nouveau_responsable.save(update_fields=["role_membre"])

            transfert.statut = "ACCEPTE"
            transfert.date_decision = timezone.now()
            transfert.save(update_fields=["statut", "date_decision"])
            Notification.objects.create(
                type_notification="TRANSFERT_ACCEPTE",
                contenu=(
                    f"{etudiant.prenom} {etudiant.nom} a accepté votre proposition "
                    f"de transfert de responsabilité pour le projet "
                    f"« {Projet.objects.get(id_equipe=equipe).titre} »."
                ),
                date_creation=timezone.now(),
                date_lecture=None,
                id_etudiant=transfert.responsable_actuel,
            )

        messages.success(request, "Vous êtes désormais le responsable de l'équipe.")

    else:
        transfert.statut = "REFUSE"
        transfert.date_decision = timezone.now()
        transfert.save(update_fields=["statut", "date_decision"])
        Notification.objects.create(
            type_notification="TRANSFERT_REFUSE",
            contenu=(
                f"{etudiant.prenom} {etudiant.nom} a refusé votre proposition "
                "de transfert de responsabilité."
            ),
            date_creation=timezone.now(),
            date_lecture=None,
            id_etudiant=transfert.responsable_actuel,
        )
        messages.info(request, "Vous avez refusé le transfert de responsabilité.")

    return redirect(
        "detail_projet", id_projet=Projet.objects.get(id_equipe=equipe).id_projet
    )


@login_required
def changer_statut_projet(request, id_projet):
    if request.method != "POST":
        return redirect("detail_projet", id_projet=id_projet)

    try:
        etudiant = request.user.etudiant
    except Exception:
        return redirect("accueil")
    if etudiant.statut_compte != "ACTIF":
        messages.error(
            request,
            "Votre compte doit être actif pour modifier le statut du projet.",
        )
        return redirect("liste_projets")

    projet = get_object_or_404(Projet, id_projet=id_projet)

    # Vérifier que l'utilisateur est le responsable actuel
    est_responsable = Participer.objects.filter(
        id_equipe=projet.id_equipe,
        id_etudiant=etudiant,
        statut_participation="ACTIF",
        role_membre="RESPONSABLE",
    ).exists()

    if not est_responsable:
        messages.error(
            request,
            "Seul le responsable actuel peut modifier le statut du projet.",
        )
        return redirect("detail_projet", id_projet=id_projet)

    form = ChangerStatutProjetForm(request.POST)

    if form.is_valid():
        nouveau_statut = form.cleaned_data["statut"]

        transitions_autorisees = {
            "RECRUTEMENT": ["EN_COURS", "TERMINE", "ANNULE"],
            "EN_COURS": ["TERMINE", "ANNULE"],
            "TERMINE": [],
            "ANNULE": [],
        }

        if nouveau_statut not in transitions_autorisees.get(projet.statut, []):
            messages.error(request, "Cette transition de statut n'est pas autorisée.")
        else:
            projet.statut = nouveau_statut
            projet.date_modification = timezone.now()
            projet.save(update_fields=["statut", "date_modification"])

            messages.success(request, "Le statut du projet a été modifié avec succès.")

    else:
        messages.error(request, "Le statut sélectionné est invalide.")

    return redirect("detail_projet", id_projet=id_projet)


@login_required
def signaler_projet(request, id_projet):
    try:
        etudiant = request.user.etudiant
    except Exception:
        messages.error(request, "Cette fonctionnalité est réservée aux étudiants.")
        return redirect("accueil")

    if etudiant.statut_compte != "ACTIF":
        messages.error(request, "Votre compte doit être actif pour signaler un projet.")
        return redirect("liste_projets")

    projet = get_object_or_404(Projet, id_projet=id_projet)

    if projet.id_etudiant == etudiant:
        messages.error(request, "Vous ne pouvez pas signaler votre propre projet.")
        return redirect("detail_projet", id_projet=id_projet)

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
                id_etudiant_auteur=etudiant,
                id_projet_cible=projet,
            )

            messages.success(
                request,
                "Votre signalement a été transmis à l'administration.",
            )
            return redirect("detail_projet", id_projet=id_projet)

        messages.error(request, "Veuillez remplir correctement tous les champs.")

    return render(
        request,
        "projects/signaler_projet.html",
        {"projet": projet},
    )


@login_required
def ajouter_favori_projet(request, id_projet):
    if request.method != "POST":
        return redirect("detail_projet", id_projet=id_projet)

    try:
        etudiant = request.user.etudiant
    except Exception:
        return redirect("accueil")

    if etudiant.statut_compte != "ACTIF":
        messages.error(request, "Ton compte doit être actif.")
        return redirect("detail_projet", id_projet=id_projet)

    projet = get_object_or_404(Projet, id_projet=id_projet)

    FavoriProjet.objects.get_or_create(
        id_etudiant=etudiant,
        id_projet=projet,
        defaults={"date_ajout": timezone.now()},
    )

    messages.success(request, "Projet ajouté à tes favoris.")

    return redirect("detail_projet", id_projet=id_projet)
