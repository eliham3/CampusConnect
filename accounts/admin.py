
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import (Utilisateur, Programme, 
    Niveau, Etudiant, Administrateur, 
    DemandeInscription, Examen, DemandeModificationMatricule,
    VerificationMatricule, CreneauDisponibilite, CentreInteret,
    Competence, AvoirInteret, Maitriser, Rechercher,
)


@admin.register(Utilisateur)
class UtilisateurAdmin(UserAdmin):
    ordering = ("email",)

    list_display = (
        "email",
        "type_compte",
        "is_staff",
        "is_active",
    )

    search_fields = ("email",)

    fieldsets = (
        (None, {"fields": ("email", "password")}),
        ("Informations du compte", {
            "fields": ("type_compte",)
        }),
        ("Permissions", {
            "fields": (
                "is_active",
                "is_staff",
                "is_superuser",
                "groups",
                "user_permissions",
            )
        }),
        ("Dates importantes", {
            "fields": ("last_login",)
        }),
    )

    add_fieldsets = (
        (None, {
            "classes": ("wide",),
            "fields": (
                "email",
                "type_compte",
                "password1",
                "password2",
                "is_staff",
                "is_superuser",
            ),
        }),
    )
admin.site.register(Programme)
admin.site.register(Niveau)
admin.site.register(Etudiant)
admin.site.register(Administrateur)
admin.site.register(DemandeInscription) 
admin.site.register(Examen)
admin.site.register(DemandeModificationMatricule)
admin.site.register(VerificationMatricule)
admin.site.register(CreneauDisponibilite)
admin.site.register(CentreInteret)
admin.site.register(Competence)
admin.site.register(AvoirInteret)
admin.site.register(Maitriser)
admin.site.register(Rechercher)