"""
NTC (new-to-credit) persona definitions for deterministic mock financial data.

Each phone number maps to exactly one persona via a stable hash — the same number
always produces the same spending profile, which keeps demos and score history coherent.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

IncomeModel = Literal["fixed_salary", "gig", "irregular"]


@dataclass(frozen=True)
class PersonaConfig:
    """Parameterized spending profile for a graduate archetype."""

    id: str
    label: str
    description: str
    initial_balance: int
    income_model: IncomeModel
    monthly_salary: int
    salary_day: int | None
    # Probability (0–1) of skipping salary in a given month — used for irregular profiles
    salary_skip_probability: float
    # Multiplier range applied to monthly_salary for gig/irregular credits
    income_variance: tuple[float, float]
    gig_credits_per_month: tuple[int, int]
    rent: int
    rent_day: int
    utilities: int
    emi: int
    groceries_weekly: int
    food_delivery_per_month: int
    shopping_per_month: int
    transport_per_month: int
    recharge_per_month: int
    friends_transfer_per_month: int


PERSONAS: dict[str, PersonaConfig] = {
    "steady_salaried": PersonaConfig(
        id="steady_salaried",
        label="Steady Salaried Graduate",
        description="Fixed monthly salary, on-time rent and utilities, moderate discretionary spend.",
        initial_balance=12_000,
        income_model="fixed_salary",
        monthly_salary=35_000,
        salary_day=1,
        salary_skip_probability=0.0,
        income_variance=(1.0, 1.0),
        gig_credits_per_month=(0, 0),
        rent=8_000,
        rent_day=5,
        utilities=1_500,
        emi=0,
        groceries_weekly=1_200,
        food_delivery_per_month=4,
        shopping_per_month=2,
        transport_per_month=6,
        recharge_per_month=1,
        friends_transfer_per_month=2,
    ),
    "frugal_saver": PersonaConfig(
        id="frugal_saver",
        label="Frugal Saver",
        description="Consistent salary with minimal discretionary spending and a healthy balance cushion.",
        initial_balance=28_000,
        income_model="fixed_salary",
        monthly_salary=28_000,
        salary_day=1,
        salary_skip_probability=0.0,
        income_variance=(1.0, 1.0),
        gig_credits_per_month=(0, 0),
        rent=6_500,
        rent_day=3,
        utilities=1_200,
        emi=2_000,
        groceries_weekly=900,
        food_delivery_per_month=1,
        shopping_per_month=1,
        transport_per_month=4,
        recharge_per_month=1,
        friends_transfer_per_month=1,
    ),
    "high_spender": PersonaConfig(
        id="high_spender",
        label="High Spender",
        description="Healthy income but frequent discretionary splurges; balance often dips near month-end.",
        initial_balance=5_000,
        income_model="fixed_salary",
        monthly_salary=45_000,
        salary_day=1,
        salary_skip_probability=0.0,
        income_variance=(1.0, 1.0),
        gig_credits_per_month=(0, 0),
        rent=12_000,
        rent_day=7,
        utilities=2_000,
        emi=3_500,
        groceries_weekly=1_500,
        food_delivery_per_month=18,
        shopping_per_month=8,
        transport_per_month=10,
        recharge_per_month=2,
        friends_transfer_per_month=4,
    ),
    "gig_worker": PersonaConfig(
        id="gig_worker",
        label="Gig Worker",
        description="Irregular project-based income with variable credits and higher mobility spend.",
        initial_balance=8_000,
        income_model="gig",
        monthly_salary=18_000,
        salary_day=None,
        salary_skip_probability=0.0,
        income_variance=(0.6, 1.4),
        gig_credits_per_month=(2, 5),
        rent=7_000,
        rent_day=8,
        utilities=1_300,
        emi=0,
        groceries_weekly=1_000,
        food_delivery_per_month=8,
        shopping_per_month=3,
        transport_per_month=14,
        recharge_per_month=2,
        friends_transfer_per_month=3,
    ),
    "irregular_income": PersonaConfig(
        id="irregular_income",
        label="Irregular Income",
        description="Sporadic salary credits and uneven cash flow — common for contract or startup roles.",
        initial_balance=6_500,
        income_model="irregular",
        monthly_salary=32_000,
        salary_day=1,
        salary_skip_probability=0.25,
        income_variance=(0.5, 1.1),
        gig_credits_per_month=(0, 0),
        rent=9_000,
        rent_day=10,
        utilities=1_600,
        emi=1_500,
        groceries_weekly=1_100,
        food_delivery_per_month=6,
        shopping_per_month=4,
        transport_per_month=8,
        recharge_per_month=2,
        friends_transfer_per_month=3,
    ),
}

PERSONA_ORDER: list[str] = list(PERSONAS.keys())
