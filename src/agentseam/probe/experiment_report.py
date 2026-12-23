#!/usr/bin/env python3
"""Reading experiment results: against the matrix, and as a submittable report.

Split from experiment.py because producing a measurement and interpreting one are
different activities -- and because the interpretation is what a reviewer reads, so it
should be legible without wading through subprocess plumbing.
"""

from __future__ import annotations

import json
import sys
from datetime import date

from .. import contract, evidence_report, matrix, matrix_evidence, matrix_terms

#: What the reference driver measures where the documentation is silent (experiment.py).
UNDOCUMENTED = "undocumented"

#: A vendor stricter than its row (matrix_terms.STRICTER_THAN_CLAIMED): shown, never "agrees", not failing.
STRICTER = "stricter-than-claimed"

#: Claim bases a documentation-silent reading cannot contradict: each was read from the
#: vendor's source or watched on a running agent, which is more than the docs say.
_OUTRANKS_DOCS = (matrix_terms.BASIS_LIVE, matrix_terms.BASIS_LIVE_PARTIAL, matrix_terms.BASIS_SOURCE)

#: Measured field -> the matrix cell key it corresponds to, derived from the cell's own
#: vocabulary (matrix_terms.CLAIM_FIELDS) rather than a hand-maintained partial table --
#: adding a claim field there is what makes it comparable here too, by construction. The
#: one rename: the "transform" trial measures the same claim the cell spells "rewrite".
_FIELD_ALIAS = {"transform": matrix_terms.CLAIM_REWRITE}


def _cell_key(field):
    field = _FIELD_ALIAS.get(field, field)
    return field if field in matrix_terms.CLAIM_FIELDS else None


def diff_against_matrix(results, event=contract.PRE_TOOL):
    """Measured vs asserted, per field. The point of the whole exercise.

    Agreement is not the interesting outcome -- it just means the row was right. A
    disagreement means either the matrix overclaims (a policy that silently fails) or
    underclaims (a capability being left on the table). A recognised field the cell simply
    does not carry (`silence_means` on a row that has never measured it) is `unasserted`,
    not a disagreement -- absence is not a claim (task 3, 2026-09-07). A field the matrix
    has no home for at all (`baseline_ok`, a run-health check, not a vendor claim) is
    `unrecorded`. The reference's `undocumented` against a claim read from source or
    watched live is `docs-silent`: silence in the docs is no evidence against either. A vendor
    that fails closed where its row claims `open` is `stricter-than-claimed`.
    """
    agent, event = results[0]["agent"], results[0].get("event", event)
    cell = matrix.capability(agent, event)
    rows = []
    for r in results:
        ((field, measured),) = r["measured"].items()
        key = _cell_key(field)
        if key is None:
            status, claimed = "unrecorded", None
        elif key not in cell:
            status, claimed = "unasserted", None
        else:
            claimed = cell[key]
            status = "agrees" if claimed == measured else "DISAGREES"
            if (key, claimed, measured) in matrix_terms.STRICTER_THAN_CLAIMED:
                status = STRICTER
            if measured == UNDOCUMENTED and _outranks_docs(agent, event, key):
                status = "docs-silent"
        rows.append({"trial": r["trial"], "field": field, "measured": measured, "asserted": claimed, "status": status})
    return rows


def _outranks_docs(agent, event, key):
    row = matrix.MATRIX.get(agent)
    return bool(row) and matrix_evidence.claim_basis(row, event, key) in _OUTRANKS_DOCS


def as_report(results, *, version=None, reporter=None, notes=None, today=None):
    """A submittable evidence report from a set of trial results.

    The basis is derived from the driver, never chosen by the caller: a run against the
    reference is documentation and says so. evidence_report.validate() enforces the same
    rule independently, so a hand-edited report cannot claim more than it earned. `event`
    is likewise read off the trials rather than passed in, so a report says which gate it
    measured and cannot be merged into a claim about a different one by accident. A run
    against the recorded driver reports what the *recording* witnessed, not a fresh basis:
    it carries `recorded_version` so evidence_report.validate() can refuse a `version` the
    recording never ran against.
    """
    driver = results[0]["driver"]
    measured = {}
    for r in results:
        measured.update(r["measured"])
    if driver == evidence_report.RECORDED_DRIVER:
        report = _recorded_report(results, measured, today=today)
    else:
        report = {
            "report_version": evidence_report.REPORT_VERSION,
            "agent": results[0]["agent"],
            "basis": "vendor-docs" if driver == evidence_report.REFERENCE_DRIVER else "live-run-partial",
            "date": (today or date.today()).isoformat(),
            "driver": "reference" if driver == evidence_report.REFERENCE_DRIVER else "real-agent",
            "experiments": measured,
            "platform": sys.platform,
        }
    report["event"] = results[0]["event"]
    for key, value in (("version", version), ("reporter", reporter), ("notes", notes)):
        if value:
            report[key] = value
    return evidence_report.validate(report)


def _recorded_report(results, measured, *, today=None):
    """The report shape for a replayed recording: same basis family the recording earned."""
    outcome = results[0]["outcome"]
    from . import experiment  # noqa: PLC0415 -- avoids a load-time cycle with experiment.py's own import of this module

    fully_covered = set(outcome.get("recorded_events") or ()) >= set(experiment.EVENTS)
    return {
        "report_version": evidence_report.REPORT_VERSION,
        "agent": results[0]["agent"],
        "basis": "live-run" if fully_covered else "live-run-partial",
        "date": (today or date.today()).isoformat(),
        "driver": evidence_report.RECORDED_DRIVER,
        "recorded_version": outcome["recorded_version"],
        "experiments": measured,
        "platform": sys.platform,
    }


def emit(args, gates, driver):
    """Print one or more gates' results as `args` asks; non-zero when a table shows a disagreement."""
    if args.report:
        reports = [as_report(r, version=args.agent_version, reporter=args.reporter) for r in gates]
        print(json.dumps(reports[0] if len(reports) == 1 else reports, indent=2))
        return 0
    if args.json:
        print(json.dumps([r for results in gates for r in results], indent=2))
        return 0
    status = 0
    for index, results in enumerate(gates):
        if index:
            print()
        status |= render(results, agent=args.agent, event=results[0]["event"], driver=driver)
    return status


def render(results, *, agent, event, driver):
    """The human table: measured beside asserted, disagreements named."""
    print("agent: %s   event: %s   driver: %s\n" % (agent, event, driver))
    print("%-10s %-20s %-14s %-14s %s" % ("trial", "field", "measured", "asserted", "status"))
    disagreements = 0
    for r, d in zip(results, diff_against_matrix(results), strict=True):
        disagreements += d["status"] == "DISAGREES"
        print(
            "%-10s %-20s %-14s %-14s %s" % (r["trial"], d["field"], str(d["measured"]), str(d["asserted"]), d["status"])
        )
    print()
    for r in results:
        print("  %-10s %s" % (r["trial"], r["reading"]))
    statuses = {d["status"] for d in diff_against_matrix(results)}
    if STRICTER in statuses:
        print("\n%s: the vendor failed closed where the matrix claims only fail open. Not a failure." % STRICTER)
    if "docs-silent" in statuses:
        print(
            "\ndocs-silent: the documentation does not say; the matrix's claim rests on a vendor-source or live-run record."
        )
    if disagreements:
        print("\n%d disagreement(s): the matrix and this agent do not match." % disagreements)
    # Non-zero on disagreement, or the verb reports a mismatch and still tells its caller it
    # succeeded -- the exact shape this probe exists to catch in other people's tooling.
    return 1 if disagreements else 0
