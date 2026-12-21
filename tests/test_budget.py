from datetime import datetime
from decimal import Decimal

import pytest

from app import budget
from app.models import Income, Spending


def set_income(client, auth, income=100000):
    return client.post("/api/v1/income", json={"income": income}, headers=auth)


def spend(client, auth, category, amount, **extra):
    return client.post("/api/v1/spending", json={"category": category, "spending": amount, **extra}, headers=auth)


def test_income_splits_into_savings_essentials_and_wants(client, auth):
    body = set_income(client, auth).get_json()
    assert body["current_savings"] == 20000
    assert body["remaining_essentials"] == 40000
    assert body["remaining_wants"] == 24000
    assert body["previous_balance"] == 16000


def test_income_accumulates_savings_across_months(client, auth, monkeypatch):
    monkeypatch.setattr(budget, "month_start", lambda: datetime(2026, 11, 1))
    set_income(client, auth, 100000)
    monkeypatch.setattr(budget, "month_start", lambda: datetime(2026, 12, 1))
    body = set_income(client, auth, 50000).get_json()
    assert body["current_savings"] == 30000


def test_repeating_income_in_a_month_does_not_add_savings_twice(client, auth):
    first = set_income(client, auth, 100000).get_json()
    second = set_income(client, auth, 100000).get_json()
    assert first == second
    assert second["current_savings"] == 20000
    assert Income.query.count() == 1


def test_correcting_income_in_a_month_replaces_it(client, auth):
    set_income(client, auth, 100000)
    assert set_income(client, auth, 50000).get_json()["current_savings"] == 10000


@pytest.mark.parametrize("income", [0.01, 0.07, 100.01, 33333.33, 250000.55])
def test_the_split_always_adds_up_to_the_income(client, auth, income):
    body = set_income(client, auth, income).get_json()
    parts = ("current_savings", "remaining_essentials", "remaining_wants", "previous_balance")
    assert sum(Decimal(str(body[p])) for p in parts) == Decimal(str(income))


def test_amounts_are_exact(client, auth):
    set_income(client, auth)
    for _ in range(10):
        spend(client, auth, "wants", 0.1)
    body = client.get("/api/v1/budget_limit", headers=auth).get_json()
    assert body["total_wants_spending"] == 1
    assert Spending.query.first().amount == Decimal("0.10")


def test_amounts_with_fractions_of_a_kobo_are_refused(client, auth):
    assert set_income(client, auth, 100.005).status_code == 400
    set_income(client, auth)
    assert spend(client, auth, "wants", 1.999).status_code == 400
    assert spend(client, auth, "wants", 1e30).status_code == 400


def test_income_validation(client, auth):
    for bad in (0, -5, "100", None, True):
        assert client.post("/api/v1/income", json={"income": bad}, headers=auth).status_code == 400


def test_spending_requires_income_first(client, auth):
    assert spend(client, auth, "wants", 100).status_code == 400


def test_spending_within_limit_is_saved(client, auth):
    set_income(client, auth)
    assert spend(client, auth, "essentials", 10000, description="rent").status_code == 200
    body = client.get("/api/v1/budget_limit", headers=auth).get_json()
    assert body["total_essentials_spending"] == 10000
    assert body["total_wants_spending"] == 0
    assert body["essentials_exceeded"] is False


def test_spending_validation(client, auth):
    set_income(client, auth)
    assert spend(client, auth, "travel", 10).status_code == 400
    assert spend(client, auth, "wants", -1).status_code == 400
    assert spend(client, auth, "wants", "ten").status_code == 400
    assert client.post("/api/v1/spending", json={}, headers=auth).status_code == 400


def test_spending_over_limit_warns_until_confirmed(client, auth):
    set_income(client, auth)  # wants limit is 24000
    spend(client, auth, "wants", 20000)
    warning = spend(client, auth, "wants", 5000)
    assert warning.status_code == 400
    assert warning.get_json()["budget_limit"] == 24000
    assert warning.get_json()["spent_so_far"] == 20000
    assert spend(client, auth, "wants", 5000, confirm=True).status_code == 200
    body = client.get("/api/v1/budget_limit", headers=auth).get_json()
    assert body["wants_exceeded"] is True


def test_budget_limit_with_no_spending_does_not_crash(client, auth):
    set_income(client, auth)
    body = client.get("/api/v1/budget_limit", headers=auth).get_json()
    assert body["total_essentials_spending"] == 0
    assert body["total_wants_spending"] == 0
