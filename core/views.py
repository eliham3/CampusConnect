from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from django.contrib import messages
from collections import defaultdict
from django.core.files.storage import default_storage

from core.models import Notification, FavoriEtudiant, FavoriProjet
from accounts.models import Etudiant, Maitriser, Rechercher, AvoirInteret
from projects.models import (
    Projet,
    Participer,
    Candidature,
    RechercherProjetCompetence,
)
from mentoring.models import Accompagnement
from messaging.models import Message, ParticipationConversation

def accueil(request):
    return render(request, "core/accueil.html")

def recommander_etudiants(etudiant):
    # Récupérer les compétences recherchées par l'étudiant connecté.
    competences_recherchees = set(
        Rechercher.objects.filter(
            id_etudiant=etudiant,
        ).values_list("id_competence_id", flat=True)
    )

    # Récupérer ses centres d'intérêt.
    interets_etudiant = set(
        AvoirInteret.objects.filter(
            id_etudiant=etudiant,
        ).values_list("id_centre_interet_id", flat=True)
    )

    # Récupérer les autres étudiants actifs.
    candidats = list(
        Etudiant.objects.filter(
            statut_compte="ACTIF",
        )
        .exclude(id_etudiant=etudiant.id_etudiant)
        .select_related("id_programme", "id_niveau")
    )

    identifiants = [candidat.id_etudiant for candidat in candidats]

    # Regrouper les compétences maîtrisées par candidat.
    competences_candidats = defaultdict(set)

    for id_etudiant, id_competence in Maitriser.objects.filter(
        id_etudiant__in=identifiants,
    ).values_list("id_etudiant_id", "id_competence_id"):
        competences_candidats[id_etudiant].add(id_competence)

    # Regrouper les centres d'intérêt par candidat.
    interets_candidats = defaultdict(set)

    for id_etudiant, id_interet in AvoirInteret.objects.filter(
        id_etudiant__in=identifiants,
    ).values_list("id_etudiant_id", "id_centre_interet_id"):
        interets_candidats[id_etudiant].add(id_interet)

    recommandations = []

    for candidat in candidats:
        score = 0

        # 1. Correspondance des compétences : 70 points.
        if competences_recherchees:
            correspondances = (
                competences_recherchees
                & competences_candidats[candidat.id_etudiant]
            )

            score += 70 * len(correspondances) / len(competences_recherchees)

        # 2. Correspondance des centres d'intérêt : 20 points.
        if interets_etudiant:
            correspondances = (
                interets_etudiant
                & interets_candidats[candidat.id_etudiant]
            )

            score += 20 * len(correspondances) / len(interets_etudiant)

        # 3. Même programme : 5 points.
        if candidat.id_programme_id == etudiant.id_programme_id:
            score += 5

        # 4. Même niveau : 5 points.
        if candidat.id_niveau_id == etudiant.id_niveau_id:
            score += 5

        photo_url = None

        if candidat.afficher_photo_profil and candidat.photo_profil:
            photo_url = default_storage.url(candidat.photo_profil)

        recommandations.append({
            "etudiant": candidat,
        "score": round(score),
        "photo_profil_url": photo_url,
        })

    # Classer les profils du meilleur score au plus faible.
    recommandations.sort(
        key=lambda recommandation: recommandation["score"],
        reverse=True,
    )

    return recommandations[:5]


def recommander_projets(etudiant):
    # Récupérer les compétences maîtrisées par l'étudiant.
    competences_etudiant = set(
        Maitriser.objects.filter(
            id_etudiant=etudiant,
        ).values_list("id_competence_id", flat=True)
    )

    # Récupérer les équipes auxquelles l'étudiant appartient déjà.
    equipes_actuelles = Participer.objects.filter(
        id_etudiant=etudiant,
        statut_participation="ACTIF",
    ).values_list("id_equipe_id", flat=True)

    # Récupérer les projets auxquels l'étudiant a déjà candidaté.
    projets_candidatures = Candidature.objects.filter(
        id_etudiant=etudiant,
    ).values_list("id_projet_id", flat=True)

    # Récupérer les projets ouverts au recrutement.
    projets = (
        Projet.objects.filter(statut="RECRUTEMENT")
        .exclude(id_etudiant=etudiant)
        .exclude(id_equipe__in=equipes_actuelles)
        .exclude(id_projet__in=projets_candidatures)
        .select_related("id_etudiant", "id_equipe")
    )

    # Regrouper les compétences recherchées par projet.
    competences_projets = defaultdict(set)

    for id_projet, id_competence in RechercherProjetCompetence.objects.filter(
        id_projet__in=projets.values("id_projet"),
    ).values_list("id_projet_id", "id_competence_id"):
        competences_projets[id_projet].add(id_competence)

    recommandations = []

    for projet in projets:
        competences_recherchees = competences_projets[projet.id_projet]

        # Ignorer les projets sans compétence recherchée.
        if not competences_recherchees:
            continue

        # Vérifier la capacité restante de l'équipe.
        nombre_membres = Participer.objects.filter(
            id_equipe=projet.id_equipe,
            statut_participation="ACTIF",
        ).count()

        if nombre_membres >= projet.taille_equipe_max:
            continue

        # Calculer le taux de correspondance des compétences.
        correspondances = (
            competences_etudiant & competences_recherchees
        )

        score = round(
            100 * len(correspondances) / len(competences_recherchees)
        )

        recommandations.append({
            "projet": projet,
            "score": score,
        })

    # Classer les projets du meilleur score au plus faible.
    recommandations.sort(
        key=lambda recommandation: recommandation["score"],
        reverse=True,
    )

    return recommandations[:5]


@login_required
def dashboard(request):
    try:
        etudiant = request.user.etudiant
    except Etudiant.DoesNotExist:
        messages.error(
            request,
            "Le tableau de bord est réservé aux étudiants.",
        )
        return redirect("accueil")

    projets_crees = Projet.objects.filter(id_etudiant=etudiant).order_by(
        "-date_publication"
    )
    projets_rejoints = Participer.objects.filter(
        id_etudiant=etudiant,
        statut_participation="ACTIF",
    ).select_related("id_equipe__projet")
    mes_candidatures = (
        Candidature.objects.filter(id_etudiant=etudiant)
        .select_related("id_projet")
        .order_by("-date_candidature")
    )
    mes_accompagnements = (
        Accompagnement.objects.filter(
            id_demande_accompagnement__id_etudiant=etudiant,
        )
        .select_related(
            "id_demande_accompagnement__id_profil_accompagnement__id_etudiant"
        )
        .order_by("-date_creation")
    )
    accompagnements_proposes = (
        Accompagnement.objects.filter(
            id_demande_accompagnement__id_profil_accompagnement__id_etudiant=etudiant,
        )
        .select_related(
            "id_demande_accompagnement__id_etudiant",
            "id_demande_accompagnement__id_profil_accompagnement",
        )
        .order_by("-date_creation")
    )
    notifications_recentes = Notification.objects.filter(
        id_etudiant=etudiant,
    ).order_by("-date_creation")[:5]
    participations_conversations = ParticipationConversation.objects.filter(
        id_etudiant=etudiant,
        statut_participation="ACTIF",
    )

    messages_recents = (
        Message.objects.filter(
            id_conversation__in=participations_conversations.values("id_conversation"),
        )
        .exclude(statut_message="SUPPRIME")
        .select_related("id_etudiant", "id_conversation")
        .order_by("-date_envoi")[:5]
    )

    recommandations = recommander_etudiants(etudiant)
    recommandations_projets = recommander_projets(etudiant)

    photo_profil_url = None

    if etudiant.afficher_photo_profil and etudiant.photo_profil:
        photo_profil_url = default_storage.url(etudiant.photo_profil)
    return render(
        request,
        "core/dashboard.html",
        {
            "etudiant": etudiant,
            "projets_crees": projets_crees,
            "projets_rejoints": projets_rejoints,
            "mes_candidatures": mes_candidatures,
            "mes_accompagnements": mes_accompagnements,
            "accompagnements_proposes": accompagnements_proposes,
            "notifications_recentes": notifications_recentes,
            "messages_recents": messages_recents,
            "recommandations": recommandations,
            "recommandations_projets": recommandations_projets,
            "photo_profil_url": photo_profil_url,
        },
    )


@login_required
def mes_notifications(request):

    try:
        etudiant = request.user.etudiant
    except Exception:
        return redirect("accueil")

    notifications = Notification.objects.filter(id_etudiant=etudiant).order_by(
        "-date_creation"
    )

    return render(
        request,
        "core/mes_notifications.html",
        {
            "notifications": notifications,
        },
    )


@login_required
def marquer_notification_lue(request, id_notification):

    if request.method != "POST":
        return redirect("mes_notifications")

    try:
        etudiant = request.user.etudiant
    except Exception:
        return redirect("accueil")

    notification = get_object_or_404(
        Notification, id_notification=id_notification, id_etudiant=etudiant
    )

    if notification.date_lecture is None:
        notification.date_lecture = timezone.now()
        notification.save(update_fields=["date_lecture"])

    return redirect("mes_notifications")


@login_required
def ajouter_favori_etudiant(request, id_etudiant):
    if request.method != "POST":
        return redirect("accueil")

    try:
        etudiant_connecte = request.user.etudiant
    except Exception:
        messages.error(request, "Cette action est réservée aux étudiants.")
        return redirect("accueil")

    etudiant_cible = get_object_or_404(
        Etudiant,
        id_etudiant=id_etudiant,
        statut_compte="ACTIF",
    )

    if etudiant_connecte == etudiant_cible:
        messages.error(request, "Vous ne pouvez pas vous ajouter à vos favoris.")
        return redirect("mon_profil")

    FavoriEtudiant.objects.get_or_create(
        id_etudiant_auteur=etudiant_connecte,
        id_etudiant_cible=etudiant_cible,
        defaults={"date_ajout": timezone.now()},
    )

    messages.success(request, "Cet étudiant a été ajouté à vos favoris.")

    return redirect("profil_etudiant", id_etudiant=id_etudiant)


@login_required
def mes_favoris_etudiants(request):
    try:
        etudiant = request.user.etudiant
    except Etudiant.DoesNotExist:
        messages.error(request, "Cette page est réservée aux étudiants.")
        return redirect("accueil")

    favoris = (
        FavoriEtudiant.objects.filter(id_etudiant_auteur=etudiant)
        .select_related(
            "id_etudiant_cible",
            "id_etudiant_cible__id_programme",
            "id_etudiant_cible__id_niveau",
        )
        .order_by("-date_ajout")
    )

    return render(
        request,
        "core/mes_favoris_etudiants.html",
        {"favoris": favoris},
    )


@login_required
def retirer_favori_etudiant(request, id_etudiant):
    if request.method != "POST":
        return redirect("mes_favoris_etudiants")

    try:
        etudiant = request.user.etudiant
    except Etudiant.DoesNotExist:
        messages.error(request, "Cette action est réservée aux étudiants.")
        return redirect("accueil")

    favori = get_object_or_404(
        FavoriEtudiant,
        id_etudiant_auteur=etudiant,
        id_etudiant_cible_id=id_etudiant,
    )

    favori.delete()

    messages.success(request, "Cet étudiant a été retiré de tes favoris.")

    return redirect("mes_favoris_etudiants")


@login_required
def ajouter_favori_projet(request, id_projet):
    if request.method != "POST":
        return redirect("accueil")

    try:
        etudiant = request.user.etudiant
    except Etudiant.DoesNotExist:
        messages.error(request, "Cette action est réservée aux étudiants.")
        return redirect("accueil")

    projet = get_object_or_404(
        Projet,
        id_projet=id_projet,
        statut__in=["RECRUTEMENT", "EN_COURS"],
    )

    FavoriProjet.objects.get_or_create(
        id_etudiant=etudiant,
        id_projet=projet,
        defaults={"date_ajout": timezone.now()},
    )

    messages.success(request, "Le projet a été ajouté à tes favoris.")

    return redirect("liste_projets")


@login_required
def mes_favoris_projets(request):
    try:
        etudiant = request.user.etudiant
    except Etudiant.DoesNotExist:
        messages.error(request, "Cette page est réservée aux étudiants.")
        return redirect("accueil")

    favoris = (
        FavoriProjet.objects.filter(id_etudiant=etudiant)
        .select_related(
            "id_projet",
            "id_projet__id_etudiant",
        )
        .order_by("-date_ajout")
    )

    return render(
        request,
        "core/mes_favoris_projets.html",
        {"favoris": favoris},
    )


@login_required
def retirer_favori_projet(request, id_favori_projet):
    if request.method != "POST":
        return redirect("mes_favoris_projets")

    try:
        etudiant = request.user.etudiant
    except Etudiant.DoesNotExist:
        messages.error(request, "Cette action est réservée aux étudiants.")
        return redirect("accueil")

    favori = get_object_or_404(
        FavoriProjet,
        id_favori_projet=id_favori_projet,
        id_etudiant=etudiant,
    )

    favori.delete()

    messages.success(request, "Le projet a été retiré de tes favoris.")
    return redirect("mes_favoris_projets")
