# Generated for CampusConnect lot 1: catalogue universitaire.
import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("accounts", "0027_remove_demandeinscription_unique_demande_inscription_en_attente_and_more"),
    ]

    operations = [
        migrations.CreateModel(
            name="StructureUniversitaire",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("nom", models.CharField(max_length=150, unique=True)),
                ("sigle", models.CharField(blank=True, max_length=20, null=True, unique=True)),
                ("description", models.TextField(blank=True)),
            ],
            options={
                "db_table": "structure_universitaire",
                "ordering": ["nom"],
                "verbose_name": "Structure universitaire",
                "verbose_name_plural": "Structures universitaires",
            },
        ),
        migrations.CreateModel(
            name="Filiere",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("nom", models.CharField(max_length=150)),
                ("description", models.TextField(blank=True)),
                ("structure", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="filieres", to="accounts.structureuniversitaire")),
            ],
            options={
                "db_table": "filiere",
                "ordering": ["nom"],
                "verbose_name": "Filière",
                "verbose_name_plural": "Filières",
                "constraints": [models.UniqueConstraint(fields=("structure", "nom"), name="unique_filiere_par_structure")],
            },
        ),
        migrations.AddField(
            model_name="programme",
            name="filiere",
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="programmes", to="accounts.filiere"),
        ),
        migrations.AddField(
            model_name="programme",
            name="niveaux",
            field=models.ManyToManyField(blank=True, related_name="programmes", to="accounts.niveau"),
        ),
    ]
