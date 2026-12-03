def test_gateway_authentication(client):
    response = client.get("/user/hello")
    assert response.status_code == 401


def test_gateway_invalid_api_key(client):
    response = client.get(
        "/user/hello",
        headers={"X-API-Key": "wrong-key"}
    )
    assert response.status_code == 401


def test_gateway_valid_api_key(client, auth_headers):
    response = client.get("/user/hello", headers=auth_headers)
    assert response.status_code == 200