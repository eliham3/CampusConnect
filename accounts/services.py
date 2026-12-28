from django.conf import settings
from django.core import signing
from django.core.mail import send_mail
from django.core.files.storage import FileSystemStorage
from django.core.exceptions import ObjectDoesNotExist


# ==========================================================
# 1. E-MAIL : DÉCISION D'INSCRIPTION
# ==========================================================

def envoyer_email_decision_inscription(demande):
    """
    Envoie un e-mail après la décision concernant l'inscription.
    """

    etudiant = demande.id_etudiant

    if etudiant is None:
        return False

    utilisateur = etudiant.id_utilisateur

    if demande.statut_demande == "ACCEPTEE":
        sujet = "CampusConnect - Inscription acceptée"

        message = (
            f"Bonjour {etudiant.prenom} {etudiant.nom},\n\n"
            "Bonne nouvelle ! Votre demande d'inscription "
            "sur CampusConnect a été acceptée.\n\n"
            "Votre compte est désormais activé. "
            "Vous pouvez vous connecter à la plateforme.\n\n"
            "Bienvenue sur CampusConnect !"
        )

    elif demande.statut_demande == "REFUSEE":
        sujet = "CampusConnect - Inscription refusée"

        message = (
            f"Bonjour {etudiant.prenom} {etudiant.nom},\n\n"
            "Après vérification, votre demande d'inscription "
            "sur CampusConnect n'a malheureusement pas été acceptée.\n\n"
            f"Motif : {demande.motif_rejet or 'Non précisé'}\n\n"
            "Pour toute question, vous pouvez contacter "
            "l'assistance CampusConnect."
        )

    else:
        return False

    return send_mail(
        subject=sujet,
        message=message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[utilisateur.email],
        fail_silently=False,
    )


# ==========================================================
# 2. E-MAIL : DÉCISION DE MODIFICATION DU MATRICULE
# ==========================================================

def envoyer_email_decision_matricule(demande, motif=None):
    """
    Envoie un e-mail après la décision concernant
    une demande de modification de matricule.
    """

    etudiant = demande.id_etudiant

    if etudiant is None:
        return False

    utilisateur = etudiant.id_utilisateur

    if demande.statut_demande == "ACCEPTEE":
        sujet = "CampusConnect - Matricule modifié"

        message = (
            f"Bonjour {etudiant.prenom} {etudiant.nom},\n\n"
            "Votre demande de modification de matricule "
            "a été acceptée.\n\n"
            f"Votre nouveau matricule est : {demande.nouveau_matricule}\n\n"
            "Vous pouvez désormais utiliser ce matricule "
            "sur CampusConnect."
        )

    elif demande.statut_demande == "REFUSEE":
        sujet = "CampusConnect - Modification de matricule refusée"

        message = (
            f"Bonjour {etudiant.prenom} {etudiant.nom},\n\n"
            "Après vérification, votre demande de modification "
            "de matricule n'a pas été acceptée.\n\n"
            f"Motif du refus : {motif or 'Non précisé'}\n\n"
            "Votre matricule actuel reste inchangé.\n\n"
            "Pour toute question, contactez l'assistance CampusConnect."
        )

    else:
        return False

    return send_mail(
        subject=sujet,
        message=message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[utilisateur.email],
        fail_silently=False,
    )


# ==========================================================
# 3. E-MAIL : CONFIRMATION D'ACTIVITÉ
# ==========================================================

def envoyer_email_confirmation_activite(utilisateur, lien_confirmation):
    """
    Demande à l'étudiant de confirmer qu'il utilise toujours
    son compte CampusConnect.
    """

    try:
        etudiant = utilisateur.etudiant
    except ObjectDoesNotExist:
        return False

    sujet = "CampusConnect - Confirmation de votre activité"

    message = (
        f"Bonjour {etudiant.prenom} {etudiant.nom},\n\n"
        "Nous avons constaté que vous n'avez pas utilisé "
        "votre compte CampusConnect depuis 12 mois.\n\n"
        "Pour conserver votre compte actif, veuillez confirmer "
        "que vous utilisez toujours la plateforme en cliquant "
        "sur le lien suivant :\n\n"
        f"{lien_confirmation}\n\n"
        "Vous disposez de 30 jours pour confirmer votre activité.\n\n"
        "Sans confirmation dans ce délai, votre compte sera "
        "automatiquement désactivé.\n\n"
        "Si vous avez déjà confirmé votre activité, "
        "vous pouvez ignorer ce message.\n\n"
        "L'équipe CampusConnect"
    )

    return send_mail(
        subject=sujet,
        message=message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[utilisateur.email],
        fail_silently=False,
    )


# ==========================================================
# 4. JETON : CONFIRMATION D'ACTIVITÉ
# ==========================================================

def generer_jeton_confirmation_activite(utilisateur):
    """
    Génère un jeton signé pour confirmer l'activité du compte.
    """

    if not utilisateur.date_notification_inactivite:
        raise ValueError(
            "Aucune notification d'inactivité n'est enregistrée."
        )

    donnees = {
        "utilisateur_id": utilisateur.pk,
        "date_notification": int(
            utilisateur.date_notification_inactivite.timestamp()
        ),
    }

    return signing.dumps(
        donnees,
        salt="campusconnect.confirmation_activite",
    )




# ==========================================================
# 6. RÉACTIVATION APRÈS INACTIVITÉ
# ==========================================================

def generer_jeton_reactivation_inactivite(utilisateur):
    """Génère un jeton signé lié au compte et à sa notification d'inactivité."""
    if not utilisateur.date_notification_inactivite:
        raise ValueError("Aucune désactivation pour inactivité n'est enregistrée.")

    return signing.dumps(
        {
            "utilisateur_id": utilisateur.pk,
            "date_notification": int(utilisateur.date_notification_inactivite.timestamp()),
        },
        salt="campusconnect.reactivation_inactivite",
    )


def envoyer_email_reactivation_inactivite(utilisateur, lien_confirmation):
    """Envoie le lien de réactivation à l'adresse enregistrée du compte."""
    try:
        etudiant = utilisateur.etudiant
    except ObjectDoesNotExist:
        return False

    return send_mail(
        subject="CampusConnect - Réactivation de votre compte",
        message=(
            f"Bonjour {etudiant.prenom} {etudiant.nom},\n\n"
            "Votre compte a été désactivé à la suite d'une longue période d'inactivité.\n\n"
            "Pour demander sa réactivation, confirmez votre adresse e-mail en ouvrant ce lien :\n\n"
            f"{lien_confirmation}\n\n"
            "Ce lien est valable pendant 7 jours. Si vous n'êtes pas à l'origine de cette demande, ignorez ce message.\n\n"
            "L'équipe CampusConnect"
        ),
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[utilisateur.email],
        fail_silently=False,
    )


# ==========================================================
# 5. SUPPRESSION DES PHOTOS DE CARTES ÉTUDIANTES
# ==========================================================

def supprimer_fichier_prive(chemin):
    """
    Supprime un fichier enregistré dans le stockage privé.
    """

    if not chemin:
        return False

    stockage_prive = FileSystemStorage(
        location=settings.PRIVATE_MEDIA_ROOT
    )

    if stockage_prive.exists(chemin):
        stockage_prive.delete(chemin)
        return True

    return False


def supprimer_photo_demande_inscription(demande):
    """
    Supprime la photo après acceptation ou refus.
    """

    if demande.statut_demande not in ["ACCEPTEE", "REFUSEE"]:
        return False

    chemin = demande.photo_carte_etudiant

    if not chemin:
        return False

    demande.photo_carte_etudiant = ""
    demande.save(update_fields=["photo_carte_etudiant"])

    from django.db import transaction

    transaction.on_commit(
        lambda: supprimer_fichier_prive(chemin)
    )

    return True


def supprimer_photo_demande_matricule(demande):
    """
    Supprime la nouvelle photo après acceptation ou refus.
    """

    if demande.statut_demande not in ["ACCEPTEE", "REFUSEE"]:
        return False

    chemin = demande.photo_nouvelle_carte

    if not chemin:
        return False

    demande.photo_nouvelle_carte = ""
    demande.save(update_fields=["photo_nouvelle_carte"])

    from django.db import transaction

    transaction.on_commit(
        lambda: supprimer_fichier_prive(chemin)
    )

    return True