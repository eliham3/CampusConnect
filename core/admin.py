from django.contrib import admin, messages
from django.utils import timezone

from accounts.models import Administrateur

from .models import (
    FavoriEtudiant,
    FavoriProjet,
    Notification,
    Signalement,
    DecisionModeration,
)


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = (
        "id_notification",
        "type_notification",
        "id_etudiant",
        "date_creation",
        "date_lecture",
    )
    list_filter = ("type_notification", "date_creation", "date_lecture")
    search_fields = (
        "contenu",
        "id_etudiant__nom",
        "id_etudiant__prenom",
        "id_etudiant__matricule",
        "id_etudiant__id_utilisateur__email",
    )
    ordering = ("-date_creation",)
    readonly_fields = ("date_creation", "date_lecture")


@admin.register(FavoriEtudiant)
class FavoriEtudiantAdmin(admin.ModelAdmin):
    list_display = ("id_favori_etudiant", "id_etudiant_auteur", "id_etudiant_cible", "date_ajout")
    search_fields = ("id_etudiant_auteur__nom", "id_etudiant_auteur__prenom", "id_etudiant_cible__nom", "id_etudiant_cible__prenom")


@admin.register(FavoriProjet)
class FavoriProjetAdmin(admin.ModelAdmin):
    list_display = ("id_favori_projet", "id_etudiant", "id_projet", "date_ajout")
    search_fields = ("id_etudiant__nom", "id_etudiant__prenom", "id_projet__titre")


class DecisionModerationInline(admin.TabularInline):
    model = DecisionModeration
    extra = 0
    fields = (
        "type_decision",
        "motif_decision",
        "date_decision",
        "date_fin",
        "id_admin",
    )
    ordering = ("-date_decision",)


@admin.action(description="Prendre en charge les signalements sélectionnés")
def prendre_en_charge(modeladmin, request, queryset):
    administrateur = Administrateur.objects.filter(
        id_utilisateur=request.user,
    ).first()
    if administrateur is None:
        modeladmin.message_user(
            request,
            "Aucun profil administrateur n'est associé à ce compte.",
            level=messages.ERROR,
        )
        return

    nombre = queryset.exclude(statut_traitement="TRAITE").update(
        statut_traitement="EN_COURS",
        date_traitement=None,
        id_admin=administrateur,
    )
    modeladmin.message_user(
        request,
        f"{nombre} signalement(s) passé(s) en cours de traitement.",
        level=messages.SUCCESS,
    )


@admin.action(description="Marquer les signalements sélectionnés comme traités")
def marquer_traites(modeladmin, request, queryset):
    administrateur = Administrateur.objects.filter(
        id_utilisateur=request.user,
    ).first()
    if administrateur is None:
        modeladmin.message_user(
            request,
            "Aucun profil administrateur n'est associé à ce compte.",
            level=messages.ERROR,
        )
        return

    nombre = queryset.exclude(statut_traitement="TRAITE").update(
        statut_traitement="TRAITE",
        date_traitement=timezone.now(),
        id_admin=administrateur,
    )
    modeladmin.message_user(
        request,
        f"{nombre} signalement(s) marqué(s) comme traité(s). Ajoute une décision de modération pour conserver le détail de la mesure.",
        level=messages.SUCCESS,
    )


@admin.register(Signalement)
class SignalementAdmin(admin.ModelAdmin):
    list_display = (
        "id_signalement",
        "motif",
        "statut_traitement",
        "date_signalement",
        "date_traitement",
        "id_etudiant_auteur",
        "cible_resume",
        "id_admin",
    )
    list_filter = ("statut_traitement", "motif", "date_signalement")
    search_fields = (
        "motif",
        "description",
        "id_etudiant_auteur__nom",
        "id_etudiant_auteur__prenom",
        "id_etudiant_cible__nom",
        "id_etudiant_cible__prenom",
        "id_message_cible__contenu",
        "id_projet_cible__titre",
    )
    readonly_fields = ("date_signalement",)
    ordering = ("statut_traitement", "-date_signalement")
    inlines = (DecisionModerationInline,)
    actions = (prendre_en_charge, marquer_traites)

    @admin.display(description="Cible")
    def cible_resume(self, obj):
        if obj.id_etudiant_cible_id:
            return f"Étudiant : {obj.id_etudiant_cible}"
        if obj.id_message_cible_id:
            return f"Message #{obj.id_message_cible_id}"
        if obj.id_conversation_cible_id:
            return f"Conversation #{obj.id_conversation_cible_id}"
        if obj.id_projet_cible_id:
            return f"Projet : {obj.id_projet_cible}"
        if obj.cible_anonymisee:
            return "Cible anonymisée"
        return "Cible non définie"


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
    search_fields = ("motif_decision", "id_signalement__motif", "id_admin__nom", "id_admin__prenom")
    ordering = ("-date_decision",)
