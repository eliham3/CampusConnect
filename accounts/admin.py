import logging
import mimetypes
from django.core.mail import mail_admins
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.http import FileResponse, Http404
from django.shortcuts import render, get_object_or_404
from django.conf import settings
from django.core.files.storage import FileSystemStorage
from django.urls import path, reverse
from django.utils.html import format_html
from .models import (
    Utilisateur,
    StructureUniversitaire,
    Filiere,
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
from .services import envoyer_email_decision_inscription, envoyer_email_decision_matricule
from django.db import transaction
from django.utils import timezone
from django.contrib import messages
from django import forms
from .forms import UtilisateurCreationForm, UtilisateurChangeForm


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
def envoyer_email_matricule_securise(demande_id, motif=None):
    """
    Envoie l'e-mail de décision concernant un matricule.
    Les erreurs d'envoi sont enregistrées sans annuler la décision.
    """
    try:
        demande = (
            DemandeModificationMatricule.objects
            .select_related("id_etudiant__id_utilisateur")
            .get(pk=demande_id)
        )

        envoyer_email_decision_matricule(demande, motif)

    except Exception:
        logger.exception(
            "Erreur lors de l'envoi de l'e-mail de décision "
            "pour la demande de matricule %s.",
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
    add_form = UtilisateurCreationForm
    form = UtilisateurChangeForm


@admin.register(StructureUniversitaire)
class StructureUniversitaireAdmin(admin.ModelAdmin):
    list_display = ("nom", "sigle")
    search_fields = ("nom", "sigle")
    ordering = ("nom",)


@admin.register(Filiere)
class FiliereAdmin(admin.ModelAdmin):
    list_display = ("nom", "structure")
    list_filter = ("structure",)
    search_fields = ("nom", "structure__nom", "structure__sigle")
    autocomplete_fields = ("structure",)
    ordering = ("structure__nom", "nom")


@admin.register(Programme)
class ProgrammeAdmin(admin.ModelAdmin):
    list_display = ("libelle_programme", "filiere")
    list_filter = ("filiere__structure", "filiere")
    search_fields = (
        "libelle_programme",
        "description",
        "filiere__nom",
        "filiere__structure__nom",
        "filiere__structure__sigle",
    )
    autocomplete_fields = ("filiere",)
    filter_horizontal = ("niveaux",)
    ordering = ("libelle_programme",)


@admin.register(Niveau)
class NiveauAdmin(admin.ModelAdmin):
    list_display = ("libelle_niveau",)
    search_fields = ("libelle_niveau",)
    ordering = ("libelle_niveau",)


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
        "lien_carte",
    )

    actions = [
        "accepter_demandes",
        "refuser_demandes",
    ]

    def get_urls(self):
        urls = super().get_urls()
        urls_personnalisees = [
            path(
                "<int:object_id>/consulter-carte/",
                self.admin_site.admin_view(self.consulter_carte),
                name="accounts_demandeinscription_consulter_carte",
            ),
        ]

        return urls_personnalisees + urls


    def consulter_carte(self, request, object_id):
        demande = get_object_or_404(DemandeInscription, pk=object_id)
        if not self.has_view_permission(request, demande):
            raise Http404
        # Vérifier que l'utilisateur possède un profil administrateur.
        administrateur = Administrateur.objects.filter(
            id_utilisateur=request.user
        ).first()

        if administrateur is None:
            raise Http404

        # Vérifier que la demande possède encore une photo.
        if not demande.photo_carte_etudiant:
            raise Http404("Aucune carte étudiante disponible.")

        stockage_prive = FileSystemStorage(
            location=settings.PRIVATE_MEDIA_ROOT
        )

        try:
            fichier = stockage_prive.open(
                demande.photo_carte_etudiant,
                "rb"
            )
        except (FileNotFoundError, OSError):
            raise Http404("Le fichier de la carte étudiante est introuvable.")

        type_contenu, _ = mimetypes.guess_type(
            demande.photo_carte_etudiant
        )

        return FileResponse(
            fichier,
            as_attachment=False,
            content_type=type_contenu or "application/octet-stream",
        )

    @admin.display(description="Carte étudiante")
    def lien_carte(self, obj):
        if not obj or not obj.photo_carte_etudiant:
            return "Aucune carte disponible"

        url = reverse(
            "admin:accounts_demandeinscription_consulter_carte",
            args=[obj.pk],
        )

        return format_html(
            '<a href="{}" target="_blank" rel="noopener noreferrer">'
            'Consulter la carte étudiante</a>',
            url,
        )

    def supprimer_photo_apres_decision(self, demande):
        chemin_photo = demande.photo_carte_etudiant

        if not chemin_photo:
            return

        stockage_prive = FileSystemStorage(
            location=settings.PRIVATE_MEDIA_ROOT
        )

        # Supprimer la référence de la photo dans la base de données.
        demande.photo_carte_etudiant = ""
        demande.save(update_fields=["photo_carte_etudiant"])

        # Supprimer physiquement le fichier après validation de la transaction.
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

        for demande_selectionnee in queryset:
            with transaction.atomic():
                demande = (
                    DemandeInscription.objects
                    .select_for_update()
                    .filter(pk=demande_selectionnee.pk)
                    .first()
                )

                if demande is None or demande.statut_demande != "EN_ATTENTE":
                    continue

                if not demande.id_etudiant_id:
                    logger.warning(
                        "Demande d'inscription %s sans étudiant associé.",
                        demande.pk,
                    )
                    continue

                etudiant = Etudiant.objects.select_for_update().get(
                    pk=demande.id_etudiant_id
                )

                utilisateur = Utilisateur.objects.select_for_update().get(
                    pk=etudiant.id_utilisateur_id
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
                    lambda demande_id=demande.pk:
                    envoyer_email_decision_securise(demande_id)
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

@admin.register(DemandeModificationMatricule)
class DemandeModificationMatriculeAdmin(admin.ModelAdmin):

    list_display = (
        "id_demande_modification",
        "id_etudiant",
        "nouveau_matricule",
        "statut_demande",
        "date_demande",
    )

    list_filter = (
        "statut_demande",
        "date_demande",
    )

    search_fields = (
        "id_etudiant__nom",
        "id_etudiant__prenom",
        "id_etudiant__matricule",
        "nouveau_matricule",
        "id_etudiant__id_utilisateur__email",
    )

    ordering = ("-date_demande",)

    readonly_fields = (
        "date_demande",
        "lien_nouvelle_carte",
    )

    actions = [
        "accepter_demandes_matricule",
        "refuser_demandes_matricule",
    ]

    def get_urls(self):
        urls = super().get_urls()

        urls_personnalisees = [
            path(
                "<int:object_id>/consulter-carte/",
                self.admin_site.admin_view(self.consulter_carte),
                name="accounts_demandemodificationmatricule_consulter_carte",
            ),
        ]

        return urls_personnalisees + urls

    def consulter_carte(self, request, object_id):
        demande = get_object_or_404(
            DemandeModificationMatricule,
            pk=object_id,
        )

        if not self.has_view_permission(request, demande):
            raise Http404

        administrateur = Administrateur.objects.filter(
            id_utilisateur=request.user
        ).first()

        if administrateur is None:
            raise Http404

        if not demande.photo_nouvelle_carte:
            raise Http404("Aucune nouvelle carte disponible.")

        stockage_prive = FileSystemStorage(
            location=settings.PRIVATE_MEDIA_ROOT
        )

        try:
            fichier = stockage_prive.open(
                demande.photo_nouvelle_carte,
                "rb",
            )
        except (FileNotFoundError, OSError):
            raise Http404("La nouvelle carte est introuvable.")

        type_contenu, _ = mimetypes.guess_type(
            demande.photo_nouvelle_carte
        )

        return FileResponse(
            fichier,
            as_attachment=False,
            content_type=type_contenu or "application/octet-stream",
        )

    @admin.display(description="Nouvelle carte étudiante")
    def lien_nouvelle_carte(self, obj):
        if not obj or not obj.photo_nouvelle_carte:
            return "Aucune carte disponible"

        url = reverse(
            "admin:accounts_demandemodificationmatricule_consulter_carte",
            args=[obj.pk],
        )

        return format_html(
            '<a href="{}" target="_blank" rel="noopener noreferrer">'
            'Consulter la nouvelle carte</a>',
            url,
        )

    def supprimer_photo_apres_decision(self, demande):
        chemin_photo = demande.photo_nouvelle_carte

        if not chemin_photo:
            return

        stockage_prive = FileSystemStorage(
            location=settings.PRIVATE_MEDIA_ROOT
        )

        demande.photo_nouvelle_carte = ""
        demande.save(update_fields=["photo_nouvelle_carte"])

        def supprimer_fichier():
            if stockage_prive.exists(chemin_photo):
                stockage_prive.delete(chemin_photo)

        transaction.on_commit(supprimer_fichier)

    @admin.action(description="Accepter les demandes sélectionnées")
    def accepter_demandes_matricule(self, request, queryset):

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

        for demande_selectionnee in queryset:

            with transaction.atomic():

                demande = (
                    DemandeModificationMatricule.objects
                    .select_for_update()
                    .filter(pk=demande_selectionnee.pk)
                    .first()
                )

                if demande is None:
                    continue

                if demande.statut_demande != "EN_ATTENTE":
                    continue

                if not demande.id_etudiant_id:
                    logger.warning(
                        "Demande de modification de matricule %s sans étudiant associé.",
                        demande.pk,
                    )
                    continue

                etudiant = Etudiant.objects.select_for_update().get(
                    pk=demande.id_etudiant_id
                )

                nouveau_matricule = demande.nouveau_matricule

                # Vérifier que le matricule n'a pas été attribué
                # à un autre étudiant entre-temps.
                matricule_existant = Etudiant.objects.filter(
                    matricule=nouveau_matricule
                ).exclude(pk=etudiant.pk).exists()

                if matricule_existant:
                    self.message_user(
                        request,
                        f"Le matricule {nouveau_matricule} est déjà utilisé. "
                        "La demande correspondante n'a pas été acceptée.",
                        level=messages.WARNING,
                    )
                    continue

                # Modifier d'abord le statut de la demande.
                demande.statut_demande = "ACCEPTEE"
                demande.save()

                # Mettre ensuite à jour le matricule de l'étudiant.
                etudiant.matricule = nouveau_matricule
                etudiant.save()

                VerificationMatricule.objects.create(
                    decision="ACCEPTEE",
                    motif=None,
                    id_demande_modification=demande,
                    id_admin=administrateur,
                )

                self.supprimer_photo_apres_decision(demande)
                transaction.on_commit(
                    lambda demande_id=demande.pk: envoyer_email_matricule_securise(
                        demande_id
                    )
            )

            nombre_acceptees += 1

        self.message_user(
            request,
            f"{nombre_acceptees} demande(s) de modification acceptée(s).",
            level=messages.SUCCESS,
        )


    @admin.action(description="Refuser les demandes sélectionnées")
    def refuser_demandes_matricule(self, request, queryset):

        if "apply" not in request.POST:
            form = RefusDemandeForm()
        else:
            form = RefusDemandeForm(request.POST)

            if form.is_valid():
                motif = form.cleaned_data["motif"].strip()

                if not motif:
                    form.add_error(
                        "motif",
                        "Le motif est obligatoire.",
                    )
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

                    ids_demandes = request.POST.getlist(
                        "_selected_action"
                    )

                    demandes = DemandeModificationMatricule.objects.filter(
                        pk__in=ids_demandes,
                        statut_demande="EN_ATTENTE",
                    )

                    nombre_refusees = 0

                    with transaction.atomic():
                        for demande_selectionnee in demandes:
                            demande = (
                                DemandeModificationMatricule.objects
                                .select_for_update()
                                .filter(pk=demande_selectionnee.pk)
                                .first()
                            )

                            if (
                                demande is None
                                or demande.statut_demande != "EN_ATTENTE"
                            ):
                                continue

                            demande.statut_demande = "REFUSEE"
                            demande.save()

                            VerificationMatricule.objects.create(
                                decision="REFUSEE",
                                motif=motif,
                                id_demande_modification=demande,
                                id_admin=administrateur,
                            )

                            self.supprimer_photo_apres_decision(demande)
                            transaction.on_commit(
                                lambda demande_id=demande.pk, motif_refus=motif:
                                    envoyer_email_matricule_securise(
                                        demande_id,
                                            motif_refus,
                                    )
                            )

                            nombre_refusees += 1

                    self.message_user(
                        request,
                        f"{nombre_refusees} demande(s) de modification refusée(s).",
                        level=messages.SUCCESS,
                    )
                    return None

        return render(
            request,
            "admin/accounts/demande/refuser_matricule.html",
            {
                "demandes": queryset,
                "form": form,
                "title": "Refuser les demandes de modification de matricule",
                "opts": self.model._meta,
            },
        )


@admin.register(VerificationMatricule)
class VerificationMatriculeAdmin(admin.ModelAdmin):

    list_display = (
        "id_verification",
        "id_demande_modification",
        "decision",
        "date_verification",
        "id_admin",
    )

    list_filter = (
        "decision",
        "date_verification",
    )

    ordering = ("-date_verification",)

    readonly_fields = (
        "date_verification",
        "decision",
        "motif",
        "id_demande_modification",
        "id_admin",
    )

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
