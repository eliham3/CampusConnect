from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0016_alter_maitriser_options_and_more'),
    ]

    operations = [
        migrations.RunSQL(
            sql="""
                ALTER TABLE avoir_interet
                ADD CONSTRAINT avoir_interet_pkey
                PRIMARY KEY (id_etudiant, id_centre_interet);
            """,
            reverse_sql="""
                ALTER TABLE avoir_interet
                DROP CONSTRAINT avoir_interet_pkey;
            """
        ),
    ]
