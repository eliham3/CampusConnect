from core.models import Notification


def notifications_non_lues(request):
    if request.user.is_authenticated and hasattr(request.user, "etudiant"):
        nombre = Notification.objects.filter(
            id_etudiant=request.user.etudiant, date_lecture__isnull=True
        ).count()
    else:
        nombre = 0

    return {"nombre_notifications_non_lues": nombre}
