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

class DecisionModerationInline(admin.TabularInline):
    model = DecisionModeration
    extra = 1
    fields = (
        "type_decision",
        "motif_decision",
        "date_decision",
        "date_fin",
        "id_admin",
    )
@admin.register(Signalement)
class SignalementAdmin(admin.ModelAdmin):
    list_display = (
        "id_signalement",
        "motif",
        "statut_traitement",
        "date_signalement",
        "id_etudiant_auteur",
        "id_admin",
    )

    inlines = [DecisionModerationInline]
    list_editable = ("statut_traitement",)
    list_filter = ("statut_traitement", "date_signalement")
    search_fields = ("motif", "description")
    ordering = ("-date_signalement",)


@admin.register(DecisionModeration)
class DecisionModerationAdmin(admin.ModelAdmin):
    list_display = (
        "id_decision",
        "type_decision",
        "id_signalement",
        "id_admin",
        "date_decision",
        "date_fin",
    )

    list_filter = ("type_decision", "date_decision")
    search_fields = ("motif_decision",)
    ordering = ("-date_decision",)
