import unittest
from unittest.mock import patch

import audit_remaining_countries


class RemainingCountryAuditTests(unittest.TestCase):
    def test_audit_covers_all_eu_countries_and_never_requests_feed_mutation(self):
        with patch.object(
            audit_remaining_countries,
            "fetch_status",
            return_value={"reachable": True, "status": 200},
        ):
            report = [
                audit_remaining_countries.audit_country(code, 2026)
                for code in audit_remaining_countries.COUNTRY_AUDIT
            ]

        self.assertEqual(len(report), 27)
        self.assertTrue(
            all(item["feed_change_allowed"] is False for item in report)
        )
        self.assertTrue(
            all(item["manual_audit_required"] is True for item in report)
        )


if __name__ == "__main__":
    unittest.main()
