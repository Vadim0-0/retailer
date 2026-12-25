"""add rent validation constraints

Revision ID: af2e052ceb7d
Revises: b455b2173c43
Create Date: 2026-12-25 04:50:14.091330

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'af2e052ceb7d'
down_revision: Union[str, Sequence[str], None] = 'b455b2173c43'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_check_constraint(
        "ck_store_rent_principal",
        "stores",
        "rent_principal >= 0",
    )

    op.create_check_constraint(
        "ck_store_rent_penalty",
        "stores",
        "rent_penalty >= 0",
    )

    op.create_check_constraint(
        "ck_store_rent_penalty_bps",
        "stores",
        "rent_penalty_bps BETWEEN 0 AND 10000",
    )

    op.create_check_constraint(
        "ck_operation_rent_penalty_paid",
        "operations",
        """
        rent_penalty_paid IS NULL
        OR (
          type = 'rent'
          AND rent_penalty_paid BETWEEN 0 AND -amount
        )
        """,
    )


def downgrade() -> None:
    op.drop_constraint(
        "ck_operation_rent_penalty_paid",
        "operations",
        type_="check",
    )

    op.drop_constraint(
        "ck_store_rent_penalty_bps",
        "stores",
        type_="check",
    )

    op.drop_constraint(
        "ck_store_rent_penalty",
        "stores",
        type_="check",
    )

    op.drop_constraint(
        "ck_store_rent_principal",
        "stores",
        type_="check",
    )
