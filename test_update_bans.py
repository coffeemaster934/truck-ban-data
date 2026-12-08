import contextlib
import hashlib
import io
import os
import unittest
from unittest.mock import patch

import update_bans


class PublicHolidayFeedTests(unittest.TestCase):
    def test_public_holidays_are_not_emitted_as_truck_bans(self):
        holidays = [
            {
                "date": "2026-01-01",
                "localName": "Nieuwjaar",
                "name": "New Year's Day",
            }
        ]

        country_data = update_bans.build_country_data("BE", 2026, holidays)

        self.assertEqual(
            country_data["public_holidays"],
            [{"date": "2026-01-01", "name": "Nieuwjaar"}],
        )
        self.assertEqual(country_data["holiday_bans"], [])

    def test_legacy_country_schedules_are_not_exported_for_any_eu_country(self):
        country_codes = [
            "AT", "BE", "BG", "HR", "CY", "CZ", "DK", "EE", "FI",
            "FR", "DE", "GR", "HU", "IE", "IT", "LV", "LT", "LU",
            "MT", "NL", "PL", "PT", "RO", "SK", "SI", "ES", "SE",
        ]
        for code in country_codes:
            with self.subTest(country=code):
                country_data = update_bans.build_country_data(code, 2027, [])
                metadata = update_bans.get_country_metadata(code, 2027)
                self.assertEqual(country_data["timezone"], metadata["timezone"])
                self.assertNotIn("standard_weekend_ban", country_data)
                self.assertNotIn("summer_ban", country_data)
                self.assertNotIn("night_ban", country_data)
                self.assertNotIn("regional_note", country_data)

    def test_verified_polish_summer_schedule_is_preserved(self):
        schedule = {
            "active": True,
            "period": "2027-06-25 to 2027-08-31",
            "days": ["Friday", "Saturday", "Sunday"],
            "time": "Pá 18-22, So 08-14, Ne 08-22",
            "verified": True,
            "scope": "national",
            "source_url": "https://gov.pl/web/infrastruktura/holiday-restrictions",
        }
        with patch.dict(
            update_bans.VERIFIED_POLISH_SUMMER_BANS,
            {2027: schedule},
            clear=True,
        ):
            metadata = update_bans.get_country_metadata("PL", 2027)

        self.assertEqual(metadata["rules"]["summer_ban"], schedule)

    def test_only_verified_national_records_with_https_sources_are_emitted(self):
        record = {
            "date": "2026-10-28",
            "name": "Statehood Day",
            "time": "13:00 - 22:00",
            "ban": True,
            "verified": True,
            "scope": "national",
            "source_url": "https://example.gov/transport-law",
        }
        with patch.dict(
            update_bans.VERIFIED_HOLIDAY_BANS,
            {("CZ", 2026): [record]},
            clear=True,
        ):
            country_data = update_bans.build_country_data("CZ", 2026, [])

        self.assertEqual(country_data["holiday_bans"], [record])

    def test_rejects_non_https_or_unverified_holiday_ban_records(self):
        record = {
            "date": "2026-10-28",
            "name": "Statehood Day",
            "time": "13:00 - 22:00",
            "ban": True,
            "verified": True,
            "scope": "national",
            "source_url": "http://example.gov/transport-law",
        }
        with patch.dict(
            update_bans.VERIFIED_HOLIDAY_BANS,
            {("CZ", 2026): [record]},
            clear=True,
        ):
            with self.assertRaises(ValueError):
                update_bans.get_verified_holiday_bans("CZ", 2026)

    def test_verified_regional_restrictions_are_emitted_separately(self):
        country_data = update_bans.build_country_data("FR", 2026, [])

        restrictions = country_data["regional_restrictions"]
        self.assertEqual(len(restrictions), 5)
        self.assertEqual(
            [restriction["date"] for restriction in restrictions],
            update_bans.FR_AURA_WINTER_DATES_2026,
        )
        self.assertTrue(
            all(restriction["scope"] == "regional-road" for restriction in restrictions)
        )
        self.assertNotIn(
            "regional_restrictions",
            update_bans.build_country_data("FR", 2027, []),
        )

    def test_rejects_unverified_regional_restrictions(self):
        record = {
            **update_bans.FR_AURA_WINTER_RESTRICTION_2026,
            "id": "FR-AURA-WINTER-2026-02-07",
            "date": "2026-02-07",
            "verified": False,
        }
        with patch.dict(
            update_bans.VERIFIED_REGIONAL_RESTRICTIONS,
            {("FR", 2026): [record]},
            clear=True,
        ):
            with self.assertRaises(ValueError):
                update_bans.get_verified_regional_restrictions("FR", 2026)

    def test_bison_fute_monitor_checks_published_brochure_and_checksum(self):
        source_document = b"official brochure fixture"
        record = {
            **update_bans.FR_AURA_WINTER_RESTRICTION_2026,
            "source_document_sha256": hashlib.sha256(
                source_document
            ).hexdigest(),
        }
        source_page = (
            b'<a href="IMG/pdf/26056_BROCHURE_2026_FR.pdf">2026 brochure</a>'
        )
        with patch.object(
            update_bans.urllib.request,
            "urlopen",
            side_effect=[
                io.BytesIO(source_page),
                io.BytesIO(source_document),
            ],
        ):
            update_bans.verify_bison_fute_regional_source(record)

    def test_bison_fute_monitor_stops_when_a_newer_brochure_is_published(self):
        record = update_bans.FR_AURA_WINTER_RESTRICTION_2026
        source_page = (
            b'<a href="26056_BROCHURE_2026_FR.pdf">2026</a>'
            b'<a href="27001_BROCHURE_2027_FR.pdf">2027</a>'
        )
        with patch.object(
            update_bans.urllib.request,
            "urlopen",
            return_value=io.BytesIO(source_page),
        ):
            with self.assertRaisesRegex(ValueError, "new or changed annual brochure"):
                update_bans.verify_bison_fute_regional_source(record)

    def test_bison_fute_monitor_requires_review_of_current_year_brochure(self):
        source_page = (
            b'<a href="26056_BROCHURE_2026_FR.pdf">2026</a>'
        )
        with patch.object(
            update_bans.urllib.request,
            "urlopen",
            return_value=io.BytesIO(source_page),
        ):
            with self.assertRaisesRegex(ValueError, "current-year Bison Futé brochure"):
                update_bans.verify_bison_fute_regional_source(
                    current_year=2026,
                )

    def test_missing_email_secret_only_skips_optional_notification(self):
        output = io.StringIO()
        with patch.dict(os.environ, {"GMAIL_APP_PASSWORD": ""}):
            with contextlib.redirect_stdout(output):
                update_bans.send_email_notification(8)

        self.assertIn(
            "Volitelné e-mailové upozornění nebylo odesláno",
            output.getvalue(),
        )
        self.assertIn("aktualizace dat pokračuje", output.getvalue())


if __name__ == "__main__":
    unittest.main()
