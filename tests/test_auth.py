def test_missing_key_401(client):
    assert client.get("/api/phone/contacts").status_code == 401


def test_wrong_key_401(client):
    assert client.get("/api/phone/contacts",
                      headers={"X-API-Key": "nope"}).status_code == 401


def test_health_public(client):
    assert client.get("/health").status_code == 200
