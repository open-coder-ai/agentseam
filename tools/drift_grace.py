"""How long the watcher lets a newer release pass before asking for new evidence.

Vendors ship every day or two, so asking on every release would leave no issue closable. This
is a decision about asking only: `agentseam.staleness` still calls such a row drifted.
"""

from __future__ import annotations

from agentseam import staleness

#: A drifted row asks for nothing until its evidence is older than this, within one major version.
GRACE_DAYS = 30


def grace_left(row):
    """Days of grace a drifted row has left, or None: not drifted, undated, past the grace,
    or a new major version has shipped."""
    age = row.get("age_days")
    if row["verdict"] != staleness.DRIFTED or age is None or age > GRACE_DAYS:
        return None
    recorded = staleness.parse_version(row["recorded_version"])
    current = staleness.parse_version(row["current_version"])
    return None if recorded[0] != current[0] else GRACE_DAYS - age
