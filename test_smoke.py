from cosmos import create_app

def test_health():
    app = create_app()
    client = app.test_client()
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json["status"] == "ok"

def test_home():
    app = create_app()
    response = app.test_client().get("/")
    assert response.status_code == 200
    assert b"COSMOS" in response.data
