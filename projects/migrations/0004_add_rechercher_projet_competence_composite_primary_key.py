from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('projects', '0003_add_participer_composite_primary_key'),
    ]

    operations = [
        migrations.RunSQL(
            sql="""
                ALTER TABLE rechercher_projet_competence
                ADD CONSTRAINT rechercher_projet_competence_pkey
                PRIMARY KEY (id_projet, id_competence);
            """,
            reverse_sql="""
                ALTER TABLE rechercher_projet_competence
                DROP CONSTRAINT rechercher_projet_competence_pkey;
            """
        ),
    ]