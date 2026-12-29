from .model import DEMAND_PROOFS, MAX_TEST_DAYS, is_number, route_steps


def counts_as_paid_demand(item):
    """Only a buyer payment or a named public buyer request counts."""
    if item.get("type") != "paid_demand":
        return False
    proof = item.get("demand_proof")
    if proof == "payment":
        value = item.get("value_eur")
        return is_number(value) and value > 0
    if proof == "buyer_request":
        return bool(str(item.get("buyer") or "").strip())
    return False


def verdict(idea):
    """Return the verdict, the gaps that block a test and a short reason."""
    evidence = idea.get("evidence") or []
    searches = idea.get("searches") or []

    competitor_prices = [
        item
        for item in evidence
        if item.get("type") in ("competitor", "price")
        and is_number(item.get("value_eur"))
    ]
    paid_demand = [item for item in evidence if counts_as_paid_demand(item)]
    feasibility = [item for item in evidence if item.get("type") == "feasibility"]
    not_found_demand = [
        item
        for item in searches
        if item.get("target") == "paid_demand" and item.get("result") == "not_found"
    ]

    gaps = []
    if len(competitor_prices) < 2:
        gaps.append(
            "Need at least 2 competitor prices with a source, date, quote and "
            f"value_eur (have {len(competitor_prices)})."
        )
    if not paid_demand:
        gaps.append(
            "Need at least 1 paid-demand item: a buyer payment "
            "(demand_proof 'payment' with value_eur > 0), or a public buyer "
            "request to buy or hire (demand_proof 'buyer_request' with buyer). "
            "A forum complaint, a signal or a vendor price list is not proof."
        )
    if not feasibility:
        gaps.append(
            "Need at least 1 feasibility item: a check that you can build and "
            "deliver it inside the time budget."
        )
    if not route_steps(idea):
        gaps.append("Need a concrete route to the first 10 buyers.")
    if not str(idea.get("stop_rule") or "").strip():
        gaps.append("Need a stop rule with a date or a limit.")

    days = idea.get("time_budget_days")
    if (
        not isinstance(days, int)
        or isinstance(days, bool)
        or days <= 0
        or days > MAX_TEST_DAYS
    ):
        gaps.append(f"Keep the test to {MAX_TEST_DAYS} days or less.")

    if len(not_found_demand) >= 2 and not paid_demand:
        return {
            "verdict": "DROP",
            "gaps": gaps,
            "reason": (
                "Two paid-demand searches found nothing, and no paid-demand "
                "evidence is recorded. Drop the idea or change the offer."
            ),
        }
    if gaps:
        return {
            "verdict": "NOT ENOUGH EVIDENCE",
            "gaps": gaps,
            "reason": (
                "The file does not meet the evidence rules yet. Fill the gaps "
                "and run the check again."
            ),
        }
    return {
        "verdict": "BOUNDED TEST",
        "gaps": [],
        "reason": (
            "The file has competitor prices, paid-demand evidence, a feasibility "
            "note, a route to buyers and a stop rule. Run a short test and stop "
            "at the limit. This is not a sales guarantee."
        ),
    }
