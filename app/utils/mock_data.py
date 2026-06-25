"""
Deterministic mock UPI + bank transaction generator for NTC users.

Phone numbers map to fixed personas (see personas.py). Running balances are simulated
so summary metrics — especially avg_monthly_balance — reflect actual transaction flow.
"""

from __future__ import annotations

import hashlib
import random
from calendar import monthrange
from collections import defaultdict
from datetime import datetime, timedelta
from typing import Any

from app.utils.personas import PERSONAS, PERSONA_ORDER, PersonaConfig

# Indian UPI handle suffixes for realistic mock payees
_UPI_HANDLES = ("paytm", "ybl", "okaxis", "oksbi", "axl", "ibl")


def normalize_phone(phone_number: str) -> str:
    """Strip formatting; keep last 10 digits for Indian numbers when possible."""
    digits = "".join(ch for ch in phone_number if ch.isdigit())
    if len(digits) >= 10:
        return digits[-10:]
    return digits or phone_number.strip()


def _stable_seed(phone_number: str) -> int:
    """Session-independent seed so the same phone always gets the same persona and data."""
    normalized = normalize_phone(phone_number)
    digest = hashlib.sha256(normalized.encode("utf-8")).hexdigest()
    return int(digest[:16], 16)


def get_persona_for_phone(phone_number: str) -> PersonaConfig:
    """Return the persona assigned to this phone number."""
    seed = _stable_seed(phone_number)
    persona_id = PERSONA_ORDER[seed % len(PERSONA_ORDER)]
    return PERSONAS[persona_id]


def _rng_for_phone(phone_number: str, assessment_salt: str | None = None) -> random.Random:
    """
    Build a RNG for transaction generation.

    Persona mapping uses only the phone. When *assessment_salt* is provided, spending
    patterns shift per assessment so repeat scores aren't identical clones.
    """
    seed = _stable_seed(phone_number)
    if assessment_salt:
        extra = int(hashlib.sha256(assessment_salt.encode("utf-8")).hexdigest()[:16], 16)
        seed ^= extra
    return random.Random(seed)


def _add_months(base: datetime, month_offset: int) -> datetime:
    """Shift *base* forward by *month_offset* calendar months."""
    month_index = base.month - 1 + month_offset
    year = base.year + month_index // 12
    month = month_index % 12 + 1
    day = min(base.day, monthrange(year, month)[1])
    return base.replace(year=year, month=month, day=day)


def _month_day(base_month: datetime, day: int) -> datetime:
    """Day-of-month within the same month as *base_month* (clamped to month length)."""
    day = max(1, min(day, monthrange(base_month.year, base_month.month)[1]))
    return base_month.replace(day=day, hour=0, minute=0, second=0, microsecond=0)


def _fake_upi(rng: random.Random, prefix: str) -> str:
    return f"{prefix}{rng.randint(10, 99)}@{rng.choice(_UPI_HANDLES)}"


def _txn(
    date: datetime,
    amount: int,
    trans_type: str,
    category: str,
    description: str,
    upi_id: str | None,
) -> dict[str, Any]:
    return {
        "date": date.strftime("%Y-%m-%d"),
        "amount": amount,
        "type": trans_type,
        "category": category,
        "description": description,
        "upi_id": upi_id,
    }


def _jitter_amount(rng: random.Random, base: int, spread: float = 0.12) -> int:
    """Apply small random variance around *base*."""
    low = int(base * (1 - spread))
    high = int(base * (1 + spread))
    return max(1, rng.randint(low, high))


def _generate_income_credits(
    persona: PersonaConfig,
    month_anchor: datetime,
    rng: random.Random,
) -> list[dict[str, Any]]:
    credits: list[dict[str, Any]] = []

    if persona.income_model == "fixed_salary":
        if rng.random() >= persona.salary_skip_probability:
            day = persona.salary_day or 1
            amount = _jitter_amount(rng, persona.monthly_salary, spread=0.03)
            credits.append(
                _txn(
                    _month_day(month_anchor, day),
                    amount,
                    "credit",
                    "salary",
                    "Salary Credit — NEFT",
                    None,
                )
            )
        return credits

    if persona.income_model == "gig":
        count = rng.randint(*persona.gig_credits_per_month)
        for _ in range(count):
            day = rng.randint(1, 28)
            factor = rng.uniform(*persona.income_variance)
            amount = max(3_000, int(persona.monthly_salary * factor))
            credits.append(
                _txn(
                    _month_day(month_anchor, day),
                    amount,
                    "credit",
                    "salary",
                    rng.choice(
                        [
                            "Freelance Payout — UPI",
                            "Project Milestone Credit",
                            "Gig Platform Settlement",
                            "Consulting Fee Received",
                        ]
                    ),
                    None,
                )
            )
        return credits

    # irregular — salary may be skipped; partial contract payouts fill some gaps
    if rng.random() >= persona.salary_skip_probability:
        day = persona.salary_day or rng.randint(1, 15)
        factor = rng.uniform(*persona.income_variance)
        amount = max(8_000, int(persona.monthly_salary * factor))
        credits.append(
            _txn(
                _month_day(month_anchor, day),
                amount,
                "credit",
                "salary",
                "Salary / Contract Credit",
                None,
            )
        )
    elif rng.random() < 0.55:
        day = rng.randint(10, 25)
        amount = _jitter_amount(rng, int(persona.monthly_salary * 0.35), 0.25)
        credits.append(
            _txn(
                _month_day(month_anchor, day),
                amount,
                "credit",
                "salary",
                "Partial Contract / Freelance Credit",
                None,
            )
        )
    return credits


def _generate_monthly_debits(
    persona: PersonaConfig,
    month_anchor: datetime,
    rng: random.Random,
) -> list[dict[str, Any]]:
    debits: list[dict[str, Any]] = []

    if persona.rent > 0:
        debits.append(
            _txn(
                _month_day(month_anchor, persona.rent_day),
                persona.rent,
                "debit",
                "rent",
                "Rent — UPI AutoPay",
                _fake_upi(rng, "landlord"),
            )
        )

    if persona.utilities > 0:
        debits.append(
            _txn(
                _month_day(month_anchor, 12),
                _jitter_amount(rng, persona.utilities, 0.08),
                "debit",
                "utilities",
                "Electricity + Internet Bill",
                _fake_upi(rng, "bescom"),
            )
        )

    if persona.emi > 0:
        debits.append(
            _txn(
                _month_day(month_anchor, 8),
                persona.emi,
                "debit",
                "emi",
                "Personal Loan EMI",
                None,
            )
        )

    # Weekly groceries (4 weeks)
    for week in range(4):
        debits.append(
            _txn(
                _month_day(month_anchor, min(28, 3 + week * 7)),
                _jitter_amount(rng, persona.groceries_weekly),
                "debit",
                "groceries",
                rng.choice(["BigBasket Order", "DMart Groceries", "Blinkit Essentials"]),
                _fake_upi(rng, "grocery"),
            )
        )

    for _ in range(persona.food_delivery_per_month):
        debits.append(
            _txn(
                _month_day(month_anchor, rng.randint(1, 28)),
                _jitter_amount(rng, 350, 0.35),
                "debit",
                "food",
                rng.choice(["Swiggy Order", "Zomato Delivery", "Zepto Cafe"]),
                _fake_upi(rng, "food"),
            )
        )

    for _ in range(persona.shopping_per_month):
        debits.append(
            _txn(
                _month_day(month_anchor, rng.randint(1, 28)),
                _jitter_amount(rng, 1_800, 0.45),
                "debit",
                "shopping",
                rng.choice(["Amazon Purchase", "Myntra Order", "Flipkart Pay"]),
                _fake_upi(rng, "shop"),
            )
        )

    for _ in range(persona.transport_per_month):
        debits.append(
            _txn(
                _month_day(month_anchor, rng.randint(1, 28)),
                _jitter_amount(rng, 180, 0.3),
                "debit",
                "transport",
                rng.choice(["Uber Ride", "Ola Trip", "Metro Recharge"]),
                _fake_upi(rng, "ride"),
            )
        )

    for _ in range(persona.recharge_per_month):
        debits.append(
            _txn(
                _month_day(month_anchor, rng.randint(1, 28)),
                _jitter_amount(rng, 299, 0.2),
                "debit",
                "recharge",
                "Mobile Recharge — Jio/Airtel",
                _fake_upi(rng, "recharge"),
            )
        )

    for _ in range(persona.friends_transfer_per_month):
        debits.append(
            _txn(
                _month_day(month_anchor, rng.randint(1, 28)),
                _jitter_amount(rng, 500, 0.5),
                "debit",
                "friends",
                "UPI Transfer to Friend",
                _fake_upi(rng, "friend"),
            )
        )

    return debits


def _generate_transactions(
    persona: PersonaConfig,
    phone_number: str,
    months: int,
    assessment_salt: str | None = None,
) -> list[dict[str, Any]]:
    rng = _rng_for_phone(phone_number, assessment_salt)
    start_date = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(
        days=months * 30
    )
    # Align generation anchor to the first of the month for cleaner salary/rent dates
    start_anchor = start_date.replace(day=1)

    transactions: list[dict[str, Any]] = []
    for month_offset in range(months):
        month_anchor = _add_months(start_anchor, month_offset)
        transactions.extend(_generate_income_credits(persona, month_anchor, rng))
        transactions.extend(_generate_monthly_debits(persona, month_anchor, rng))

    transactions.sort(key=lambda t: (t["date"], t["type"] == "credit"))
    return transactions


def _annotate_balances(
    transactions: list[dict[str, Any]], initial_balance: int
) -> tuple[list[dict[str, Any]], list[int]]:
    """Attach balance_after to each txn; return daily closing balances for metrics."""
    balance = initial_balance
    daily_closing: dict[str, int] = {}

    for txn in transactions:
        if txn["type"] == "credit":
            balance += txn["amount"]
        else:
            balance -= txn["amount"]
        txn["balance_after"] = max(balance, 0)
        daily_closing[txn["date"]] = txn["balance_after"]

    return transactions, list(daily_closing.values())


def _compute_summary(
    transactions: list[dict[str, Any]],
    persona: PersonaConfig,
    daily_balances: list[int],
) -> dict[str, Any]:
    credits = sum(t["amount"] for t in transactions if t["type"] == "credit")
    debits = sum(t["amount"] for t in transactions if t["type"] == "debit")

    discretionary_categories = {"food", "shopping", "friends", "entertainment"}
    discretionary_spend = sum(
        t["amount"] for t in transactions if t["type"] == "debit" and t["category"] in discretionary_categories
    )
    essential_categories = {"rent", "utilities", "emi", "groceries", "recharge"}
    essential_spend = sum(
        t["amount"] for t in transactions if t["type"] == "debit" and t["category"] in essential_categories
    )

    salary_credits = [t for t in transactions if t["category"] == "salary" and t["type"] == "credit"]
    months_with_salary = len({t["date"][:7] for t in salary_credits})
    total_months = len({t["date"][:7] for t in transactions}) or 1

    # Month-end balances for avg_monthly_balance
    month_end_balances: dict[str, int] = {}
    for txn in transactions:
        month_key = txn["date"][:7]
        month_end_balances[month_key] = txn.get("balance_after", persona.initial_balance)

    monthly_balances = list(month_end_balances.values()) or [persona.initial_balance]
    avg_monthly_balance = int(sum(monthly_balances) / len(monthly_balances))
    min_month_end_balance = min(monthly_balances)
    max_month_end_balance = max(monthly_balances)

    total_debits = debits or 1
    discretionary_ratio = round(discretionary_spend / total_debits, 3)
    savings_rate = round(max(0.0, (credits - debits) / credits), 3) if credits else 0.0

    return {
        "persona_id": persona.id,
        "persona_label": persona.label,
        "persona_description": persona.description,
        "total_credits": credits,
        "total_debits": debits,
        "avg_monthly_balance": avg_monthly_balance,
        "min_month_end_balance": min_month_end_balance,
        "max_month_end_balance": max_month_end_balance,
        "salary_credits_count": len(salary_credits),
        "months_with_salary": months_with_salary,
        "total_months": total_months,
        "salary_regularity": round(months_with_salary / total_months, 2),
        "discretionary_spend": discretionary_spend,
        "essential_spend": essential_spend,
        "discretionary_ratio": discretionary_ratio,
        "savings_rate": savings_rate,
        "initial_balance": persona.initial_balance,
    }


def generate_mock_transactions(
    phone_number: str,
    months: int = 8,
    assessment_salt: str | None = None,
) -> dict[str, Any]:
    """
    Generate realistic mock UPI + bank transactions for *phone_number*.

    The same phone always maps to the same persona. Pass *assessment_salt* to simulate
    month-to-month behavioral drift so consecutive assessments produce varied scores.
    """
    persona = get_persona_for_phone(phone_number)
    transactions = _generate_transactions(persona, phone_number, months, assessment_salt)

    # Per-assessment spending temperament (0.88–1.12) layered on persona baseline
    if assessment_salt:
        drift_rng = _rng_for_phone(phone_number, f"drift-{assessment_salt}")
        spend_factor = 0.88 + drift_rng.random() * 0.24
        for txn in transactions:
            if txn["type"] == "debit" and txn["category"] in {
                "food", "shopping", "friends", "transport"
            }:
                txn["amount"] = max(50, int(txn["amount"] * spend_factor))

    transactions, daily_balances = _annotate_balances(transactions, persona.initial_balance)
    summary = _compute_summary(transactions, persona, daily_balances)
    if assessment_salt:
        summary["assessment_salt"] = assessment_salt

    return {
        "phone_number": normalize_phone(phone_number),
        "persona_id": persona.id,
        "persona_label": persona.label,
        "persona_description": persona.description,
        "total_transactions": len(transactions),
        "summary": summary,
        "transactions": transactions,
    }


def get_persona_preview(phone_number: str) -> dict[str, Any]:
    """Lightweight persona lookup for demos and the /api/persona endpoint."""
    persona = get_persona_for_phone(phone_number)
    preview = generate_mock_transactions(phone_number)
    return {
        "phone_number": preview["phone_number"],
        "persona_id": persona.id,
        "persona_label": persona.label,
        "persona_description": persona.description,
        "income_model": persona.income_model,
        "monthly_salary_reference": persona.monthly_salary,
        "summary": preview["summary"],
        "sample_transactions": preview["transactions"][:5],
    }
