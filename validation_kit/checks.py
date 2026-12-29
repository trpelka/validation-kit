from datetime import date

from .model import (
    DEMAND_PROOFS,
    EVIDENCE_TYPES,
    MAX_TEST_DAYS,
    SEARCH_RESULTS,
    SEARCH_TARGETS,
    STALE_DAYS,
    is_number,
    is_slug,
    parse_date,
    route_steps,
)
from .verdict import counts_as_paid_demand

# Search targets that should produce a matching evidence item.
TARGET_EVIDENCE = {
    "competitors": ("competitor", "price"),
    "price": ("competitor", "price"),
    "paid_demand": ("paid_demand",),
    "feasibility": ("feasibility",),
}


def _text(value):
    return str(value or "").strip()


def _has_price(items):
    return any(
        item.get("type") in ("competitor", "price")
        and is_number(item.get("value_eur"))
        for item in items
    )


def check(idea, today=None):
    """Return a list of issues, each starting with FAIL:, WARN: or PASS:."""
    today = today or date.today()
    issues = []

    if not isinstance(idea, dict):
        return ["FAIL: the idea file must contain one JSON object"]

    def fail(message):
        issues.append("FAIL: " + message)

    def warn(message):
        issues.append("WARN: " + message)

    slug = idea.get("slug")
    if not is_slug(slug):
        fail(
            "slug must use lowercase letters, digits and hyphens "
            "(max 64), for example gpsr-packs"
        )

    for key in ("idea", "buyer", "stop_rule"):
        if not _text(idea.get(key)):
            fail(f"missing {key}")

    price = idea.get("price_planned_eur")
    if not is_number(price) or price <= 0:
        fail("price_planned_eur must be a positive number")

    days = idea.get("time_budget_days")
    if not isinstance(days, int) or isinstance(days, bool) or days <= 0:
        fail("time_budget_days must be a positive whole number")
    elif days > MAX_TEST_DAYS:
        warn(
            f"time_budget_days is {days}; the verdict stays NOT ENOUGH EVIDENCE "
            f"until the test is {MAX_TEST_DAYS} days or less"
        )

    if not route_steps(idea):
        fail("missing route_to_buyer (list concrete steps to reach the first 10 buyers)")

    searches = idea.get("searches")
    if not isinstance(searches, list) or not searches:
        warn("no searches recorded - record every search, including 'not found' results")
        searches = []

    found_targets = set()
    for index, item in enumerate(searches, 1):
        where = f"searches[{index}]"
        if not isinstance(item, dict):
            fail(f"{where} is not an object")
            continue
        checked = parse_date(item.get("date"))
        if checked is None:
            fail(f"{where}: date must be YYYY-MM-DD")
        elif checked > today:
            fail(f"{where}: date is in the future")
        elif (today - checked).days > STALE_DAYS:
            warn(f"{where}: date {checked.isoformat()} is older than {STALE_DAYS} days - search again")
        for key in ("where", "query"):
            if not _text(item.get(key)):
                fail(f"{where}: missing {key}")
        if item.get("result") not in SEARCH_RESULTS:
            fail(f"{where}: result must be 'found' or 'not_found'")
        elif item.get("result") == "found":
            found_targets.add(item.get("target"))
        if item.get("target") not in SEARCH_TARGETS:
            fail(f"{where}: target must be one of {', '.join(SEARCH_TARGETS)}")

    evidence = idea.get("evidence")
    if not isinstance(evidence, list):
        evidence = []
    if not evidence:
        warn("no evidence items recorded")

    valid_evidence = []
    seen = {}
    for index, item in enumerate(evidence, 1):
        where = f"evidence[{index}]"
        if not isinstance(item, dict):
            fail(f"{where} is not an object")
            continue
        item_type = item.get("type")
        if item_type not in EVIDENCE_TYPES:
            fail(f"{where}: type must be one of {', '.join(EVIDENCE_TYPES)}")
        if not _text(item.get("source_name")):
            fail(f"{where}: missing source_name")
        url = _text(item.get("source_url"))
        if not (url.startswith("http://") or url.startswith("https://")):
            fail(f"{where}: source_url must start with http:// or https://")
        checked = parse_date(item.get("checked"))
        if checked is None:
            fail(f"{where}: checked must be YYYY-MM-DD")
        elif checked > today:
            fail(f"{where}: checked date is in the future")
        elif (today - checked).days > STALE_DAYS:
            warn(f"{where}: checked {checked.isoformat()} is older than {STALE_DAYS} days - check it again")
        if not _text(item.get("quote")):
            fail(f"{where}: missing quote (copy the words from the source)")
        value = item.get("value_eur")
        if value is not None and (not is_number(value) or value < 0):
            fail(f"{where}: value_eur must be a number >= 0")
        if item_type == "price" and not is_number(value):
            warn(f"{where}: type 'price' has no value_eur; the verdict counts only competitor items with a value")
        if item_type == "paid_demand":
            proof = item.get("demand_proof")
            if proof == "payment":
                if not is_number(value) or value <= 0:
                    fail(f"{where}: demand_proof 'payment' needs value_eur > 0 (the amount paid)")
            elif proof == "buyer_request":
                if not _text(item.get("buyer")):
                    fail(f"{where}: demand_proof 'buyer_request' needs buyer (who asked to buy or hire)")
            elif proof == "signal":
                warn(f"{where}: demand_proof is 'signal'; it is kept as context and does not count as paid demand")
            else:
                warn(
                    f"{where}: paid_demand needs demand_proof one of {', '.join(DEMAND_PROOFS)} "
                    "to count; this item does not count"
                )
        key = (url, _text(item.get("quote")).lower())
        if key[0] and key[1]:
            if key in seen:
                warn(f"{where}: same source_url and quote as evidence[{seen[key]}]")
            else:
                seen[key] = index
        valid_evidence.append(item)

    for target in sorted(found_targets):
        wanted = TARGET_EVIDENCE.get(target)
        if not wanted:
            continue
        if target == "price":
            ok = _has_price(valid_evidence)
        elif target == "paid_demand":
            ok = any(counts_as_paid_demand(item) for item in valid_evidence)
        else:
            ok = any(item.get("type") in wanted for item in valid_evidence)
        if not ok:
            warn(
                f"search target '{target}' has result 'found' but no matching "
                "evidence item is recorded"
            )

    if not any(issue.startswith("FAIL:") for issue in issues):
        issues.append(
            "PASS: required fields are present; every evidence item has a "
            "source, date and quote"
        )
    return issues
