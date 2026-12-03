def test_main(client, auth_headers):
    response = client.get("/user/hello", headers=auth_headers)
    assert response.status_code == 200
    assert response.json() == {"message": "Hello USER!!!"}
