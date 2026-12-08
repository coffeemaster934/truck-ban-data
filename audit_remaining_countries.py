import argparse
import json
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path


COUNTRY_AUDIT = {
    "AT": ("Europe/Vienna", "https://www.asfinag.at/"),
    "BE": ("Europe/Brussels", "https://mobilite.belgium.be/"),
    "BG": ("Europe/Sofia", "https://www.api.bg/"),
    "HR": ("Europe/Zagreb", "https://mup.gov.hr/"),
    "CY": ("Asia/Nicosia", "https://www.mcw.gov.cy/"),
    "CZ": ("Europe/Prague", "https://www.mdcr.cz/"),
    "DK": ("Europe/Copenhagen", "https://vd.dk/"),
    "EE": ("Europe/Tallinn", "https://transpordiamet.ee/"),
    "FI": ("Europe/Helsinki", "https://vayla.fi/"),
    "FR": ("Europe/Paris", "https://www.bison-fute.gouv.fr/"),
    "DE": ("Europe/Berlin", "https://www.bag.bund.de/"),
    "GR": ("Europe/Athens", "https://www.astynomia.gr/"),
    "HU": ("Europe/Budapest", "https://www.utinform.hu/"),
    "IE": ("Europe/Dublin", "https://www.gov.ie/en/organisation/department-of-transport/"),
    "IT": ("Europe/Rome", "https://www.mit.gov.it/"),
    "LV": ("Europe/Riga", "https://www.lvceli.lv/"),
    "LT": ("Europe/Vilnius", "https://lakd.lrv.lt/"),
    "LU": ("Europe/Luxembourg", "https://transports.gouv.lu/"),
    "MT": ("Europe/Malta", "https://www.transport.gov.mt/"),
    "NL": ("Europe/Amsterdam", "https://www.rijkswaterstaat.nl/"),
    "PL": ("Europe/Warsaw", "https://www.gov.pl/web/infrastruktura"),
    "PT": ("Europe/Lisbon", "https://www.imt-ip.pt/"),
    "RO": ("Europe/Bucharest", "https://www.cnadnr.ro/"),
    "SK": ("Europe/Bratislava", "https://www.mindop.sk/"),
    "SI": ("Europe/Ljubljana", "https://www.gov.si/"),
    "ES": ("Europe/Madrid", "https://www.dgt.es/"),
    "SE": ("Europe/Stockholm", "https://www.trafikverket.se/"),
}


def fetch_status(url):
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "EuroTruckBanTracker audit"},
    )
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            return {
                "reachable": True,
                "status": response.status,
            }
    except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError) as error:
        return {
            "reachable": False,
            "status": getattr(error, "code", None),
            "error": str(error),
        }


def audit_country(code, year):
    timezone_name, official_portal = COUNTRY_AUDIT[code]
    holiday_url = f"https://date.nager.at/api/v3/PublicHolidays/{year}/{code}"
    holiday_status = fetch_status(holiday_url)
    portal_status = fetch_status(official_portal)

    return {
        "code": code,
        "timezone": timezone_name,
        "official_portal": official_portal,
        "official_portal_status": portal_status,
        "public_holiday_feed_status": holiday_status,
        "truck_ban_rule_status": "LOCAL_RULES_AND_MANUAL_OFFICIAL_REVIEW_REQUIRED",
        "feed_change_allowed": False,
        "manual_audit_required": True,
    }


def main():
    parser = argparse.ArgumentParser(
        description="Audit EU country sources without modifying bans.json.",
    )
    parser.add_argument("--year", type=int, default=datetime.now().year)
    parser.add_argument(
        "--output",
        default="audit_remaining_countries.json",
        help="JSON report path.",
    )
    parser.add_argument("--country", action="append")
    args = parser.parse_args()

    codes = (
        [code.upper() for code in args.country]
        if args.country
        else list(COUNTRY_AUDIT)
    )
    unsupported = sorted(set(codes) - set(COUNTRY_AUDIT))
    if unsupported:
        print(f"Unsupported country codes: {', '.join(unsupported)}", file=sys.stderr)
        return 2

    report = {
        "audited_at": datetime.now(timezone.utc).isoformat(),
        "year": args.year,
        "scope": "EU country source availability only",
        "ban_feed_modified": False,
        "countries": [audit_country(code, args.year) for code in codes],
    }
    output = Path(args.output)
    output.write_text(
        json.dumps(report, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(
        f"Audit report written to {output}; bans.json was not modified."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
