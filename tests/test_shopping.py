def test_should_i_buy_decision(client, auth_headers):
    # Candidate item that should score BUY (e.g. good price, high expected wears, needed category)
    good_candidate = {
        "category": "Trousers",
        "dominant_color": "charcoal",
        "price": 1200.0,
        "expected_wears": 30,
        "style": "smart casual",
        "occasion": "work"
    }
    res_good = client.post("/api/shopping/should-i-buy", json=good_candidate, headers=auth_headers)
    assert res_good.status_code == 200, res_good.text
    d_good = res_good.json()
    assert d_good["decision"] in ["BUY", "MAYBE"]
    assert d_good["cost_per_wear"] == 40.0
    assert "factor_breakdown" in d_good

    # Candidate item that should score SKIP (e.g. extremely expensive, 1 expected wear)
    bad_candidate = {
        "category": "Tops",
        "dominant_color": "white",
        "price": 25000.0,
        "expected_wears": 1,
        "style": "casual",
        "occasion": "college"
    }
    res_bad = client.post("/api/shopping/should-i-buy", json=bad_candidate, headers=auth_headers)
    assert res_bad.status_code == 200
    d_bad = res_bad.json()
    assert d_bad["decision"] == "SKIP"
    assert d_bad["cost_per_wear"] == 25000.0

def test_cost_per_wear_calculator(client):
    req = {
        "price": 3000.0,
        "wears": 25
    }
    res = client.post("/api/shopping/cost-per-wear", json=req)
    assert res.status_code == 200
    data = res.json()
    assert data["cost_per_wear"] == 120.0
    assert len(data["milestones"]) > 0
    # At 50 wears, cost per wear should be 60.0
    milestone_50 = next((m for m in data["milestones"] if m["wears"] == 50), None)
    assert milestone_50 is not None
    assert milestone_50["cost_per_wear"] == 60.0


def test_analyze_url_validation(client, auth_headers):
    # Private/localhost URL must be blocked cleanly
    r_local = client.post(
        "/api/shopping/analyze-url",
        json={"url": "http://127.0.0.1:8000/test.jpg"},
        headers=auth_headers
    )
    assert r_local.status_code == 400

    # Invalid scheme must be rejected cleanly
    r_bad = client.post(
        "/api/shopping/analyze-url",
        json={"url": "ftp://example.com/item.jpg"},
        headers=auth_headers
    )
    assert r_bad.status_code == 400

    # Evaluating without price should succeed cleanly without ₹0/wear prose
    r_no_price = client.post(
        "/api/shopping/should-i-buy",
        json={"category": "Jeans", "dominant_color": "blue"},
        headers=auth_headers
    )
    assert r_no_price.status_code == 200, r_no_price.text
    d_np = r_no_price.json()
    assert d_np["decision"] in ["BUY", "MAYBE", "SKIP"]
    assert d_np["cost_per_wear"] == 0.0
    assert "₹0" not in d_np["reason"]


def test_pairings_layering_and_standalone_dresses(client, auth_headers):
    # Seed Jeans, Jacket, and Shoes for pairing/layering tests
    for item in [
        {"category": "Jeans", "subcategory": "Blue Denim", "dominant_color": "blue", "style": "casual"},
        {"category": "Jackets", "subcategory": "Denim Jacket", "dominant_color": "black", "style": "casual"},
        {"category": "Shoes", "subcategory": "White Sneakers", "dominant_color": "white", "style": "casual"},
    ]:
        r = client.post("/api/wardrobe", json=item, headers=auth_headers)
        assert r.status_code == 200

    # A casual white Shirt should detect pairing (Jeans/Shoes) and layering (Jackets)
    r_shirt = client.post(
        "/api/shopping/should-i-buy",
        json={"category": "Shirts", "subcategory": "Cotton Shirt", "dominant_color": "white", "style": "casual"},
        headers=auth_headers
    )
    assert r_shirt.status_code == 200, r_shirt.text
    d_shirt = r_shirt.json()
    assert len(d_shirt["paired_items"]) >= 2
    assert any(it["category"] == "Jackets" for it in d_shirt["layering_items"])
    assert d_shirt["is_standalone_piece"] is False

    # Unique Dress / Frock / Full Set should recommend BUY cleanly without needing a bottom/top pair
    r_dress = client.post(
        "/api/shopping/should-i-buy",
        json={"category": "Dresses", "subcategory": "Floral Frock", "dominant_color": "red", "style": "casual"},
        headers=auth_headers
    )
    assert r_dress.status_code == 200, r_dress.text
    d_dress = r_dress.json()
    assert d_dress["is_standalone_piece"] is True
    assert d_dress["decision"] == "BUY"

    # Focus hint overrides generic image detection cleanly when image contains multiple items
    r_focus_jacket = client.post(
        "/api/shopping/should-i-buy",
        json={
            "category": "Tops",
            "dominant_color": "white",
            "focus_item": "black jacket",
            "style": "casual"
        },
        headers=auth_headers
    )
    assert r_focus_jacket.status_code == 200, r_focus_jacket.text
    assert r_focus_jacket.json()["is_standalone_piece"] is False
    assert any(it["category"] == "Jeans" for it in r_focus_jacket.json()["paired_items"])

    r_focus_frock = client.post(
        "/api/shopping/should-i-buy",
        json={
            "category": "Tops",
            "dominant_color": "blue",
            "focus_item": "red floral frock",
            "style": "casual"
        },
        headers=auth_headers
    )
    assert r_focus_frock.status_code == 200, r_focus_frock.text
    assert r_focus_frock.json()["is_standalone_piece"] is True
    assert r_focus_frock.json()["decision"] == "BUY"


def test_fresh_user_own_uploaded_closet_end_to_end(client):
    import io
    import uuid
    from PIL import Image

    # 1. Fresh user registers (isolated empty closet)
    email = f"closet_{uuid.uuid4().hex[:8]}@example.com"
    reg = client.post("/api/auth/register", json={"name": "New Closet User", "email": email, "password": "password123"})
    assert reg.status_code == 200
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    # 2. User uploads their own closet photos (Jeans & Jacket) via /api/wardrobe/upload
    for cat, sub, col, color_rgb, ext, fmt in [
        ("Jeans", "My Everyday Jeans", "blue", (35, 75, 160), "png", "PNG"),
        ("Jackets", "My Black Jacket", "black", (25, 25, 25), "bmp", "BMP"),
    ]:
        img = Image.new("RGB", (96, 96), color=color_rgb)
        buf = io.BytesIO()
        img.save(buf, format=fmt)
        up = client.post(
            "/api/wardrobe/upload",
            files={"file": (f"closet_{cat.lower()}.{ext}", buf.getvalue(), f"image/{ext}")},
            data={"category": cat, "subcategory": sub, "dominant_color": col, "style": "casual"},
            headers=headers,
        )
        assert up.status_code == 200, up.text
        assert up.json()["image_path"].startswith("uploads/")

    # 3. User uploads a candidate shopping photo with focus_item
    cand_img = Image.new("RGB", (96, 96), color=(240, 240, 240))
    cbuf = io.BytesIO()
    cand_img.save(cbuf, format="WEBP")
    scan = client.post(
        "/api/shopping/analyze",
        files={"file": ("shop_item.webp", cbuf.getvalue(), "image/webp")},
        data={"focus_item": "white casual shirt"},
        headers=headers,
    )
    assert scan.status_code == 200, scan.text
    sdata = scan.json()
    assert sdata["category"] == "Shirts"
    assert sdata["image_path"].startswith("uploads/")

    # 4. Evaluate purchase against this user's own uploaded closet
    eval_res = client.post(
        "/api/shopping/should-i-buy",
        json={
            "category": sdata["category"],
            "subcategory": sdata["subcategory"],
            "dominant_color": sdata["dominant_color"],
            "focus_item": "white casual shirt",
            "style": sdata.get("style", "casual"),
            "image_path": sdata["image_path"],
            "embedding": sdata.get("embedding"),
        },
        headers=headers,
    )
    assert eval_res.status_code == 200, eval_res.text
    body = eval_res.json()
    assert any(it["subcategory"] == "My Everyday Jeans" for it in body["paired_items"])
    assert any(it["subcategory"] == "My Black Jacket" for it in body["layering_items"])




