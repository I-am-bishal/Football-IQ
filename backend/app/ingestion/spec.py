"""The canonical Football IQ CSV format: column lists, accepted values and sanity ranges.

Every limit here is a data-quality rule, not a modelling choice: a row outside these ranges is far more
likely to be a data-entry or unit error than a real observation, so it is rejected (with the reason recorded).
"""

from __future__ import annotations

from datetime import date

# --- files and columns -------------------------------------------------------------------------------------
CLUBS_REQUIRED = ("club_name", "league_name", "league_country")
CLUBS_OPTIONAL = ("source_club_id",)

PLAYERS_REQUIRED = ("source_player_id", "name", "date_of_birth", "nationality", "position", "club_name", "league_name", "league_country")
PLAYERS_OPTIONAL = ("position_group", "foot", "height_cm", "contract_expires", "image_url", "full_name", "nickname", "shirt_number")

VALUATIONS_REQUIRED = ("source_player_id", "valuation_date", "value_eur")
VALUATIONS_OPTIONAL = ("club_name",)

STATISTICS_REQUIRED = ("source_player_id", "season", "club_name", "competition", "appearances", "minutes", "goals", "assists")
STATISTICS_OPTIONAL = ("xg", "xa", "key_passes", "pass_pct", "tackles", "interceptions", "yellow_cards", "red_cards", "clean_sheets", "rating", "is_international")

TRANSFERS_REQUIRED = ("source_player_id", "transfer_date")
TRANSFERS_OPTIONAL = ("from_club_name", "to_club_name", "fee_eur", "type")

# The achievement categories the app shows. `as_of` (the date the source was checked) is mandatory: nothing is shown without a source and a date.
ACHIEVEMENT_CATEGORIES = (
    "league_title", "champions_league", "domestic_cup", "international_trophy", "individual_award",
    "golden_boot", "ballon_dor", "player_of_the_season", "national_team", "record",
)
ACHIEVEMENTS_REQUIRED = ("source_player_id", "category", "title", "as_of")
ACHIEVEMENTS_OPTIONAL = ("season", "team", "count", "detail", "reference_url")

FILE_COLUMNS = {
    "clubs": (CLUBS_REQUIRED, CLUBS_OPTIONAL),
    "players": (PLAYERS_REQUIRED, PLAYERS_OPTIONAL),
    "valuations": (VALUATIONS_REQUIRED, VALUATIONS_OPTIONAL),
    "statistics": (STATISTICS_REQUIRED, STATISTICS_OPTIONAL),
    "transfers": (TRANSFERS_REQUIRED, TRANSFERS_OPTIONAL),
    "achievements": (ACHIEVEMENTS_REQUIRED, ACHIEVEMENTS_OPTIONAL),
}

# Text that means "this value is unknown". Unknown is stored as NULL, never as zero.
NULL_TOKENS = frozenset({"", "na", "n/a", "nan", "null", "none", "-", "--", "?", "unknown"})

# --- positions ---------------------------------------------------------------------------------------------
POSITION_GROUPS: dict[str, str] = {
    "goalkeeper": "GK",
    "defender": "DEF", "centre-back": "DEF", "center-back": "DEF", "left-back": "DEF", "right-back": "DEF",
    "sweeper": "DEF", "wing-back": "DEF", "left wing-back": "DEF", "right wing-back": "DEF",
    "midfield": "MID", "midfielder": "MID", "defensive midfield": "MID", "central midfield": "MID",
    "attacking midfield": "MID", "left midfield": "MID", "right midfield": "MID",
    "attack": "FWD", "forward": "FWD", "striker": "FWD", "centre-forward": "FWD", "center-forward": "FWD",
    "second striker": "FWD", "left winger": "FWD", "right winger": "FWD", "winger": "FWD",
}
VALID_GROUPS = frozenset({"GK", "DEF", "MID", "FWD"})
FEET = {"left": "Left", "right": "Right", "both": "Both"}

# --- sanity ranges -----------------------------------------------------------------------------------------
MIN_BIRTH_YEAR = 1950
MIN_PLAYER_AGE = 15           # youngest age at which a professional record is plausible
MAX_PLAYER_AGE = 50
MIN_VALUATION_AGE = 14        # a valuation dated before the player was 14 is a date error
HEIGHT_RANGE = (140, 220)     # outside -> height dropped (warning), the player row is kept
MAX_VALUE_EUR = 500_000_000   # above this is a unit error (record transfer fees are ~200M)
SUSPICIOUSLY_SMALL_VALUE = 10_000  # accepted but counted as a warning (likely entered in millions)
MIN_VALUATION_DATE = date(1990, 1, 1)
CONTRACT_RANGE = (date(1990, 1, 1), date(2100, 1, 1))

MAX_MINUTES = 6000            # a season across all competitions
MAX_APPEARANCES = 80
MAX_GOALS = 100
MAX_ASSISTS = 80
MAX_MINUTES_PER_APPEARANCE = 120   # 90 + extra time; more means minutes and appearances disagree
MAX_XG = 100.0
MAX_YELLOWS = 100             # per season row
MAX_REDS = 20
MAX_CLEAN_SHEETS = 80
MAX_FEE_EUR = 500_000_000
FIRST_TRANSFER_DATE = date(1990, 1, 1)
MIN_TRANSFER_AGE = 6          # academy moves at 10-13 are real history; younger means a date error
MAX_ACHIEVEMENT_COUNT = 100

SEASON_PATTERN = r"^(\d{4})/(\d{2})$"

# --- upload limits -----------------------------------------------------------------------------------------
MAX_ROWS_PER_FILE = 2_000_000
MAX_REJECT_SAMPLES = 1000     # rejected rows kept in the run report (counts are always exact)
