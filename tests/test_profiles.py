import copy
import datetime
import unittest

from helpers import approved_real_profile, load_module, read_json

validate = load_module("amauta_profile_validate", "profiles/validate.py")


class ExampleProfiles(unittest.TestCase):
    def test_both_examples_are_valid(self):
        for name in ("valle-ejemplo", "puerto-ejemplo"):
            with self.subTest(profile=name):
                result = validate.validate(read_json(f"profiles/{name}/profile.json"))
                self.assertEqual(result.errors, [])

    def test_examples_are_drafts_and_fictitious(self):
        # the examples must never pass for real, approved profiles
        for name in ("valle-ejemplo", "puerto-ejemplo"):
            profile = read_json(f"profiles/{name}/profile.json")
            self.assertTrue(profile["fictitious"])
            self.assertEqual(profile["status"], "draft")


class Structure(unittest.TestCase):
    def setUp(self):
        self.profile = read_json("profiles/valle-ejemplo/profile.json")

    def errors(self, profile=None):
        return validate.validate(profile or self.profile).errors

    def test_missing_id_fails(self):
        del self.profile["id"]
        self.assertTrue(any(e.startswith("id:") for e in self.errors()))

    def test_bad_slug_version_and_license_fail(self):
        self.profile.update(id="Valle Ejemplo", version="uno", license="todos los derechos")
        text = " ".join(self.errors())
        self.assertIn("id:", text)
        self.assertIn("version:", text)
        self.assertIn("license:", text)

    def test_needs_an_instruction_language(self):
        self.profile["languages"][0]["role"] = "subtitles"
        self.assertTrue(any("instruction" in e for e in self.errors()))

    def test_needs_at_least_one_way_of_explaining(self):
        self.profile["ways_of_explaining"] = []
        self.assertTrue(any(e.startswith("ways_of_explaining") for e in self.errors()))

    def test_duplicate_example_ids_fail(self):
        self.profile["everyday_examples"].append(copy.deepcopy(self.profile["everyday_examples"][0]))
        self.assertTrue(any("duplicate id" in e for e in self.errors()))

    def test_avoid_keywords_must_be_words(self):
        self.profile["avoid"][0]["keywords"] = ["ok", ""]
        self.assertTrue(any("keywords" in e for e in self.errors()))

    def test_not_an_object(self):
        self.assertTrue(validate.validate([]).errors)

    def test_unknown_field_warns_but_x_prefix_does_not(self):
        self.profile["festival"] = "typo"
        self.profile["x_note"] = "mine"
        warnings = validate.validate(self.profile).warnings
        self.assertTrue(any(w.startswith("festival:") for w in warnings))
        self.assertFalse(any(w.startswith("x_note") for w in warnings))


class Privacy(unittest.TestCase):
    def test_email_is_an_error(self):
        profile = read_json("profiles/valle-ejemplo/profile.json")
        # built from pieces so that no email-looking text sits in the source
        email = "alguien" + "@" + "ejemplo.invalid"
        profile["places"][0]["note"] = f"Escribir a {email} para visitas"
        errors = validate.validate(profile).errors
        self.assertTrue(any("email" in e for e in errors))

    def test_phone_number_is_a_warning(self):
        profile = read_json("profiles/valle-ejemplo/profile.json")
        profile["places"][0]["note"] = "Llamar al 000 000 000 000"
        result = validate.validate(profile)
        self.assertEqual(result.errors, [])
        self.assertTrue(any("phone" in w for w in result.warnings))

    def test_a_date_is_not_a_phone_number(self):
        profile = approved_real_profile()
        self.assertFalse(any("phone" in w for w in validate.validate(profile).warnings))


class Governance(unittest.TestCase):
    """The rule: a community decides, so `approved` has to be earned."""

    def test_a_fully_reviewed_profile_is_valid(self):
        self.assertEqual(validate.validate(approved_real_profile()).errors, [])

    def test_approved_needs_consent_teacher_and_community(self):
        profile = read_json("profiles/valle-ejemplo/profile.json")
        profile["status"] = "approved"
        text = " ".join(validate.validate(profile).errors)
        self.assertIn("consent.statement", text)
        self.assertIn("teacher", text)
        self.assertIn("community", text)

    def test_a_teacher_alone_is_not_enough(self):
        profile = approved_real_profile()
        profile["review"] = [profile["review"][0]]
        errors = validate.validate(profile).errors
        self.assertTrue(any("community" in e for e in errors))

    def test_a_community_member_alone_is_not_enough(self):
        profile = approved_real_profile()
        profile["review"] = [profile["review"][1]]
        errors = validate.validate(profile).errors
        self.assertTrue(any("teacher" in e for e in errors))

    def test_later_changes_requested_blocks_approval(self):
        profile = approved_real_profile()
        profile["review"].append(
            {"role": "teacher", "date": "2026-04-01", "decision": "changes_requested"})
        errors = validate.validate(profile).errors
        self.assertTrue(any("changes are still requested" in e for e in errors))

    def test_a_later_approval_clears_earlier_changes_requested(self):
        profile = approved_real_profile()
        profile["review"].insert(
            0, {"role": "teacher", "date": "2026-02-01", "decision": "changes_requested"})
        self.assertEqual(validate.validate(profile).errors, [])

    def test_real_profile_cannot_rest_on_invented_sources(self):
        profile = approved_real_profile()
        profile["sources"] = [{"type": "invented", "description": "inventado"}]
        errors = validate.validate(profile).errors
        self.assertTrue(any("invented" in e for e in errors))

    def test_review_needs_a_real_date(self):
        profile = approved_real_profile()
        profile["review"][0]["date"] = "2026-13-45"
        errors = validate.validate(profile).errors
        self.assertTrue(any("date" in e for e in errors))


class Consent(unittest.TestCase):
    """A community can limit, end or keep the terms of its consent."""

    def errors(self, profile, **options):
        return " | ".join(validate.validate(profile, **options).errors)

    def test_an_approved_profile_says_what_the_consent_covers(self):
        profile = approved_real_profile()
        del profile["consent"]["scope"]
        self.assertIn("consent.scope", self.errors(profile))

    def test_withdrawn_consent_stops_approval(self):
        profile = approved_real_profile()
        profile["consent"]["withdrawn"] = "2026-05-01"
        self.assertIn("withdrew", self.errors(profile))

    def test_expired_consent_stops_approval(self):
        profile = approved_real_profile()
        self.assertIn("expired", self.errors(profile, today=datetime.date(2030, 6, 1)))

    def test_consent_dates_must_be_real_dates(self):
        profile = approved_real_profile()
        profile["consent"]["expires"] = "next year"
        self.assertIn("consent.expires", self.errors(profile))

    def test_a_community_may_keep_its_own_terms(self):
        profile = approved_real_profile()
        profile["license"] = "community-terms"
        self.assertIn("license_terms", self.errors(profile))
        profile["license_terms"] = "Solo para uso en las aulas de la comunidad."
        self.assertEqual(validate.validate(profile).errors, [])


if __name__ == "__main__":
    unittest.main()
