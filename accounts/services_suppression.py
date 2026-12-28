
import uuid

from django.db import transaction
from django.utils import timezone

from accounts.models import (
    Etudiant,
    Utilisateur,
    CreneauDisponibilite,
    AvoirInteret,
    Maitriser,
    Rechercher,
    DemandeInscription,
    DemandeModificationMatricule,
)
from projects.models import Projet, Participer, Candidature, TransfertResponsabilite
from mentoring.models import ProfilAccompagnement, DemandeAccompagnement, Accompagnement
from messaging.models import Message, ParticipationConversation
from core.models import (
    Notification,
    FavoriEtudiant,
    FavoriProjet,
    Signalement,
)


@transaction.atomic
def anonymiser_etudiant(etudiant_id):
    """
    Anonymise un étudiant en conservant les historiques utiles
    aux autres membres de CampusConnect.
    """

    etudiant = (
        Etudiant.objects.select_for_update()
        .get(pk=etudiant_id)
    )

    utilisateur = (
        Utilisateur.objects.select_for_update()
        .get(pk=etudiant.id_utilisateur_id)
    )

    # Une demande de suppression déjà traitée ne doit pas régénérer
    # l'identifiant anonyme ni répéter les opérations.
    if utilisateur.desactive_par_etudiant:
        return etudiant

    maintenant = timezone.now()
    suffixe = f"{etudiant.pk}-{uuid.uuid4().hex[:12]}"

    # 1. Transférer la responsabilité des projets.
    projets = Projet.objects.select_for_update().filter(
        id_etudiant=etudiant
    )

    for projet in projets:
        successeur = (
            Participer.objects.filter(
                id_equipe_id=projet.id_equipe_id,
                statut_participation="ACTIF",
            )
            .exclude(id_etudiant=etudiant)
            .order_by("date_adhesion", "id_etudiant_id")
            .first()
        )

        if successeur:
            Participer.objects.filter(
                id_equipe_id=projet.id_equipe_id,
                id_etudiant_id=successeur.id_etudiant_id,
            ).update(role_membre="RESPONSABLE")

            projet.id_etudiant_id = successeur.id_etudiant_id
        else:
            projet.id_etudiant = None
            projet.statut = "EN_ATTENTE_ADMIN"

        projet.save(update_fields=["id_etudiant", "statut"])

    # 2. Marquer les participations aux équipes comme terminées.
    Participer.objects.filter(
        id_etudiant=etudiant,
        statut_participation="ACTIF",
    ).update(statut_participation="QUITTE")

    # 3. Désactiver les participations aux conversations.
    ParticipationConversation.objects.filter(
        id_etudiant=etudiant,
        statut_participation="ACTIF",
    ).update(
        statut_participation="INACTIF",
        date_depart=maintenant,
    )

    # 4. Conserver les messages, mais anonymiser leur auteur.
    Message.objects.filter(
        id_etudiant=etudiant
    ).update(id_etudiant=None)

    # 5. Clore les demandes d'accompagnement encore en attente,
    # qu'elles aient été émises par l'étudiant ou adressées à son profil.
    profils_ids = list(
        ProfilAccompagnement.objects.filter(
            id_etudiant=etudiant
        ).values_list("pk", flat=True)
    )

    demandes_emises = DemandeAccompagnement.objects.filter(
        id_etudiant=etudiant,
        statut_demande__in=["EN_ATTENTE", "EN_LISTE_ATTENTE"],
    )
    demandes_emises.update(
        statut_demande="ANNULEE",
        objectifs="Demande anonymisée à la clôture du compte.",
    )
    DemandeAccompagnement.objects.filter(
        id_etudiant=etudiant
    ).update(
        id_etudiant=None,
        objectifs="Demande anonymisée à la clôture du compte.",
    )

    demandes_vers_profils = DemandeAccompagnement.objects.filter(
        id_profil_accompagnement_id__in=profils_ids,
        statut_demande__in=["EN_ATTENTE", "EN_LISTE_ATTENTE"],
    )
    demandes_vers_profils.update(
        statut_demande="ANNULEE",
        objectifs="Demande clôturée car le profil d'accompagnement n'est plus disponible.",
    )

    # Les accompagnements en cours liés à ces profils ne doivent pas
    # rester présentés comme actifs après le départ du mentor/tuteur.
    Accompagnement.objects.filter(
        id_demande_accompagnement__id_profil_accompagnement_id__in=profils_ids,
        statut_accompagnement="EN_COURS",
    ).update(statut_accompagnement="ANNULE")

    ProfilAccompagnement.objects.filter(
        pk__in=profils_ids
    ).update(
        id_etudiant=None,
        statut_profil="EN_PAUSE",
        presentation="",
    )

    # 6. Supprimer les disponibilités et données personnelles
    # de compétences et centres d'intérêt.
    CreneauDisponibilite.objects.filter(
        id_etudiant=etudiant
    ).delete()

    AvoirInteret.objects.filter(
        id_etudiant=etudiant
    ).delete()

    Maitriser.objects.filter(
        id_etudiant=etudiant
    ).delete()

    Rechercher.objects.filter(
        id_etudiant=etudiant
    ).delete()

    # 7. Supprimer les favoris et notifications personnelles.
    Notification.objects.filter(
        id_etudiant=etudiant
    ).delete()

    FavoriEtudiant.objects.filter(
        id_etudiant_auteur=etudiant
    ).delete()

    FavoriEtudiant.objects.filter(
        id_etudiant_cible=etudiant
    ).delete()

    FavoriProjet.objects.filter(
        id_etudiant=etudiant
    ).delete()

    # 8. Anonymiser les signalements sans casser leur contrainte
    # imposant exactement une cible.
    Signalement.objects.filter(
        id_etudiant_auteur=etudiant
    ).update(id_etudiant_auteur=None)

    Signalement.objects.filter(
        id_etudiant_cible=etudiant
    ).update(
        id_etudiant_cible=None,
        cible_anonymisee=True,
    )

    # 9. Effacer les pièces justificatives et détacher les demandes.
    # Les fichiers privés sont supprimés après validation de la transaction.
    from accounts.services import supprimer_fichier_prive

    demandes_inscription = DemandeInscription.objects.filter(
        id_etudiant=etudiant
    )
    chemins_inscription = list(
        demandes_inscription.exclude(photo_carte_etudiant="")
        .values_list("photo_carte_etudiant", flat=True)
    )
    demandes_inscription.update(
        photo_carte_etudiant="",
        id_etudiant=None,
        etudiant_en_attente=None,
    )

    demandes_matricule = DemandeModificationMatricule.objects.filter(
        id_etudiant=etudiant
    )
    chemins_matricule = list(
        demandes_matricule.exclude(photo_nouvelle_carte="")
        .values_list("photo_nouvelle_carte", flat=True)
    )
    demandes_matricule.filter(statut_demande="EN_ATTENTE").update(
        statut_demande="REFUSEE",
    )
    demandes_matricule.update(
        photo_nouvelle_carte="",
        id_etudiant=None,
        etudiant_avec_demande_en_attente=None,
        matricule_en_attente=None,
    )

    for chemin in chemins_inscription + chemins_matricule:
        transaction.on_commit(
            lambda chemin=chemin: supprimer_fichier_prive(chemin)
        )

    # 10. Conserver les candidatures et transferts pour l'historique,
    # sans conserver de lien vers l'identité anonymisée.
    Candidature.objects.filter(id_etudiant=etudiant).update(
        id_etudiant=None,
        motivation="Candidature anonymisée à la clôture du compte.",
    )
    TransfertResponsabilite.objects.filter(
        responsable_actuel=etudiant
    ).update(responsable_actuel=None)
    TransfertResponsabilite.objects.filter(
        successeur=etudiant,
        statut="EN_ATTENTE",
    ).update(successeur=None, statut="REFUSE")
    TransfertResponsabilite.objects.filter(
        successeur=etudiant
    ).update(successeur=None)

    # 11. Anonymiser le profil étudiant.
    etudiant.nom = "Ancien membre"
    etudiant.prenom = "Ancien membre"
    etudiant.matricule = f"ANON-{suffixe}"
    etudiant.photo_profil = ""
    etudiant.afficher_photo_profil = False
    etudiant.afficher_centres_interet = False
    etudiant.afficher_disponibilites = False
    etudiant.afficher_competences_recherchees = False
    etudiant.statut_compte = "SUSPENDU"

    etudiant.save()

    # 12. Désactiver et anonymiser le compte utilisateur.
    utilisateur.email = (
        f"ancien-membre-{suffixe}@anonymise.invalid"
    )
    utilisateur.is_active = False
    utilisateur.desactive_par_etudiant = True
    utilisateur.date_notification_inactivite = None
    utilisateur.date_limite_confirmation_inactivite = None
    utilisateur.set_unusable_password()

    utilisateur.save(update_fields=[
        "email",
        "is_active",
        "desactive_par_etudiant",
        "date_notification_inactivite",
        "date_limite_confirmation_inactivite",
        "password",
    ])

    return etudiant
