import argparse
import json
import sys
from pathlib import Path

from .checks import check
from .model import IdeaFileError, load_idea
from .render import brief
from .verdict import verdict

TEMPLATE_HEADER = (
    "Replace every empty value and every YYYY-MM-DD date. Record every search, "
    "including 'not_found'. A vendor price list is not proof of paid demand. "
    "A paid_demand item needs demand_proof 'payment' (with value_eur) or "
    "'buyer_request' (with buyer)."
)


def template(slug):
    idea = {
        "slug": slug,
        "idea": "",
        "buyer": "",
        "price_planned_eur": 0,
        "time_budget_days": 30,
        "stop_rule": "",
        "route_to_buyer": [""],
        "searches": [
            {
                "date": "YYYY-MM-DD",
                "where": "",
                "target": "paid_demand",
                "query": "",
                "result": "found or not_found",
                "note": "",
            }
        ],
        "evidence": [
            {
                "type": "competitor",
                "source_name": "",
                "source_url": "https://",
                "checked": "YYYY-MM-DD",
                "quote": "",
                "value_eur": 0,
            }
        ],
    }
    return json.dumps(idea, indent=2, ensure_ascii=False) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="validation-kit",
        description="Check a product idea against evidence rules before you build.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    check_cmd = sub.add_parser("check", help="check an idea file and write a brief")
    check_cmd.add_argument("idea", help="path to the idea JSON file")
    check_cmd.add_argument("--out", default="out", help="output folder")

    template_cmd = sub.add_parser("template", help="print a blank idea JSON file")
    template_cmd.add_argument("slug", help="short name, for example my-idea")

    args = parser.parse_args(argv)
    if args.command == "template":
        print(template(args.slug), end="")
        return 0

    try:
        idea = load_idea(args.idea)
    except IdeaFileError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    issues = check(idea)
    for issue in issues:
        print(issue)

    if any(issue.startswith("FAIL:") for issue in issues):
        print("Fix the FAIL items first. No brief written.")
        return 1

    result = verdict(idea)
    root = Path(args.out)
    out = root / f'{idea["slug"]}.md'
    try:
        root.mkdir(parents=True, exist_ok=True)
        out.write_text(brief(idea, result, issues), encoding="utf-8")
    except OSError as exc:
        print(f"Error: cannot write {out}: {exc.strerror or exc}", file=sys.stderr)
        return 1

    print(f'Verdict: {result["verdict"]}')
    for gap in result["gaps"]:
        print(f"- {gap}")
    print(f"Wrote {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
