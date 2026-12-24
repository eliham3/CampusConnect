
from django.core.mail import send_mail
from django.conf import settings


def envoyer_email_decision_inscription(demande):
    """
    Envoie un e-mail à l'étudiant après la décision
    de l'administrateur concernant son inscription.
    """

    etudiant = demande.id_etudiant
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
            f"Motif : {demande.motif_rejet}\n\n"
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
