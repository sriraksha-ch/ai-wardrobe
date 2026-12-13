def seed_wardrobe(client, auth_headers):
    items = [
        {"category": "Tops", "subcategory": "Linen Shirt", "dominant_color": "white", "style": "casual", "occasion": "college", "season": "all-season", "purchase_price": 1200.0},
        {"category": "Jeans", "subcategory": "Slim Denim", "dominant_color": "blue", "style": "casual", "occasion": "college", "season": "all-season", "purchase_price": 2400.0},
        {"category": "Shoes", "subcategory": "Classic Low-top", "dominant_color": "white", "style": "casual", "occasion": "college", "season": "all-season", "purchase_price": 3200.0},
        {"category": "Bags", "subcategory": "Canvas Backpack", "dominant_color": "black", "style": "casual", "occasion": "college", "season": "all-season", "purchase_price": 1800.0}
    ]
    created_ids = []
    for it in items:
        res = client.post("/api/wardrobe", json=it, headers=auth_headers)
        if res.status_code == 200:
            created_ids.append(res.json()["id"])
    return created_ids

def test_outfit_recommendation_and_compatibility(client, auth_headers):
    created_ids = seed_wardrobe(client, auth_headers)
    assert len(created_ids) >= 3

    # Generate outfit
    req = {
        "occasion": "college",
        "season": "all-season",
        "style": "casual",
        "description": "white linen casual sneakers"
    }
    rec_res = client.post("/api/recommendations/outfit", json=req, headers=auth_headers)
    assert rec_res.status_code == 200
    outfits = rec_res.json()
    assert len(outfits) > 0
    top_outfit = outfits[0]
    assert "compatibility_score" in top_outfit
    assert "attention_score" in top_outfit
    assert len(top_outfit["items"]) >= 2
    assert len(top_outfit["explanation"]) > 0

    # Test Complementary Item Retrieval (by item ID)
    first_item_id = created_ids[0]
    comp_res = client.get(f"/api/recommendations/complementary/{first_item_id}", headers=auth_headers)
    assert comp_res.status_code == 200
    assert isinstance(comp_res.json(), list)

    # Test Complementary Item Retrieval conditioned on selected generated items + taste description & occasion
    cir_res = client.post("/api/recommendations/cir", json={
        "partial_item_ids": [first_item_id],
        "target_category": "Shoes",
        "target_description": "white casual sneakers",
        "occasion": "college",
        "style": "casual",
        "top_k": 3
    }, headers=auth_headers)
    assert cir_res.status_code == 200
    cir_items = cir_res.json()
    assert isinstance(cir_items, list)
    assert len(cir_items) >= 1
    assert all(entry["item"]["category"] == "Shoes" for entry in cir_items)

    # Requesting a category family with zero wardrobe items must return [] (not random items)
    wardrobe_items = client.get("/api/wardrobe", headers=auth_headers).json()
    existing_cats = {it["category"] for it in wardrobe_items}
    missing_cat = "Traditional Wear" if not ({"Dresses", "Traditional Wear"} & existing_cats) else "Bags"
    cir_missing = client.post("/api/recommendations/cir", json={
        "partial_item_ids": [first_item_id],
        "target_category": missing_cat,
        "target_description": f"classic {missing_cat.lower()}",
        "occasion": "college",
        "style": "casual",
        "top_k": 3
    }, headers=auth_headers)
    assert cir_missing.status_code == 200
    assert cir_missing.json() == []

    # Save to Favorite Outfits
    save_payload = {
        "name": "Test Casual Day Outfit",
        "occasion": "college",
        "season": "all-season",
        "style": "casual",
        "compatibility_score": top_outfit["compatibility_score"],
        "attention_score": top_outfit["attention_score"],
        "item_ids": [it["id"] for it in top_outfit["items"]],
        "explanation": top_outfit["explanation"]
    }
    fav_res = client.post("/api/favorites/outfit", json=save_payload, headers=auth_headers)
    assert fav_res.status_code == 200
    saved_outfit_id = fav_res.json()["outfit_id"]

    # Retrieve Favorite Outfits
    list_fav = client.get("/api/favorites/outfits", headers=auth_headers)
    assert list_fav.status_code == 200
    assert any(o["id"] == saved_outfit_id for o in list_fav.json())

    # Unsave
    del_fav = client.delete(f"/api/favorites/outfit/{saved_outfit_id}", headers=auth_headers)
    assert del_fav.status_code == 200
