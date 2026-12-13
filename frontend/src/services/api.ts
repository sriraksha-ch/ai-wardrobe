import {
  User,
  UserPreferences,
  WardrobeItem,
  AIImageAnalysis,
  Outfit,
  GapAnalysisData,
  DuplicatesResponse,
  WardrobeStats,
  ShouldIBuyResult,
  CostPerWearData
} from '../types';

export const API_BASE = 'http://localhost:8000';

function getHeaders(token?: string, isJson: boolean = true): HeadersInit {
  const t = token || localStorage.getItem('token') || '';
  const headers: Record<string, string> = {};
  if (t) {
    headers['Authorization'] = `Bearer ${t}`;
  }
  if (isJson) {
    headers['Content-Type'] = 'application/json';
  }
  return headers;
}

async function request<T>(endpoint: string, options: RequestInit = {}): Promise<T> {
  const url = `${API_BASE}${endpoint}`;
  const response = await fetch(url, options);
  const data = await response.json().catch(() => ({}));

  if (!response.ok) {
    throw new Error(data.detail || data.message || `Request failed with status ${response.status}`);
  }
  return data as T;
}

// Authentication
export const authApi = {
  register: (name: string, email: string, password: string): Promise<{ access_token: string; user_id: number; name: string; email: string }> =>
    request('/api/auth/register', {
      method: 'POST',
      headers: getHeaders(undefined, true),
      body: JSON.stringify({ name, email, password })
    }),

  login: (email: string, password: string): Promise<{ access_token: string; user_id: number; name: string; email: string }> =>
    request('/api/auth/login', {
      method: 'POST',
      headers: getHeaders(undefined, true),
      body: JSON.stringify({ email, password })
    }),

  logout: (): Promise<{ status: string }> =>
    request('/api/auth/logout', {
      method: 'POST',
      headers: getHeaders()
    }),

  getProfile: (): Promise<User> =>
    request('/api/auth/profile', {
      method: 'GET',
      headers: getHeaders()
    }),

  updatePreferences: (prefs: Partial<UserPreferences>): Promise<UserPreferences> =>
    request('/api/auth/preferences', {
      method: 'PUT',
      headers: getHeaders(),
      body: JSON.stringify(prefs)
    })
};

// Wardrobe
export const wardrobeApi = {
  getItems: (params?: { category?: string; color?: string; season?: string; style?: string; favorite?: boolean; search?: string }): Promise<WardrobeItem[]> => {
    const q = new URLSearchParams();
    if (params?.category) q.append('category', params.category);
    if (params?.color) q.append('color', params.color);
    if (params?.season) q.append('season', params.season);
    if (params?.style) q.append('style', params.style);
    if (params?.favorite !== undefined) q.append('favorite', String(params.favorite));
    if (params?.search) q.append('search', params.search);
    const queryString = q.toString() ? `?${q.toString()}` : '';
    return request(`/api/wardrobe${queryString}`, { headers: getHeaders() });
  },

  getItem: (id: number): Promise<WardrobeItem> =>
    request(`/api/wardrobe/${id}`, { headers: getHeaders() }),

  uploadItem: (formData: FormData): Promise<WardrobeItem> =>
    request('/api/wardrobe/upload', {
      method: 'POST',
      headers: getHeaders(undefined, false),
      body: formData
    }),

  analyzeImage: (formData: FormData): Promise<AIImageAnalysis> =>
    request('/api/wardrobe/analyze', {
      method: 'POST',
      headers: getHeaders(undefined, false),
      body: formData
    }),

  createItem: (item: Partial<WardrobeItem>): Promise<WardrobeItem> =>
    request('/api/wardrobe', {
      method: 'POST',
      headers: getHeaders(),
      body: JSON.stringify(item)
    }),

  updateItem: (id: number, item: Partial<WardrobeItem>): Promise<WardrobeItem> =>
    request(`/api/wardrobe/${id}`, {
      method: 'PUT',
      headers: getHeaders(),
      body: JSON.stringify(item)
    }),

  deleteItem: (id: number): Promise<{ status: string }> =>
    request(`/api/wardrobe/${id}`, {
      method: 'DELETE',
      headers: getHeaders()
    }),

  toggleFavorite: (id: number): Promise<WardrobeItem> =>
    request(`/api/wardrobe/${id}/favorite`, {
      method: 'POST',
      headers: getHeaders()
    }),

  incrementWear: (id: number): Promise<WardrobeItem> =>
    request(`/api/wardrobe/${id}/wear`, {
      method: 'POST',
      headers: getHeaders()
    })
};

// Recommendations & Compatibility
export const recommendationApi = {
  generateOutfits: (payload: { occasion?: string; season?: string; style?: string; description?: string; anchor_item_id?: number }): Promise<Outfit[]> =>
    request('/api/recommendations/outfit', {
      method: 'POST',
      headers: getHeaders(),
      body: JSON.stringify(payload)
    }),

  getComplementary: (itemId: number): Promise<Array<{ item: WardrobeItem; compatibility_score: number; reasons: string[] }>> =>
    request(`/api/recommendations/complementary/${itemId}`, { headers: getHeaders() }),

  getSimilar: (itemId: number): Promise<Array<{ item: WardrobeItem; similarity_score: number; similarity_pct: number; is_duplicate: boolean }>> =>
    request(`/api/recommendations/similar/${itemId}`, { headers: getHeaders() }),

  evaluateCompatibility: (itemIds: number[], occasion?: string, style?: string): Promise<any> =>
    request('/api/recommendations/compatibility', {
      method: 'POST',
      headers: getHeaders(),
      body: JSON.stringify({ item_ids: itemIds, occasion, style })
    }),

  retrieveCIR: (payload: {
    partial_item_ids: number[];
    target_category?: string;
    target_description?: string;
    occasion?: string;
    style?: string;
    top_k?: number;
  }): Promise<Array<{ item: WardrobeItem; cir_similarity_pct: number; compatibility_score: number; reasons: string[] }>> =>
    request('/api/recommendations/cir', {
      method: 'POST',
      headers: getHeaders(),
      body: JSON.stringify(payload)
    })
};

// Wardrobe Intelligence
export const intelligenceApi = {
  getGaps: (): Promise<GapAnalysisData> =>
    request('/api/intelligence/gaps', { headers: getHeaders() }),

  getDuplicates: (): Promise<{ total_duplicates: number; duplicate_pairs: any[] }> =>
    request('/api/intelligence/duplicates', { headers: getHeaders() }),

  getStats: (): Promise<WardrobeStats> =>
    request('/api/intelligence/statistics', { headers: getHeaders() })
};

// Smart Shopping
export const shoppingApi = {
  analyzeCandidate: (formData: FormData): Promise<AIImageAnalysis> =>
    request('/api/shopping/analyze', {
      method: 'POST',
      headers: getHeaders(undefined, false),
      body: formData
    }),

  analyzeCandidateUrl: (url: string, focus_item?: string): Promise<AIImageAnalysis> =>
    request('/api/shopping/analyze-url', {
      method: 'POST',
      headers: getHeaders(),
      body: JSON.stringify({ url, focus_item: focus_item || '' })
    }),

  shouldIBuy: (candidate: {
    category: string;
    subcategory?: string;
    dominant_color: string;
    focus_item?: string;
    price?: number;
    expected_wears?: number;
    style?: string;
    occasion?: string;
    image_path?: string;
    embedding?: number[];
  }): Promise<ShouldIBuyResult> =>
    request('/api/shopping/should-i-buy', {
      method: 'POST',
      headers: getHeaders(),
      body: JSON.stringify(candidate)
    }),

  calculateCostPerWear: (price: number, wears: number): Promise<CostPerWearData> =>
    request('/api/shopping/cost-per-wear', {
      method: 'POST',
      headers: getHeaders(),
      body: JSON.stringify({ price, wears })
    })
};

// Favorites
export const favoritesApi = {
  saveOutfit: (outfit: {
    name: string;
    occasion: string;
    season: string;
    style: string;
    compatibility_score: number;
    attention_score: number;
    item_ids: number[];
    explanation: string[];
  }): Promise<{ status: string; outfit_id: number }> =>
    request('/api/favorites/outfit', {
      method: 'POST',
      headers: getHeaders(),
      body: JSON.stringify(outfit)
    }),

  removeOutfit: (outfitId: number): Promise<{ status: string }> =>
    request(`/api/favorites/outfit/${outfitId}`, {
      method: 'DELETE',
      headers: getHeaders()
    }),

  getFavoriteOutfits: (): Promise<Outfit[]> =>
    request('/api/favorites/outfits', { headers: getHeaders() }),

  getFavoriteClothes: (): Promise<WardrobeItem[]> =>
    request('/api/favorites/clothes', { headers: getHeaders() })
};

// Academic Evaluation & Model Benchmark
export const evaluationApi = {
  getFramework: (): Promise<any> =>
    request('/api/evaluation/framework', { headers: getHeaders() })
};
