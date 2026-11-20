from django.contrib import admin
from .models import (
    Equipe,
    Projet,
    Candidature,
    Participer,
    RechercherProjetCompetence,
)

admin.site.register(Equipe)
admin.site.register(Projet)
admin.site.register(Candidature)
admin.site.register(Participer)
admin.site.register(RechercherProjetCompetence)