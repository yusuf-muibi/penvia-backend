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


def test_income_accumulates_savings_across_months(client, auth):
    set_income(client, auth, 100000)
    body = set_income(client, auth, 50000).get_json()
    assert body["current_savings"] == 30000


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
