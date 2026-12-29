# validation-kit [![tests](https://github.com/trpelka/validation-kit/actions/workflows/tests.yml/badge.svg)](https://github.com/trpelka/validation-kit/actions/workflows/tests.yml)


A small checker for product ideas. It makes you record sources, dates, quotes
and "not found" searches before you spend weeks building.

No dependencies. Python 3.10+.

## Quick start

```bash
python3 -m validation_kit check ideas/gpsr-packs.json --out out
python3 -m validation_kit template my-idea > ideas/my-idea.json
python3 -m unittest discover -s tests -v
```

`check` writes `out/<slug>.md`: a one-page brief with the verdict, gaps,
evidence table and search log. Exit codes: `0` = file is valid and the brief is
written; `1` = the file has FAIL items, cannot be read, or cannot be written.
No brief is written on exit `1`.

## What the tool does

1. **Checks the file for format and honesty.**
   - The slug must use lowercase letters, digits and hyphens (it becomes the
     output file name). Missing idea fields, price, time budget, stop rule or
     buyer route give a FAIL. A time budget over 30 days gives a WARN and
     blocks the BOUNDED TEST verdict.
   - Every evidence item needs a type, a source name, an `http(s)` URL, a
     checked date (`YYYY-MM-DD`) and a quote. A source value (`value_eur`) is
     needed for prices. Future dates give a FAIL. Evidence older than 180
     days gives a WARN.
   - Every search needs a date, a place, a target, a query and a result:
     `found` or `not_found`. "Not found" is allowed and recorded. Old searches
     give a WARN.
   - If a search says `found` for a target but no matching evidence item is
     recorded, you get a WARN. Duplicate source and quote pairs give a WARN.
   - Item types: `competitor`, `price`, `paid_demand`, `feasibility`, `legal`.
     Search targets: `paid_demand`, `competitors`, `price`, `feasibility`,
     `other`.
   - A `paid_demand` item counts only with `demand_proof` set to `payment`
     (then `value_eur` must be above 0) or `buyer_request` (then `buyer` must
     name who asked to buy or hire). `demand_proof: "signal"`, a missing
     `demand_proof` or a forum complaint gives a WARN and does not count.
2. **Gives one of three verdicts from fixed rules.**
   - **BOUNDED TEST:** at least 2 competitor prices (`competitor` or `price`
     items with `value_eur`), at least 1 counting paid-demand item (a buyer
     payment or a named public buyer request), at least 1 feasibility item, a
     route to the first 10 buyers, a stop rule, and a time budget of 30 days
     or less.
   - **NOT ENOUGH EVIDENCE:** the file is valid but one or more of these is
     missing. The brief lists each gap.
   - **DROP:** at least two paid-demand searches returned `not_found` and no
     paid-demand evidence is recorded.
3. **Writes a Markdown brief** with the verdict, the gaps, the checks, the
   evidence table and the search log.

## What the tool does not do

- It does not search the web. You do the searches and enter the results.
- It does not check that a URL works or that a quote is exact. Check each
  source yourself.
- It does not prove demand. A BOUNDED TEST is permission for a short test with
  a stop rule, not a promise of sales.
- It does not value legal items. They are kept in the table for context.

## Idea file fields

| Field | Meaning |
| --- | --- |
| `slug` | Short file name (lowercase letters, digits, hyphens) |
| `idea` | One-line product idea |
| `buyer` | Who pays |
| `price_planned_eur` | Planned price per sale, in EUR |
| `time_budget_days` | Days you allow for the test (max 30 for a test) |
| `stop_rule` | When you stop, with a date or a limit |
| `route_to_buyer` | List of concrete steps to reach the first 10 buyers |
| `searches` | Each search: date, where, target, query, result, note |
| `evidence` | Items: type, source name, URL, checked date, quote, `value_eur`, notes. For `paid_demand`: `demand_proof` (`payment` or `buyer_request`), `buyer` for a request |

The sample file `ideas/gpsr-packs.json` uses the GPSR pack idea. It gets
**NOT ENOUGH EVIDENCE** because no paid-demand evidence is recorded yet. That
is the honest result.

The file `ideas/supply-chain-early-warning.json` checks a cited supplier
early-warning brief for Polish and Czech suppliers. It gets **DROP**: two
paid-demand searches found no buyer payment, and cheap local rivals already
cover the registers. That is the honest result too.

Two more example files compare other options:

- `ideas/regulatory-impact-brief.json` gets **NOT ENOUGH EVIDENCE**: cheap
tools already send automated rule alerts, and no buyer showed payment for a
monthly brief. Sellers do pay for GPSR and representative work nearby.
- `ideas/ai-claims-audit.json` gets **NOT ENOUGH EVIDENCE**: three priced
rivals, a delivery check and a 30-day buyer route are recorded. The only
buyer item is an anonymous forum complaint, so it is marked as a `signal` and
does not count. No buyer payment or public purchase request is recorded yet,
and one paid-demand search found nothing.

## Install as a command (optional)

```bash
pip install -e .
validation-kit check ideas/gpsr-packs.json --out out
```

## License

MIT
