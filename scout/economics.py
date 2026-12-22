"""Consumer unit economics with explicit, separately named lifetime-value definitions."""

from __future__ import annotations

import math
from dataclasses import dataclass

from pydantic import BaseModel, ConfigDict, Field

FORMULAS: list[tuple[str, str]] = [
    ("Gross profit per order", "Average order value × gross margin %"),
    ("Contribution per order", "Gross profit per order − variable cost per order (fulfilment, payments, commission)"),
    ("Contribution margin %", "Contribution per order ÷ average order value"),
    ("Orders per customer (derived)", "(1 − rⁿ) ÷ (1 − r), where r = repeat rate after each order and n = maximum orders in the period"),
    ("Revenue LTV", "Average order value × orders per customer. Not profit; never compare this with CAC."),
    ("Gross profit LTV", "Average order value × gross margin % × orders per customer over the period"),
    ("Contribution profit LTV", "Contribution per order × orders per customer. This is the figure used for LTV:CAC."),
    ("LTV:CAC", "Contribution profit LTV ÷ customer acquisition cost"),
    ("Orders to pay back", "Customer acquisition cost ÷ contribution per order, rounded up"),
    ("Payback period (months)", "(Orders to pay back − 1) × average months between orders; the first order is month 0"),
]


class EconomicsInputs(BaseModel):
    model_config = ConfigDict(extra="forbid")

    aov: float = Field(gt=0, le=1_000_000, description="Average order value, ₹")
    gross_margin_pct: float = Field(ge=0, le=100)
    variable_cost_per_order: float = Field(ge=0, le=1_000_000, description="₹ per order after gross margin")
    cac: float = Field(ge=0, le=10_000_000, description="Blended customer acquisition cost, ₹")
    period_months: int = Field(default=12, ge=1, le=60)
    orders_mode: str = Field(default="direct", pattern="^(direct|repeat)$")
    orders_per_customer: float = Field(default=1, ge=1, le=1000)
    repeat_rate_pct: float = Field(default=0, ge=0, le=100)
    max_orders: int = Field(default=12, ge=1, le=1000)


@dataclass(frozen=True)
class EconomicsResult:
    orders_per_customer: float
    gross_profit_per_order: float
    contribution_per_order: float
    contribution_margin_pct: float
    revenue_ltv: float
    gross_profit_ltv: float
    contribution_ltv: float
    ltv_to_cac: float | None
    net_value_per_customer: float
    orders_to_payback: int | None
    payback_months: float | None
    pays_back_in_period: bool


def orders_from_repeat(repeat_rate_pct: float, max_orders: int) -> float:
    """Expected orders when a customer returns with probability r after every order, capped at n orders."""
    r = repeat_rate_pct / 100
    if r >= 1:
        return float(max_orders)
    return (1 - r**max_orders) / (1 - r)


def calculate(inputs: EconomicsInputs) -> EconomicsResult:
    orders = inputs.orders_per_customer if inputs.orders_mode == "direct" else orders_from_repeat(inputs.repeat_rate_pct, inputs.max_orders)
    gross = inputs.aov * inputs.gross_margin_pct / 100
    contribution = gross - inputs.variable_cost_per_order
    contribution_ltv = contribution * orders

    orders_needed: int | None = None
    months: float | None = None
    within = False
    if inputs.cac == 0:
        orders_needed, months, within = 0, 0.0, True
    elif contribution > 0:
        orders_needed = math.ceil(round(inputs.cac / contribution, 9))
        months = (orders_needed - 1) * inputs.period_months / orders
        within = contribution_ltv >= inputs.cac

    return EconomicsResult(
        orders_per_customer=orders,
        gross_profit_per_order=gross,
        contribution_per_order=contribution,
        contribution_margin_pct=contribution / inputs.aov * 100,
        revenue_ltv=inputs.aov * orders,
        gross_profit_ltv=gross * orders,
        contribution_ltv=contribution_ltv,
        ltv_to_cac=contribution_ltv / inputs.cac if inputs.cac else None,
        net_value_per_customer=contribution_ltv - inputs.cac,
        orders_to_payback=orders_needed,
        payback_months=months,
        pays_back_in_period=within,
    )


def sensitivity(inputs: EconomicsInputs, cac_values: list[float], order_values: list[float]) -> list[list[float | None]]:
    """LTV:CAC grid; rows are CAC values, columns are orders per customer."""
    grid = []
    for cac in cac_values:
        row = []
        for orders in order_values:
            case = inputs.model_copy(update={"cac": cac, "orders_mode": "direct", "orders_per_customer": orders})
            row.append(calculate(case).ltv_to_cac)
        grid.append(row)
    return grid
