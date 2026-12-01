from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('matching', '0003_remove_classer_unique_categorie_competence'),
    ]

    operations = [
        migrations.RunSQL(
            sql="""
                ALTER TABLE classer
                ADD CONSTRAINT classer_pkey
                PRIMARY KEY (id_categorie, id_competence);
            """,
            reverse_sql="""
                ALTER TABLE classer
                DROP CONSTRAINT classer_pkey;
            """
        ),
    ]