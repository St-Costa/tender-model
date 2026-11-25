"""German change-order corpora: one list of files and years for every script.

Four scripts used to list the files by hand, and the corpus stopped at
2025 while the Swedish lists ran to the current week. Add a year here and
in the two fetch scripts' RANGES (scripts/fetch_deu_awards.py,
scripts/fetch_deu_modifs.py); nothing else needs to change.
"""

from __future__ import annotations

# Award years of the analysis (bulk packs for 2022-2023, search API after).
YEARS = ("2022", "2023", "2024", "2025", "2026")
# eForms award notices from the search API (late October 2023 on).
AWARD_FILES = (
    "DEU-awards-2023q4.json",
    "DEU-awards-2024.json",
    "DEU-awards-2025.json",
    "DEU-awards-2026.json",
)
# eForms modification notices from the search API (F20 ones come from the bulk packs).
MODIF_FILES = (
    "DEU-modif-2023q4.json",
    "DEU-modif-2024.json",
    "DEU-modif-2025.json",
    "DEU-modif-2026.json",
)
