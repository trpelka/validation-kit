from .model import route_steps


def _cell(value):
    text = "" if value is None else str(value)
    return text.replace("|", "\\|").replace("\n", " ").strip()


def brief(idea, result, issues):
    lines = [
        f'# Idea check: {idea.get("idea") or idea.get("slug") or "untitled"}',
        "",
        f'**Verdict: {result["verdict"]}**',
        "",
        result["reason"],
        "",
        "## Idea",
        "",
        f'- Slug: `{idea.get("slug", "")}`',
        f'- Buyer: {idea.get("buyer", "")}',
        f'- Planned price (EUR): {idea.get("price_planned_eur", "")}',
        f'- Time budget (days): {idea.get("time_budget_days", "")}',
        f'- Stop rule: {idea.get("stop_rule", "")}',
        "- Route to first buyers:",
    ]
    steps = route_steps(idea)
    if steps:
        lines.extend(f"  - {step}" for step in steps)
    else:
        lines.append("  - (not given)")

    if result["gaps"]:
        lines.extend(["", "## Gaps (fix before a test)", ""])
        lines.extend(f"- {gap}" for gap in result["gaps"])

    lines.extend(["", "## Checks", ""])
    lines.extend(f"- {issue}" for issue in issues)

    lines.extend([
        "",
        "## Evidence",
        "",
        "| Type | Source | Value (EUR) | Checked | URL | Quote | Notes |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ])
    evidence = idea.get("evidence") or []
    if evidence:
        for item in evidence:
            cells = [
                item.get("type"),
                item.get("source_name"),
                item.get("value_eur", ""),
                item.get("checked"),
                item.get("source_url"),
                item.get("quote"),
                item.get("notes", ""),
            ]
            lines.append("| " + " | ".join(_cell(cell) for cell in cells) + " |")
    else:
        lines.append("| - | - | - | - | - | - | - |")

    lines.extend([
        "",
        "## Searches",
        "",
        "| Date | Where | Target | Query | Result | Note |",
        "| --- | --- | --- | --- | --- | --- |",
    ])
    searches = idea.get("searches") or []
    if searches:
        for item in searches:
            cells = [item.get(key) for key in ("date", "where", "target", "query", "result", "note")]
            lines.append("| " + " | ".join(_cell(cell) for cell in cells) + " |")
    else:
        lines.append("| - | - | - | - | - | - |")

    lines.extend([
        "",
        "## Rules",
        "",
        "- A verdict uses only the data in this file. Check every source yourself.",
        "- A vendor price list is not proof of paid demand. A paid-demand item "
        "must show a buyer payment (demand_proof 'payment', with the amount) or "
        "a public buyer request to buy or hire (demand_proof 'buyer_request', "
        "with the buyer named). A forum complaint or signal does not count.",
        "- 'Not found' is a result. Record the query and the date.",
        "- BOUNDED TEST means the evidence is complete enough for a short test "
        "with a stop rule. It does not prove sales.",
        "- DROP means paid-demand searches found nothing. Change the offer or drop it.",
        "",
    ])
    return "\n".join(lines)
