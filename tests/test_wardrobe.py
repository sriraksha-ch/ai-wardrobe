import io
from PIL import Image

def create_sample_image_bytes():
    img = Image.new('RGB', (100, 100), color=(40, 70, 150))
    buf = io.BytesIO()
    img.save(buf, format='JPEG')
    return buf.getvalue()

def test_wardrobe_crud_and_actions(client, auth_headers):
    # 1. Create item manually
    item_payload = {
        "category": "Tops",
        "subcategory": "Cotton T-Shirt",
        "dominant_color": "blue",
        "dominant_hex": "#284696",
        "style": "casual",
        "occasion": "college",
        "season": "all-season",
        "brand": "Uniqlo",
        "purchase_price": 1499.0,
        "wear_count": 2
    }
    create_res = client.post("/api/wardrobe", json=item_payload, headers=auth_headers)
    assert create_res.status_code == 200, create_res.text
    item_id = create_res.json()["id"]
    assert create_res.json()["category"] == "Tops"
    assert create_res.json()["cost_per_wear"] == 749.5

    # 2. Get all items
    list_res = client.get("/api/wardrobe", headers=auth_headers)
    assert list_res.status_code == 200
    assert any(it["id"] == item_id for it in list_res.json())

    # 3. Filter by category
    filter_res = client.get("/api/wardrobe?category=Tops", headers=auth_headers)
    assert filter_res.status_code == 200
    assert all(it["category"] == "Tops" for it in filter_res.json())

    # 4. Favorite toggle
    fav_res = client.post(f"/api/wardrobe/{item_id}/favorite", headers=auth_headers)
    assert fav_res.status_code == 200
    assert fav_res.json()["favorite"] is True

    # 5. Increment wear count
    wear_res = client.post(f"/api/wardrobe/{item_id}/wear", headers=auth_headers)
    assert wear_res.status_code == 200
    assert wear_res.json()["wear_count"] == 3
    # Cost per wear updated: 1499 / 3 = ~499.67
    assert wear_res.json()["cost_per_wear"] == 499.67

    # 6. Update item
    update_res = client.put(f"/api/wardrobe/{item_id}", json={"brand": "Zara"}, headers=auth_headers)
    assert update_res.status_code == 200
    assert update_res.json()["brand"] == "Zara"

    # 7. Delete item
    del_res = client.delete(f"/api/wardrobe/{item_id}", headers=auth_headers)
    assert del_res.status_code == 200
    
    # Verify deletion
    verify_res = client.get(f"/api/wardrobe/{item_id}", headers=auth_headers)
    assert verify_res.status_code == 404

def test_upload_and_analyze_clothing(client, auth_headers):
    img_bytes = create_sample_image_bytes()
    
    # Test analyze endpoint
    files = {"file": ("blue_shirt.jpg", img_bytes, "image/jpeg")}
    analyze_res = client.post("/api/wardrobe/analyze", files=files, headers=auth_headers)
    assert analyze_res.status_code == 200
    data = analyze_res.json()
    assert "dominant_color" in data
    assert "category" in data
    assert "embedding" in data

    # Test upload and auto-creation
    files_upload = {"file": ("blue_shirt.jpg", img_bytes, "image/jpeg")}
    data_upload = {"style": "casual", "occasion": "college", "purchase_price": 999.0}
    up_res = client.post("/api/wardrobe/upload", files=files_upload, data=data_upload, headers=auth_headers)
    assert up_res.status_code == 200
    created = up_res.json()
    assert created["dominant_color"] in ["blue", "navy"]
    assert created["image_path"] is not None

    # Test alternate image formats (BMP, GIF) are accepted seamlessly
    for fmt, ext, mime in [("BMP", "bmp", "image/bmp"), ("GIF", "gif", "image/gif")]:
        img = Image.new('RGB', (80, 80), color=(30, 140, 60))
        buf = io.BytesIO()
        img.save(buf, format=fmt)
        r_alt = client.post(
            "/api/wardrobe/upload",
            files={"file": (f"garment.{ext}", buf.getvalue(), mime)},
            headers=auth_headers
        )
        assert r_alt.status_code == 200, f"{fmt} upload failed: {r_alt.text}"
        assert r_alt.json()["image_path"] is not None

