from django.contrib import admin
from .models import (
    FavoriEtudiant,
    FavoriProjet,
    Notification,
    Signalement,
    DecisionModeration,
)

admin.site.register(FavoriEtudiant)
admin.site.register(FavoriProjet)
admin.site.register(Notification)
admin.site.register(Signalement)
admin.site.register(DecisionModeration)