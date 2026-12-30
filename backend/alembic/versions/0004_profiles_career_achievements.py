"""player profile fields, transfer club names, statistics extras (nullable club), player_achievements

Revision ID: 0004
Revises: 0003
"""

import sqlalchemy as sa
from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None

CATEGORIES = ("league_title", "champions_league", "domestic_cup", "international_trophy", "individual_award", "golden_boot", "ballon_dor", "player_of_the_season", "national_team", "record")


def upgrade() -> None:
    # players
    op.add_column("players", sa.Column("full_name", sa.String(200)))
    op.add_column("players", sa.Column("nickname", sa.String(80)))
    op.add_column("players", sa.Column("shirt_number", sa.SmallInteger()))
    op.create_check_constraint("ck_players_shirt_number_range", "players", "shirt_number IS NULL OR shirt_number BETWEEN 1 AND 99")

    # transfers: club names as text, one row per event
    op.add_column("transfers", sa.Column("from_club_name", sa.String(160), nullable=False, server_default=""))
    op.add_column("transfers", sa.Column("to_club_name", sa.String(160), nullable=False, server_default=""))
    op.create_unique_constraint("uq_transfers_event", "transfers", ["player_id", "transfer_date", "from_club_name", "to_club_name"])

    # player_statistics: club may be untracked (name only); extra event columns, all nullable
    op.alter_column("player_statistics", "club_id", existing_type=sa.Integer(), nullable=True)
    op.add_column("player_statistics", sa.Column("club_name", sa.String(160)))
    for col, typ in (("yellow_cards", sa.Integer()), ("red_cards", sa.Integer()), ("clean_sheets", sa.Integer()), ("rating", sa.Float())):
        op.add_column("player_statistics", sa.Column(col, typ))
    op.add_column("player_statistics", sa.Column("is_international", sa.Boolean(), nullable=False, server_default=sa.false()))
    op.drop_constraint("uq_player_statistics_grain", "player_statistics", type_="unique")
    op.create_unique_constraint("uq_player_statistics_grain", "player_statistics", ["player_id", "season_id", "club_id", "club_name", "competition"], postgresql_nulls_not_distinct=True)
    op.create_check_constraint("ck_player_statistics_club_known_by_id_or_name", "player_statistics", "club_id IS NOT NULL OR club_name IS NOT NULL")
    op.create_check_constraint("ck_player_statistics_rating_range", "player_statistics", "rating IS NULL OR rating BETWEEN 0 AND 10")
    op.create_check_constraint("ck_player_statistics_yellow_non_negative", "player_statistics", "yellow_cards IS NULL OR yellow_cards >= 0")
    op.create_check_constraint("ck_player_statistics_red_non_negative", "player_statistics", "red_cards IS NULL OR red_cards >= 0")
    op.create_check_constraint("ck_player_statistics_clean_sheets_non_negative", "player_statistics", "clean_sheets IS NULL OR clean_sheets >= 0")

    op.create_table(
        "player_achievements",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("player_id", sa.Integer(), sa.ForeignKey("players.id", ondelete="CASCADE"), nullable=False),
        sa.Column("category", sa.String(24), nullable=False),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("season", sa.String(16), nullable=False, server_default=""),
        sa.Column("team", sa.String(160), nullable=False, server_default=""),
        sa.Column("count", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("detail", sa.String(500)),
        sa.Column("reference_url", sa.String(500)),
        sa.Column("as_of", sa.Date(), nullable=False),
        sa.Column("source_id", sa.Integer(), sa.ForeignKey("data_sources.id")),
        sa.Column("data_label", sa.String(24), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("player_id", "category", "title", "season", "team", name="uq_player_achievements_item"),
        sa.CheckConstraint("category IN (" + ", ".join(f"'{c}'" for c in CATEGORIES) + ")", name="ck_player_achievements_category_valid"),
        sa.CheckConstraint("count >= 1", name="ck_player_achievements_count_positive"),
        sa.CheckConstraint("data_label IN ('DEMO', 'HISTORICAL_DATASET', 'VERIFIED_API', 'AI_ESTIMATE')", name="ck_player_achievements_label_valid"),
    )
    op.create_index("ix_player_achievements_player", "player_achievements", ["player_id"])


def downgrade() -> None:
    op.drop_table("player_achievements")
    for name in ("clean_sheets_non_negative", "red_non_negative", "yellow_non_negative", "rating_range", "club_known_by_id_or_name"):
        op.drop_constraint(f"ck_player_statistics_{name}", "player_statistics", type_="check")
    op.drop_constraint("uq_player_statistics_grain", "player_statistics", type_="unique")
    op.execute("DELETE FROM player_statistics WHERE club_id IS NULL")
    op.create_unique_constraint("uq_player_statistics_grain", "player_statistics", ["player_id", "season_id", "club_id", "competition"])
    for c in ("is_international", "rating", "clean_sheets", "red_cards", "yellow_cards", "club_name"):
        op.drop_column("player_statistics", c)
    op.alter_column("player_statistics", "club_id", existing_type=sa.Integer(), nullable=False)
    op.drop_constraint("uq_transfers_event", "transfers", type_="unique")
    op.drop_column("transfers", "to_club_name")
    op.drop_column("transfers", "from_club_name")
    op.drop_constraint("ck_players_shirt_number_range", "players", type_="check")
    for c in ("shirt_number", "nickname", "full_name"):
        op.drop_column("players", c)
