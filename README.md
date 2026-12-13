# AI Wardrobe Intelligence and Personal Shopping System

**Academic CSE Capstone Prototype** · B.Tech Computer Science & Engineering  
Combines digital wardrobe management, computer-vision feature extraction, 128-dimensional visual embeddings, FAISS vector similarity retrieval, PyTorch self-attention outfit compatibility scoring, wardrobe gap analytics, and multi-criteria purchase decision support.

---

## 1. Abstract

Fast-fashion consumer habits often lead to extensive clothing underutilization, wardrobe category imbalances, and impulsive duplicate purchases. This project presents **VogueAI**, an end-to-end AI-powered digital wardrobe and shopping advisory system. The system automatically extracts color palettes and multi-channel visual features from user-uploaded clothing photos, generates normalized 128-dimensional embeddings, detects near-identical wardrobe clones via vector similarity, and scores outfit compatibility using a PyTorch multi-head self-attention transformer module integrated with fashion color harmony rules. Additionally, a dedicated Multi-Criteria Decision Analysis (MCDA) engine provides purchase recommendations (**BUY**, **MAYBE**, or **SKIP**) by evaluating prospective garments against the user's existing inventory, gap coverage, and amortized cost-per-wear.

---

## 2. Problem Statement

Modern consumers frequently experience wardrobe fatigue ("having a full closet but nothing to wear") while accumulating redundant clothing pieces. Existing wardrobe applications primarily function as simple CRUD cataloging tools without meaningful AI-driven styling logic or financial sustainability analysis. There is a need for an intelligent system that:
1. Automatically identifies garment visual attributes without requiring manual tagging.
2. Identifies stylistic and color harmony between disparate clothing pieces using deep neural attention.
3. Quantifies wardrobe deficiencies (category gaps, color concentrations, underutilized clothes).
4. Prevents impulse buying by evaluating prospective garments against current closet inventory and projected wear frequency.

---

## 3. Objectives

- **Automated Computer Vision Pipeline:** Extract dominant and secondary color palettes using K-Means clustering, detect silhouettes, and compute 128-dimensional multi-channel visual descriptors (HSV/RGB histograms, spatial grids, texture/edge gradients).
- **Vector Similarity & Duplicate Detection:** Index visual embeddings using FAISS (`IndexFlatIP`) to retrieve visually similar pieces and identify duplicates (\( \text{Cosine Sim} \ge 0.88 \)).
- **Neural Outfit Compatibility Scoring:** Implement a PyTorch multi-head self-attention transformer network (`OutfitTransformerCompatibility`) to model inter-item stylistic affinities alongside color harmony rules.
- **Explainable AI (XAI):** Generate human-interpretable rationale for all recommendations (color pairing, silhouette structure, occasion match).
- **Wardrobe Intelligence:** Analyze category imbalances, identify overrepresented color palettes, and flag underutilized garments.
- **Smart Shopping Decision Support:** Provide purchase verdicts (**BUY**, **MAYBE**, **SKIP**) using Multi-Criteria Decision Analysis (MCDA) with cost-per-wear calculations.
- **User Privacy & Isolation:** Enforce row-level tenant isolation and segregated image storage.

---

## 4. System Architecture

```text
React 19 + TypeScript + Vite (Port 5173)
               ↓  REST APIs (HTTP / JSON / Multipart)
FastAPI Backend Application (Port 8000)
       ↓                           ↓
AI/ML Inference Microservice   SQLite Relational DB
(PyTorch Transformer, CV,      (Users, Items, Outfits,
 K-Means, FAISS) (Port 8001)    Preferences, Candidates)
       ↓
Partitioned File Storage (`uploads/{user_id}/`)
```

---

## 5. Technology Stack

- **Frontend:**
  - React 19, TypeScript, Vite
  - Tailwind CSS v4, Lucide React icons
  - Responsive, modern consumer fashion aesthetic
- **Backend:**
  - Python 3.10+ / 3.14
  - FastAPI (REST APIs, CORS, multipart upload handling)
  - SQLAlchemy 2.x (ORM, SQLite)
  - Pydantic v2 (Validation schemas)
  - PBKDF2-HMAC-SHA256 & JWT Authentication
- **AI & Machine Learning:**
  - **PyTorch 2.x:** Multi-head self-attention transformer compatibility model
  - **OpenCV & Pillow:** Image preprocessing, Sobel gradient filtering, Laplacian texture analysis
  - **Scikit-Learn:** K-Means color clustering and silhouette heuristics
  - **FAISS (CPU):** High-speed vector index for 128-dimensional embeddings
  - **NumPy:** Multi-channel matrix transformations and cosine distance calculations

---

## 6. Project Structure

```text
ai-wardrobe/
├── frontend/
│   ├── src/
│   │   ├── components/       # Reusable UI cards, modals, navigation
│   │   ├── pages/            # 12 application pages (Dashboard, Wardrobe, ShouldIBuy...)
│   │   ├── services/         # Typed API client (api.ts)
│   │   ├── types/            # TypeScript data definitions
│   │   ├── App.tsx           # Main application state and page switcher
│   │   ├── main.tsx          # Application entry point
│   │   └── index.css         # Tailwind v4 theme styling
│   ├── package.json
│   └── vite.config.ts
│
├── backend/
│   ├── app/
│   │   ├── main.py           # FastAPI entry point, CORS, static routes
│   │   ├── config.py         # Pydantic BaseSettings (.env reader)
│   │   ├── database.py       # SQLAlchemy engine & session maker
│   │   ├── models/           # Relational DB models (User, WardrobeItem, Outfit...)
│   │   ├── schemas/          # Pydantic request/response schemas
│   │   ├── routers/          # Modular API routes (auth, wardrobe, recommend...)
│   │   ├── services/         # ML client, vector store, gap analyzer, decision engine
│   │   └── utils/            # PBKDF2 auth utils & image storage handler
│   └── requirements.txt
│
├── ml/
│   ├── models/               # PyTorch OutfitTransformerCompatibility module
│   ├── embeddings/           # 128-dim multi-channel visual feature encoder
│   ├── services/             # K-Means color extractor & clothing classifier
│   ├── recommendation/       # Composite compatibility scorer & color harmony
│   ├── compatibility/        # Cosine similarity & duplicate detection
│   └── main.py               # ML FastAPI microservice (Port 8001)
│
├── tests/                    # 15 automated pytest integration & unit tests
├── docs/                     # Academic architecture, API, and methodology specifications
│   ├── API.md
│   ├── METHODOLOGY.md
│   └── ARCHITECTURE.md
├── docker-compose.yml        # Multi-container deployment specification
├── .env.example
└── README.md
```

---

## 7. AI/ML Methodology & Transparency

### Visual Feature Representation (128 Dimensions)
- **RGB Histograms (48 dims):** 16 bins per channel capturing raw color distributions.
- **HSV Histograms (32 dims):** 16 hue, 8 saturation, 8 brightness bins capturing perceptual color tones.
- **Spatial Pooling (32 dims):** \( 4 \times 4 \) luminance and chromatic downsampling capturing silhouette boundaries.
- **Texture & Edges (16 dims):** Sobel horizontal/vertical edge magnitudes, Laplacian variance, and edge density.
- **L2 Normalization:** Guarantees scale invariance for cosine similarity metrics.

### PyTorch Self-Attention Architecture
- **Projections:** Continuous visual vectors projected to 32 dims; categorical attributes (category, color, style, occasion, season) mapped through learned embedding tables (32 dims total).
- **Fusion Layer:** Fused 64-dim dense representation per garment.
- **Transformer Block:** 4-head MultiheadAttention layer (`batch_first=True`) + LayerNorm + Residual connection.
- **Scoring Head:** Mean pooling over outfit sequence + 2-layer MLP with Sigmoid activation.
- **Pairwise Attention Matrix:** Inter-item attention weights are exported directly to explain which pieces stylistically ground the outfit.

### Multi-Criteria Decision Analysis (MCDA) for "Should I Buy?"
\[
\text{Index} = 0.30 \cdot S_{\text{gap}} + 0.25 \cdot S_{\text{outfit}} + 0.25 \cdot S_{\text{cpw}} - 0.20 \cdot P_{\text{sim}}
\]
- \( \text{Index} \ge 66 \implies \) **BUY**
- \( 46 \le \text{Index} < 66 \implies \) **MAYBE**
- \( \text{Index} < 46 \implies \) **SKIP**

---

## 8. Installation & Setup

### Prerequisites
- Python 3.10+ (or 3.14)
- Node.js 18+ and npm

### 1. Clone & Environment Setup
```bash
cd ai-wardrobe
python -m venv .venv

# Windows:
.venv\Scripts\activate
# Linux/macOS:
source .venv/bin/activate

# Install Python dependencies
pip install -r backend/requirements.txt -r ml/requirements.txt
pip install opencv-python-headless faiss-cpu email-validator pytest
```

### 2. Configure Environment Variables
Copy the template configuration:
```bash
cp .env.example .env
```

### 3. Install Frontend Dependencies
```bash
cd frontend
npm install
cd ..
```

---

## 9. Running the Application

### Option A: Local Development (Three Terminals)

**Terminal 1 — ML Inference Microservice:**
```bash
uvicorn ml.main:app --host 0.0.0.0 --port 8001
```

**Terminal 2 — FastAPI Backend:**
```bash
uvicorn backend.app.main:app --host 0.0.0.0 --port 8000
```

**Terminal 3 — React Frontend:**
```bash
cd frontend
npm run dev
```

Open your browser at **`http://localhost:5173`**.  
Interactive API Docs (Swagger): **`http://localhost:8000/docs`**  
ML Service Docs: **`http://localhost:8001/docs`**

### Option B: Docker Compose
```bash
docker-compose up --build
```

---

## 10. Automated Testing

The project includes an automated test suite verifying all 15 core functional modules:
```bash
pytest -v tests
```
Tested capabilities:
- Authentication & JWT token validation
- User isolation & profile preferences
- Wardrobe CRUD & multipart image upload
- K-Means color extraction & feature calculation
- PyTorch self-attention outfit compatibility
- Complementary & similar piece vector retrieval
- Wardrobe gap analysis & duplicate detection
- "Should I Buy?" decision scoring & cost-per-wear simulation

---

## 11. Limitations & Future Work

- **Fine-Tuning:** The current prototype uses deterministic feature extractors and an initialized PyTorch self-attention layer. Future iterations can fine-tune weights on a large-scale fashion dataset (e.g., Polyvore or DeepFashion) with pairwise compatibility loss.
- **Background Removal:** Integration of an edge-detection or rembg segmentation mask to isolate clothing items from complex backgrounds.
- **Cloud Storage:** Transition local filesystem image storage (`uploads/`) to Amazon S3 or Google Cloud Storage for horizontal scalability.
