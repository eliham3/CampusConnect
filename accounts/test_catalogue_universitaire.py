from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase

from accounts.forms import InscriptionEtudiantForm, ProfilEtudiantForm
from accounts.models import Filiere, Niveau, Programme, StructureUniversitaire


class CatalogueUniversitaireModelTests(TestCase):
    def setUp(self):
        self.structure = StructureUniversitaire.objects.create(
            nom="UFR Sciences et Technologies", sigle="ST"
        )
        self.filiere = Filiere.objects.create(
            structure=self.structure, nom="Informatique"
        )
        self.programme = Programme.objects.create(
            libelle_programme="Licence Génie informatique", filiere=self.filiere
        )
        self.l1 = Niveau.objects.create(libelle_niveau="L1")
        self.l2 = Niveau.objects.create(libelle_niveau="L2")

    def test_structure_et_filiere_sont_liees(self):
        self.assertEqual(self.filiere.structure, self.structure)
        self.assertIn("Informatique", str(self.filiere))

    def test_unicite_filiere_dans_une_structure(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Filiere.objects.create(
                    structure=self.structure, nom="Informatique"
                )

    def test_programme_accepte_plusieurs_niveaux(self):
        self.programme.niveaux.add(self.l1, self.l2)
        self.assertSetEqual(
            set(self.programme.niveaux.all()), {self.l1, self.l2}
        )

    def test_programme_peut_rester_sans_filiere_pour_anciennes_donnees(self):
        ancien = Programme.objects.create(libelle_programme="Ancien programme")
        self.assertIsNone(ancien.filiere)

    def test_programme_sans_niveau_configure_reste_utilisable(self):
        # La compatibilité est volontaire : les anciens programmes peuvent
        # ne pas encore avoir de niveaux associés.
        self.assertEqual(self.programme.niveaux.count(), 0)


class CatalogueUniversitaireFormTests(TestCase):
    def setUp(self):
        self.structure_a = StructureUniversitaire.objects.create(
            nom="UFR Sciences", sigle="S"
        )
        self.structure_b = StructureUniversitaire.objects.create(
            nom="UFR Gestion", sigle="G"
        )
        self.filiere_a = Filiere.objects.create(
            structure=self.structure_a, nom="Informatique"
        )
        self.filiere_b = Filiere.objects.create(
            structure=self.structure_b, nom="Gestion"
        )
        self.programme_a = Programme.objects.create(
            libelle_programme="Licence Informatique", filiere=self.filiere_a
        )
        self.programme_b = Programme.objects.create(
            libelle_programme="Licence Gestion", filiere=self.filiere_b
        )
        self.l1 = Niveau.objects.create(libelle_niveau="L1")
        self.l3 = Niveau.objects.create(libelle_niveau="L3")
        self.programme_a.niveaux.add(self.l1)

    def assert_catalogue_error(self, form, field):
        cleaned = {
            "structure": self.structure_a,
            "filiere": self.filiere_a,
            "programme": self.programme_a,
            "niveau": self.l1,
        }
        if field == "filiere":
            cleaned["filiere"] = self.filiere_b
        elif field == "programme":
            cleaned["programme"] = self.programme_b
        elif field == "niveau":
            cleaned["niveau"] = self.l3
        # add_error() de Django s'appuie sur cleaned_data, normalement créé
        # pendant full_clean(). Ici on teste directement le validateur : on
        # initialise donc cet état comme le ferait le cycle normal du formulaire.
        form.cleaned_data = cleaned.copy()
        form.verifier_catalogue(cleaned)
        self.assertIn(field, form.errors)

    def test_inscription_refuse_filiere_d_une_autre_structure(self):
        self.assert_catalogue_error(InscriptionEtudiantForm(), "filiere")

    def test_inscription_refuse_programme_d_une_autre_filiere(self):
        self.assert_catalogue_error(InscriptionEtudiantForm(), "programme")

    def test_inscription_refuse_niveau_non_autorise(self):
        self.assert_catalogue_error(InscriptionEtudiantForm(), "niveau")

    def test_profil_applique_les_memes_controles(self):
        form = ProfilEtudiantForm()
        self.assert_catalogue_error(form, "niveau")

    def test_programme_sans_niveaux_configures_reste_compatible(self):
        programme_ancien = Programme.objects.create(
            libelle_programme="Programme historique", filiere=self.filiere_a
        )
        form = InscriptionEtudiantForm()
        cleaned = {
            "structure": self.structure_a,
            "filiere": self.filiere_a,
            "programme": programme_ancien,
            "niveau": self.l3,
        }
        form.cleaned_data = cleaned.copy()
        form.verifier_catalogue(cleaned)
        self.assertNotIn("niveau", form.errors)
