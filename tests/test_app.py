from importlib import import_module
from unittest.mock import Mock, patch

import pytest
from fastapi.testclient import TestClient


CLUB = {"id": 7, "name": "Шахматы"}
ROOM = {"id": 7, "name": "Ауд. 214", "building": "Главный корпус", "capacity": 40}
ROOM_INPUT = {key: value for key, value in ROOM.items() if key != "id"}


@pytest.fixture(scope="module")
def api():
    with patch("db.init_db") as init_db:
        module = import_module("app")
    init_db.assert_called_once_with()
    return module


@pytest.fixture
def query_mock(api, monkeypatch):
    mocked = Mock()
    monkeypatch.setattr(api, "query", mocked)
    return mocked


@pytest.fixture
def client(api):
    with TestClient(api.app) as test_client:
        yield test_client


@pytest.mark.parametrize(
    "method,path,payload,result,sql,params,many",
    [
        ("GET", "/api/clubs", None, [CLUB],
         "SELECT * FROM clubs ORDER BY id", (), True),
        ("GET", "/api/rooms", None, [ROOM],
         "SELECT * FROM rooms ORDER BY id", (), True),
        ("POST", "/api/clubs", {"name": CLUB["name"]}, CLUB,
         "INSERT INTO clubs (name) VALUES (%s) RETURNING *", (CLUB["name"],), False),
        ("PUT", "/api/clubs/7", {"name": CLUB["name"]}, CLUB,
         "UPDATE clubs SET name = %s WHERE id = %s RETURNING *", (CLUB["name"], 7), False),
        ("DELETE", "/api/clubs/7", None, CLUB,
         "DELETE FROM clubs WHERE id = %s RETURNING *", (7,), False),
        ("GET", "/api/clubs/7", None, CLUB,
         "SELECT * FROM clubs WHERE id = %s", (7,), False),
        ("GET", "/api/rooms/7", None, ROOM,
         "SELECT * FROM rooms WHERE id = %s", (7,), False),
        ("POST", "/api/rooms", ROOM_INPUT, ROOM,
         "INSERT INTO rooms (name, building, capacity) VALUES (%s, %s, %s) RETURNING *",
         (ROOM["name"], ROOM["building"], ROOM["capacity"]), False),
        ("PUT", "/api/rooms/7", ROOM_INPUT, ROOM,
         "UPDATE rooms SET name = %s, building = %s, capacity = %s WHERE id = %s RETURNING *",
         (ROOM["name"], ROOM["building"], ROOM["capacity"], 7), False),
        ("DELETE", "/api/rooms/7", None, ROOM,
         "DELETE FROM rooms WHERE id = %s RETURNING *", (7,), False),
    ],
)
def test_operation(client, query_mock, method, path, payload, result, sql, params, many):
    query_mock.return_value = result

    response = client.request(method, path, json=payload)

    assert response.status_code == 200
    assert response.json() == result
    if many:
        query_mock.assert_called_once_with(sql, many=True)
    else:
        query_mock.assert_called_once_with(sql, params)


@pytest.mark.parametrize("resource,detail", [
    ("clubs", "Клуб не найден"),
    ("rooms", "Аудитория не найдена"),
])
@pytest.mark.parametrize("method", ["GET", "PUT", "DELETE"])
def test_missing_record(client, query_mock, resource, detail, method):
    query_mock.return_value = None
    payload = {"name": "Шахматы"} if resource == "clubs" else ROOM_INPUT

    response = client.request(
        method, f"/api/{resource}/999", json=payload if method == "PUT" else None
    )

    assert response.status_code == 404
    assert response.json() == {"detail": detail}
    query_mock.assert_called_once()


@pytest.mark.parametrize("method,path", [
    ("POST", "/api/rooms"),
    ("PUT", "/api/rooms/7"),
])
@pytest.mark.parametrize("changes", [
    {"capacity": 0},
    {"capacity": -1},
    {"capacity": "invalid"},
    {"name": ""},
    {"building": ""},
])
def test_invalid_room(client, query_mock, method, path, changes):
    response = client.request(method, path, json={**ROOM_INPUT, **changes})

    assert response.status_code == 422
    query_mock.assert_not_called()


@pytest.mark.parametrize("resource", ["clubs", "rooms"])
@pytest.mark.parametrize("method", ["GET", "PUT", "DELETE"])
def test_invalid_id(client, query_mock, resource, method):
    payload = {"name": "Шахматы"} if resource == "clubs" else ROOM_INPUT

    response = client.request(
        method, f"/api/{resource}/invalid", json=payload if method == "PUT" else None
    )

    assert response.status_code == 422
    query_mock.assert_not_called()


@pytest.mark.parametrize("resource", ["clubs", "rooms"])
def test_empty_list(client, query_mock, resource):
    query_mock.return_value = []

    response = client.get(f"/api/{resource}")

    assert response.status_code == 200
    assert response.json() == []
