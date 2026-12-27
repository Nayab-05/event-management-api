"""Tests for successful operations and expected failures."""

from concurrent.futures import ThreadPoolExecutor

import pytest


def person(number):
    """Sample registration data."""
    return {"employee_name": f"Employee {number}", "employee_email": f"e{number}@acme.com"}


def make_event(client, headers, data):
    """Create an event and return its URL."""
    response = client.post("/events", json=data, headers=headers)
    assert response.status_code == 201
    return f"/events/{response.json()['id']}"


def test_event_crud(client, headers, event):
    url = make_event(client, headers, event)
    assert client.get("/events").json()[0]["title"] == "Python Workshop"
    assert client.get(url).status_code == 200
    updated = client.put(url, json=event | {"title": "New"}, headers=headers)
    assert updated.status_code == 200 and updated.json()["title"] == "New"
    assert client.delete(url, headers=headers).status_code == 204
    assert client.get(url).status_code == 404


@pytest.mark.parametrize("change", [
    {"title": "   "}, {"date": "2026-02-30"}, {"max_capacity": 0}, {"location": None},
])
def test_invalid_event(client, headers, event, change):
    assert client.post("/events", json=event | change, headers=headers).status_code == 422


def test_authentication(client, headers, event):
    url = make_event(client, headers, event)
    assert client.post("/events", json=event).status_code == 401
    assert client.put(url, json=event).status_code == 401
    assert client.delete(url).status_code == 401
    bad = {"Authorization": "Bearer wrong"}
    assert client.post("/events", json=event, headers=bad).status_code == 401
    wrong = {"username": "tester", "password": "wrongpass"}
    assert client.post("/auth/login", data=wrong).status_code == 401
    again = {"username": "tester", "password": "secret123"}
    assert client.post("/auth/register", json=again).status_code == 409


def test_registration_rules(client, headers, event):
    url = make_event(client, headers, event) + "/registrations"
    first = client.post(url, json=person(1))
    assert first.status_code == 201
    assert client.post(url, json=person(1)).status_code == 409  # duplicate
    assert client.post(url, json=person(2)).status_code == 201
    assert client.post(url, json=person(3)).status_code == 409  # full
    assert len(client.get(url).json()) == 2
    assert len(client.get(url + "?skip=1&limit=1").json()) == 1
    cancel = f"/registrations/{first.json()['id']}"
    assert client.delete(cancel).status_code == 204
    assert client.delete(cancel).status_code == 404
    assert client.post(url, json=person(3)).status_code == 201


def test_missing_event_and_bad_data(client, headers, event):
    assert client.post("/events/999/registrations", json=person(1)).status_code == 404
    assert client.get("/events/999/registrations").status_code == 404
    assert client.put("/events/999", json=event, headers=headers).status_code == 404
    assert client.delete("/events/999", headers=headers).status_code == 404
    url = make_event(client, headers, event) + "/registrations"
    bad = {"employee_name": "A", "employee_email": "not-an-email"}
    assert client.post(url, json=bad).status_code == 422


def test_capacity_update_and_cascade(client, headers, event):
    url = make_event(client, headers, event)
    for number in (1, 2):
        client.post(url + "/registrations", json=person(number))
    lower = client.put(url, json=event | {"max_capacity": 1}, headers=headers)
    assert lower.status_code == 409
    assert client.delete(url, headers=headers).status_code == 204


def test_concurrent_registrations(client, headers, event):
    url = make_event(client, headers, event) + "/registrations"
    with ThreadPoolExecutor(max_workers=10) as pool:
        codes = list(pool.map(lambda n: client.post(url, json=person(n)).status_code, range(10)))
    assert codes.count(201) == 2 and codes.count(409) == 8


def test_pagination_and_filters(client, headers, event):
    make_event(client, headers, event)
    make_event(client, headers, event | {"title": "Launch", "date": "2026-12-01"})
    assert [e["title"] for e in client.get("/events?skip=1&limit=1").json()] == ["Launch"]
    assert len(client.get("/events?title=python").json()) == 1
    assert len(client.get("/events?date=2026-12-01").json()) == 1
    assert client.get("/events?limit=0").status_code == 422
