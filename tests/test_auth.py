import uuid

def test_register_and_login(client):
    unique_email = f"user_{uuid.uuid4().hex[:8]}@example.com"
    # Register
    res = client.post("/api/auth/register", json={
        "name": "CSE Student",
        "email": unique_email,
        "password": "Password99"
    })
    assert res.status_code == 200, res.text
    data = res.json()
    assert "access_token" in data
    assert data["email"] == unique_email

    # Duplicate registration should fail
    dup = client.post("/api/auth/register", json={
        "name": "Duplicate",
        "email": unique_email,
        "password": "Password99"
    })
    assert dup.status_code == 400

    # Login
    login_res = client.post("/api/auth/login", json={
        "email": unique_email,
        "password": "Password99"
    })
    assert login_res.status_code == 200
    assert "access_token" in login_res.json()

    # Invalid login
    invalid_login = client.post("/api/auth/login", json={
        "email": unique_email,
        "password": "WrongPassword"
    })
    assert invalid_login.status_code == 401

def test_user_profile_and_preferences(client, auth_headers):
    # Get profile
    res = client.get("/api/auth/profile", headers=auth_headers)
    assert res.status_code == 200
    data = res.json()
    assert "email" in data
    assert "preferences" in data

    # Update preferences
    pref_update = {
        "preferred_styles": "streetwear,minimalist",
        "favorite_occasions": "college,party",
        "favorite_colors": "black,navy",
        "budget_limit": 8000.0
    }
    put_res = client.put("/api/auth/preferences", json=pref_update, headers=auth_headers)
    assert put_res.status_code == 200
    assert put_res.json()["preferred_styles"] == "streetwear,minimalist"
    assert put_res.json()["budget_limit"] == 8000.0
