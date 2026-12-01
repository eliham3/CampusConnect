from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0018_add_maitriser_composite_primary_key'),
    ]

    operations = [
        migrations.RunSQL(
            sql="""
                ALTER TABLE rechercher
                ADD CONSTRAINT rechercher_pkey
                PRIMARY KEY (id_etudiant, id_competence);
            """,
            reverse_sql="""
                ALTER TABLE rechercher
                DROP CONSTRAINT rechercher_pkey;
            """
        ),
    ]