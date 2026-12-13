# System Architecture & Technical Design

This document details the modular system design, service communication, database schema, and isolation boundaries of the **AI Wardrobe Intelligence and Personal Shopping System**.

---

## 1. High-Level System Architecture

```text
+-------------------------------------------------------------+
|                     React 19 + TypeScript + Vite            |
|                     Tailwind CSS Fashion Frontend           |
+------------------------------+------------------------------+
                               | REST APIs / JSON / Multipart
                               v
+-------------------------------------------------------------+
|                     FastAPI Backend Service                 |
|             (Auth, Wardrobe CRUD, Decision Engine)          |
+----------------+-----------------------------+--------------+
                 |                             |
      HTTP / Async RPC                         | SQLAlchemy ORM
                 v                             v
+--------------------------------+   +------------------------+
|          AI/ML Service         |   |     SQLite / SQL DB    |
|   (PyTorch Transformer, CV,    |   | (Users, Items, Outfits)|
|    K-Means, Color Extractor)   |   +------------------------+
+----------------+---------------+
                 |
                 v
+--------------------------------+
|       FAISS Vector Store       |
| (128-dim Normalized Embeddings)|
+--------------------------------+
```

---

## 2. Decoupled Service Isolation

The application is structured into decoupled modules:
1. **Frontend (`frontend/`):** React 19 single-page application using TypeScript, Tailwind CSS, Lucide icons, and modern responsive design.
2. **Backend API (`backend/`):** FastAPI application handling user authentication, CRUD operations, database transactions, and business logic.
3. **ML Microservice (`ml/`):** Dedicated PyTorch and OpenCV inference engine operating on port 8001.
   - **Resilience:** The backend's `MLServiceClient` makes asynchronous HTTP calls to the ML engine. If the ML microservice is initializing or restarting, the backend falls back to in-process ML inference functions, ensuring zero downtime.

---

## 3. Relational Database Schema (ERD)

```text
+-------------------+       +-----------------------+
|      users        |       |   user_preferences    |
+-------------------+       +-----------------------+
| id (PK)           | 1   1 | id (PK)               |
| name              +-------+ user_id (FK -> users) |
| email (Unique)    |       | preferred_styles      |
| hashed_password   |       | favorite_occasions    |
| created_at        |       | favorite_colors       |
+---------+---------+       | budget_limit          |
          |                 +-----------------------+
          | 1
          |
          | N
+---------v---------+       +-----------------------+       +-------------------+
|  wardrobe_items   |       |        outfits        |       | favorite_outfits  |
+-------------------+       +-----------------------+       +-------------------+
| id (PK)           | 1   N | id (PK)               | 1   N | id (PK)           |
| user_id (FK)      |<------+ user_id (FK -> users) |<------+ user_id (FK)      |
| category          |       | name                  |       | outfit_id (FK)    |
| subcategory       |       | occasion              |       +-------------------+
| dominant_color    |       | season                |
| dominant_hex      |       | style                 |
| secondary_colors  |       | compatibility_score   |
| pattern           |       | attention_score       |
| material          |       | explanation (JSON)    |
| style             |       +-----------+-----------+
| occasion          |                   | 1
| season            |                   |
| brand             |                   | N
| purchase_price    |       +-----------v-----------+
| wear_count        |       |     outfit_items      |
| favorite          |       +-----------------------+
| image_path        |       | id (PK)               |
| embedding (JSON)  |       | outfit_id (FK)        |
+-------------------+       | wardrobe_item_id (FK) |
                            +-----------------------+
```

---

## 4. Multi-Tenant User Isolation & Security

1. **Database Row-Level Isolation:**
   - Every wardrobe item, outfit, favorite, and purchase evaluation record is tied to `user_id`.
   - All router queries enforce `WardrobeItem.user_id == current_user.id`.
   - Users cannot inspect, modify, or delete another user's wardrobe items.
2. **File Storage Partitioning:**
   - Uploaded clothing images are physically partitioned into isolated user directories:
     ```text
     uploads/
     ├── 1/   (User 1 images)
     └── 2/   (User 2 images)
     ```
3. **Password Security:**
   - Standard password hashing using PBKDF2 with HMAC-SHA256 and 120,000 iterations + cryptographic salt.
4. **Token Security:**
   - Signed JWT tokens with HS256 algorithm and expiration validation.
   - Credentials and secrets are managed via `.env`.

---

## 5. Deployment Topology

The system is configured for containerized execution via `docker-compose.yml`:
- **Service 1:** `backend` (FastAPI + SQLAlchemy) on port 8000
- **Service 2:** `ml` (PyTorch + OpenCV + Scikit-Learn) on port 8001
- **Service 3:** `frontend` (Vite / Nginx) on port 5173
- **Shared Volumes:** `uploads/` for persistent image storage and `data/` for SQLite.
