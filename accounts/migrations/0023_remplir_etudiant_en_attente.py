
from django.db import migrations, models
import django.db.models.deletion


def remplir_etudiant_en_attente(apps, schema_editor):
    DemandeInscription = apps.get_model(
        "accounts",
        "DemandeInscription"
    )

    demandes = DemandeInscription.objects.filter(
        statut_demande="EN_ATTENTE"
    )

    for demande in demandes.iterator():
        demande.etudiant_en_attente_id = demande.id_etudiant_id
        demande.save(update_fields=["etudiant_en_attente"])


class Migration(migrations.Migration):

    dependencies = [
        ("accounts", "0022_demandeinscription_cgu_acceptee_and_more"),
    ]

    operations = [
        migrations.AddField(
            model_name="demandeinscription",
            name="etudiant_en_attente",
            field=models.ForeignKey(
                to="accounts.etudiant",
                on_delete=django.db.models.deletion.PROTECT,
                null=True,
                blank=True,
                related_name="+",
                editable=False,
            ),
        ),

        migrations.RunPython(
            remplir_etudiant_en_attente,
            migrations.RunPython.noop,
        ),

        migrations.AlterField(
            model_name="demandeinscription",
            name="etudiant_en_attente",
            field=models.ForeignKey(
                to="accounts.etudiant",
                on_delete=django.db.models.deletion.PROTECT,
                null=True,
                blank=True,
                related_name="+",
                unique=True,
                editable=False,
            ),
        ),
    ]
