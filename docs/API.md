# API Reference Specification

AI Wardrobe Intelligence and Personal Shopping System REST API.
Backend base URL: `http://localhost:8000`  
ML Service base URL: `http://localhost:8001`

---

## 1. Authentication (`/api/auth`)

All secured endpoints expect the standard HTTP Header:
```http
Authorization: Bearer <JWT_ACCESS_TOKEN>
```

### `POST /api/auth/register`
Creates a new isolated user account and initializes preferences.
- **Request Body:**
  ```json
  {
    "name": "Jane Doe",
    "email": "jane@example.com",
    "password": "Password123"
  }
  ```
- **Response (200 OK):**
  ```json
  {
    "access_token": "eyJhbGciOi...",
    "token_type": "bearer",
    "user_id": 1,
    "name": "Jane Doe",
    "email": "jane@example.com"
  }
  ```

### `POST /api/auth/login`
Authenticates user and returns JWT token.
- **Request Body:** `UserLogin` (`email`, `password`)
- **Response (200 OK):** `TokenResponse`

### `GET /api/auth/profile`
Retrieves authenticated user profile and styling preferences.

### `PUT /api/auth/preferences`
Updates user styling parameters (preferred styles, target occasions, favorite colors, monthly budget).

---

## 2. Wardrobe Management (`/api/wardrobe`)

### `GET /api/wardrobe`
Lists all clothing items belonging to the authenticated user.
- **Query Parameters:**
  - `category` (string, optional)
  - `color` (string, optional)
  - `season` (string, optional)
  - `style` (string, optional)
  - `favorite` (boolean, optional)
  - `search` (string, optional)

### `POST /api/wardrobe/upload`
Uploads an image, executes computer-vision analysis, and creates a wardrobe record.
- **Form Data:**
  - `file`: Image file (JPEG, PNG, WEBP, <= 10MB)
  - `category`: Optional override
  - `subcategory`: Optional override
  - `dominant_color`: Optional override
  - `style`, `occasion`, `season`, `material`, `brand`, `purchase_price`

### `POST /api/wardrobe/analyze`
Extracts visual features, dominant/secondary colors, and embeddings from image without saving to DB.

### `GET /api/wardrobe/{id}`
Retrieves single clothing item details.

### `PUT /api/wardrobe/{id}`
Updates clothing item metadata.

### `DELETE /api/wardrobe/{id}`
Deletes clothing item from wardrobe.

### `POST /api/wardrobe/{id}/favorite`
Toggles item favorite status.

### `POST /api/wardrobe/{id}/wear`
Increments item wear count and recalculates real-time cost-per-wear.

---

## 3. Recommendations & Compatibility (`/api/recommendations`)

### `POST /api/recommendations/outfit`
Generates top ranked outfit combinations from user's current wardrobe.
- **Request Body:**
  ```json
  {
    "occasion": "college",
    "season": "all-season",
    "style": "casual",
    "anchor_item_id": 4
  }
  ```
- **Response (200 OK):** Array of `OutfitResponse` objects with compatibility scores, neural attention scores, item details, and explainable AI reasons.

### `GET /api/recommendations/complementary/{item_id}`
Retrieves garments from different categories that stylistically complement the selected item.

### `GET /api/recommendations/similar/{item_id}`
Uses vector embeddings to identify visually similar clothes in user's wardrobe (duplicate detection).

### `POST /api/recommendations/compatibility`
Evaluates an arbitrary set of item IDs for outfit harmony and provides a composite score.

---

## 4. Wardrobe Intelligence (`/api/intelligence`)

### `GET /api/intelligence/gaps`
Returns wardrobe gap alerts (missing categories, category imbalances, overrepresented colors, underused clothes).

### `GET /api/intelligence/duplicates`
Performs pairwise vector cosine similarity check across user's wardrobe to identify items with >= 86% visual match.

### `GET /api/intelligence/statistics`
Returns summary KPI metrics: total wardrobe items, total inventory value, average cost-per-wear, most worn garment, and category distributions.

---

## 5. Smart Shopping Decision Support (`/api/shopping`)

### `POST /api/shopping/analyze`
Uploads prospective garment photo and extracts visual descriptors.

### `POST /api/shopping/should-i-buy`
Evaluates candidate item against current wardrobe using Multi-Criteria Decision Analysis.
- **Request Body:**
  ```json
  {
    "category": "Trousers",
    "dominant_color": "charcoal",
    "price": 1499.0,
    "expected_wears": 25,
    "style": "smart casual",
    "occasion": "work"
  }
  ```
- **Response (200 OK):**
  ```json
  {
    "decision": "BUY",
    "reason": "Excellent wardrobe addition. Fills an active Trousers gap and unlocks ~5 new outfit pairings.",
    "cost_per_wear": 59.96,
    "new_outfit_estimate": 5,
    "similar_count": 0,
    "gap_filling_score": 95.0,
    "similarity_penalty": 0.0,
    "factor_breakdown": {
      "composite_index": 78.5,
      "cpw_text": "High value utility: ₹59.96/wear over 25 projected wears."
    }
  }
  ```

### `POST /api/shopping/cost-per-wear`
Simulates cost-per-wear amortization milestones at 5, 10, 20, 35, 50, 75, 100 wears.

---

## 6. Favorites (`/api/favorites`)

### `POST /api/favorites/outfit`
Saves curated outfit combination to favorites lookbook.

### `DELETE /api/favorites/outfit/{id}`
Removes outfit from saved favorites.

### `GET /api/favorites/outfits`
Retrieves all saved favorite outfits with complete item breakdowns.

### `GET /api/favorites/clothes`
Retrieves all favorited garments.
