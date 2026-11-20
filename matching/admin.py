from django.contrib import admin
from .models import (
    CategorieCompetence,
    PropositionCompetence,
    Classer,
)

admin.site.register(CategorieCompetence)
admin.site.register(PropositionCompetence)
admin.site.register(Classer)