import logging
from django.core.mail import mail_admins
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.shortcuts import render
from django.conf import settings
from django.core.files.storage import FileSystemStorage
from .models import (
    Utilisateur,
    Programme,
    Niveau,
    Etudiant,
    Administrateur,
    DemandeInscription,
    Examen,
    DemandeModificationMatricule,
    VerificationMatricule,
    CreneauDisponibilite,
    CentreInteret,
    Competence,
    AvoirInteret,
    Maitriser,
    Rechercher,
)
from .services import envoyer_email_decision_inscription
from django.db import transaction
from django.utils import timezone
from django.contrib import messages
from django import forms


logger = logging.getLogger(__name__)


def envoyer_email_decision_securise(demande_id):
    try:
        demande = DemandeInscription.objects.select_related(
            "id_etudiant__id_utilisateur"
        ).get(pk=demande_id)

        envoyer_email_decision_inscription(demande)

    except Exception:
        logger.exception(
            "Erreur lors de l'envoi de l'e-mail pour la demande %s",
            demande_id,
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
        ("Informations du compte", {"fields": ("type_compte",)}),
        (
            "Permissions",
            {
                "fields": (
                    "is_active",
                    "is_staff",
                    "is_superuser",
                    "groups",
                    "user_permissions",
                )
            },
        ),
        ("Dates importantes", {"fields": ("last_login",)}),
    )

    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": (
                    "email",
                    "type_compte",
                    "password1",
                    "password2",
                    "is_staff",
                    "is_superuser",
                ),
            },
        ),
    )


admin.site.register(Programme)
admin.site.register(Niveau)
admin.site.register(Etudiant)
admin.site.register(Administrateur)


@admin.register(DemandeInscription)
class DemandeInscriptionAdmin(admin.ModelAdmin):

    list_display = (
        "id_demande",
        "id_etudiant",
        "statut_demande",
        "date_demande",
        "date_decision",
    )

    list_filter = (
        "statut_demande",
        "date_demande",
    )

    search_fields = (
        "id_etudiant__nom",
        "id_etudiant__prenom",
        "id_etudiant__matricule",
        "id_etudiant__id_utilisateur__email",
    )

    ordering = ("-date_demande",)

    readonly_fields = (
        "date_demande",
        "photo_carte_etudiant",
    )

    actions = [
        "accepter_demandes",
        "refuser_demandes",
    ]

    def supprimer_photo_apres_decision(self, demande):
        chemin_photo = demande.photo_carte_etudiant

        if not chemin_photo:
            return

        stockage_prive = FileSystemStorage(location=settings.PRIVATE_MEDIA_ROOT)

        def supprimer_fichier():
            if stockage_prive.exists(chemin_photo):
                stockage_prive.delete(chemin_photo)

        transaction.on_commit(supprimer_fichier)

    @admin.action(description="Accepter les demandes sélectionnées")
    def accepter_demandes(self, request, queryset):
        administrateur = Administrateur.objects.filter(
            id_utilisateur=request.user
        ).first()

        if administrateur is None:
            self.message_user(
                request,
                "Aucun profil administrateur associé à ce compte.",
                level=messages.ERROR,
            )
            return

        nombre_acceptees = 0

        for demande in queryset:
            if demande.statut_demande != "EN_ATTENTE":
                continue

            with transaction.atomic():
                etudiant = Etudiant.objects.select_for_update().get(
                    pk=demande.id_etudiant.pk
                )

                utilisateur = Utilisateur.objects.select_for_update().get(
                    pk=etudiant.id_utilisateur.pk
                )

                demande.statut_demande = "ACCEPTEE"
                demande.date_decision = timezone.now()
                demande.save()

                etudiant.statut_compte = "ACTIF"
                etudiant.save()

                utilisateur.is_active = True
                utilisateur.save()

                Examen.objects.create(
                    date_examen=timezone.now(),
                    decision="ACCEPTEE",
                    motif=None,
                    id_demande=demande,
                    id_admin=administrateur,
                )

                self.supprimer_photo_apres_decision(demande)
                transaction.on_commit(
                    lambda demande_id=demande.pk: envoyer_email_decision_securise(
                        demande_id
                    )
                )

            nombre_acceptees += 1

        self.message_user(
            request,
            f"{nombre_acceptees} demande(s) acceptée(s).",
            level=messages.SUCCESS,
        )

    @admin.action(description="Refuser les demandes sélectionnées")
    def refuser_demandes(self, request, queryset):

        if "apply" not in request.POST:
            form = RefusDemandeForm()
        else:
            form = RefusDemandeForm(request.POST)

            if form.is_valid():
                motif = form.cleaned_data["motif"].strip()

                if not motif:
                    form.add_error("motif", "Le motif est obligatoire.")
                else:
                    administrateur = Administrateur.objects.filter(
                        id_utilisateur=request.user
                    ).first()

                    if administrateur is None:
                        self.message_user(
                            request,
                            "Aucun profil administrateur associé à ce compte.",
                            level=messages.ERROR,
                        )
                        return None

                    ids_demandes = request.POST.getlist("_selected_action")

                    demandes_en_attente = DemandeInscription.objects.filter(
                        pk__in=ids_demandes,
                        statut_demande="EN_ATTENTE",
                    )

                    nombre_refusees = 0

                    with transaction.atomic():
                        for demande in demandes_en_attente.select_for_update():
                            maintenant = timezone.now()

                            demande.statut_demande = "REFUSEE"
                            demande.date_decision = maintenant
                            demande.motif_rejet = motif
                            demande.save()

                            Examen.objects.create(
                                date_examen=maintenant,
                                decision="REFUSEE",
                                motif=motif,
                                id_demande=demande,
                                id_admin=administrateur,
                            )

                            self.supprimer_photo_apres_decision(demande)
                            transaction.on_commit(
                                lambda demande_id=demande.pk: envoyer_email_decision_securise(
                                    demande_id
                                )
                            )

                            nombre_refusees += 1

                    self.message_user(
                        request,
                        f"{nombre_refusees} demande(s) refusée(s).",
                        level=messages.SUCCESS,
                    )
                    return None

        return render(
            request,
            "admin/accounts/demande/refuser.html",
            {
                "demandes": queryset,
                "form": form,
                "title": "Refuser les demandes d'inscription",
                "opts": self.model._meta,
            },
        )


admin.site.register(Examen)
admin.site.register(DemandeModificationMatricule)
admin.site.register(VerificationMatricule)
admin.site.register(CreneauDisponibilite)
admin.site.register(CentreInteret)
admin.site.register(Competence)


class RefusDemandeForm(forms.Form):
    motif = forms.CharField(
        label="Motif du refus",
        widget=forms.Textarea(
            attrs={
                "rows": 4,
                "placeholder": "Expliquez pourquoi cette demande est refusée...",
            }
        ),
        required=True,
    )
