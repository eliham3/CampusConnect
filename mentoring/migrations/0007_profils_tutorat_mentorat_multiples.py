from django.db import migrations, models
import django.db.models.deletion
from django.db.models import Q


class Migration(migrations.Migration):
    dependencies = [("mentoring", "0006_alter_accompagnement_statut_accompagnement_and_more")]

    operations = [
        migrations.AlterField(
            model_name="profilaccompagnement",
            name="id_etudiant",
            field=models.ForeignKey(
                blank=True, null=True, db_column="id_etudiant",
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="profils_accompagnement", to="accounts.etudiant",
            ),
        ),
        migrations.AddConstraint(
            model_name="profilaccompagnement",
            constraint=models.UniqueConstraint(
                fields=("id_etudiant", "type_accompagnement"),
                name="unique_profil_etudiant_type_accompagnement",
            ),
        ),
    ]
