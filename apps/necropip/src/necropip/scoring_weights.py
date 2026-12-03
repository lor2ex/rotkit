"""Scoring weights for necropip."""

from __future__ import annotations

# Months since last release: ramp 0 pts at <=12 months to 35 pts at >=48 months
MONTHS_SINCE_LO = 12
MONTHS_SINCE_HI = 48
MONTHS_SINCE_MAX_PTS = 35.0

# Inactive classifier: +30
INACTIVE_PTS = 30.0

# Yanked pinned version: +20
YANKED_PTS = 20.0

# Known vulnerabilities: +12 each, capped at +36
VULN_PER_ISSUE = 12.0
VULN_MAX_PTS = 36.0

# Major versions behind: +8 each, capped at +16
MAJORS_BEHIND_PER = 8.0
MAJORS_BEHIND_MAX_PTS = 16.0

# Curated replacements
REPLACEMENT_ABANDONED_PTS = 40.0
REPLACEMENT_RENAMED_PTS = 25.0
REPLACEMENT_STDLIB_PTS = 10.0
