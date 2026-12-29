import json
import re
from datetime import date

EVIDENCE_TYPES = ("competitor", "price", "paid_demand", "feasibility", "legal")
DEMAND_PROOFS = ("payment", "buyer_request")
SIGNAL_PROOF = "signal"
SEARCH_TARGETS = ("paid_demand", "competitors", "price", "feasibility", "other")
SEARCH_RESULTS = ("found", "not_found")
MAX_TEST_DAYS = 30
STALE_DAYS = 180
SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}$")


class IdeaFileError(Exception):
    """The idea file cannot be read or is not a JSON object."""


def is_slug(value):
    return isinstance(value, str) and bool(SLUG_RE.match(value))


def load_idea(path):
    try:
        with open(path, encoding="utf-8-sig") as handle:
            data = json.load(handle)
    except OSError as exc:
        raise IdeaFileError(f"cannot read {path}: {exc.strerror or exc}") from exc
    except json.JSONDecodeError as exc:
        raise IdeaFileError(
            f"{path} is not valid JSON: line {exc.lineno}, column {exc.colno}: {exc.msg}"
        ) from exc
    if not isinstance(data, dict):
        raise IdeaFileError(f"{path} must contain one JSON object")
    return data


def parse_date(value):
    if not isinstance(value, str):
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        return None


def is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def route_steps(idea):
    route = idea.get("route_to_buyer")
    if isinstance(route, str):
        route = [route]
    if not isinstance(route, list):
        return []
    return [str(step).strip() for step in route if str(step).strip()]
