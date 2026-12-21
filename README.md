# ODCB Monthly Checks

An offline compliance reporting workflow inspired by monthly checks of ODCB
blacklist and exception tables on the ICRE Routing Engine and NetNumber TITAN.
It checks sample routing records, summarizes deviations, and writes text and
JSON reports.

## Checks

- Require the designated blocked number in the blacklist for two routes.
- Flag either of two prohibited exception numbers for the second route.
- Flag those exception numbers for the first route when the A-number matches.
- For the first route, flag entries in either of two number-prefix groups when
  their description is not the expected value.
- Report exception routes with no matching records as informational.

The original workflow includes ICRE status verification, remote table exports,
AWX retrieval, and optional email delivery. This copy runs the reporting checks
locally and does not connect to ICRE, AWX, or an SMTP server. Its identifiers,
rules, and records are examples, not deployment configuration. Inputs are
newline-delimited JSON rather than the platform export format.

## Run

Requires Python 3.9 or later; no external packages are needed.

```shell
python monthly_checks.py --blacklist samples/blacklist.jsonl --exceptions samples/exceptions.jsonl
python -m unittest discover -s tests
```

Reports are written to `reports/summary.json` and `reports/summary.txt` by
default; use `--output-dir` to choose another directory. Existing reports in
that directory are overwritten. The program exits with status 0 when checks
pass, 1 when deviations are found, and 2 for invalid inputs or I/O errors.

Each input line must be a JSON object with string fields `oncdnc`, `a_number`,
`b_number`, and `description`. The sample rule values are defined in the
script; adapt the inputs and rules together when exploring other scenarios.
Do not include real routing exports or sensitive identifiers in a public
repository.
