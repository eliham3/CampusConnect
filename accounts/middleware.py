
from django.utils import timezone


class MiseAJourActiviteMiddleware:
    """
    Met à jour la date de dernière activité
    de l'utilisateur connecté.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        utilisateur = request.user

        if utilisateur.is_authenticated:
            if utilisateur.type_compte == "ETUDIANT":
                utilisateur.date_derniere_activite = timezone.now()
                utilisateur.save(
                    update_fields=["date_derniere_activite"]
                )

        response = self.get_response(request)
        return response
