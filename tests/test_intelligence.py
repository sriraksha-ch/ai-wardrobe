def test_wardrobe_intelligence_and_stats(client, auth_headers):
    # Ensure at least one item is present
    client.post("/api/wardrobe", json={
        "category": "Tops", "subcategory": "Crewneck T-Shirt", "dominant_color": "black",
        "style": "casual", "occasion": "college", "season": "all-season", "purchase_price": 799.0
    }, headers=auth_headers)

    # 1. Wardrobe Gap Analysis
    gap_res = client.get("/api/intelligence/gaps", headers=auth_headers)
    assert gap_res.status_code == 200
    data = gap_res.json()
    assert "total_items" in data
    assert "category_counts" in data
    assert "color_counts" in data
    assert "gaps" in data
    assert "repeated_categories" in data
    assert "underused_items" in data

    # 2. Duplicate Detection (same category similar items only)
    dup_res = client.get("/api/intelligence/duplicates", headers=auth_headers)
    assert dup_res.status_code == 200
    dup_data = dup_res.json()
    assert "total_duplicates" in dup_data
    assert "duplicate_pairs" in dup_data
    assert all(
        p["item1"]["category"].lower() == p["item2"]["category"].lower()
        for p in dup_data["duplicate_pairs"]
    )

    # 3. Overall Statistics Dashboard Metrics
    stats_res = client.get("/api/intelligence/statistics", headers=auth_headers)
    assert stats_res.status_code == 200
    stats = stats_res.json()
    assert stats["total_items"] > 0
    assert "total_wardrobe_value" in stats
    assert "most_common_category" in stats
    assert "most_common_color" in stats
