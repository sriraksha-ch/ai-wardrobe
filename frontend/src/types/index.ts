export type User = {
  id: number;
  name: string;
  email: string;
  created_at: string;
  preferences?: UserPreferences;
};

export type UserPreferences = {
  preferred_styles: string;
  favorite_occasions: string;
  favorite_colors: string;
  budget_limit: number;
};

export type WardrobeItem = {
  id: number;
  user_id: number;
  category: string;
  subcategory: string;
  dominant_color: string;
  dominant_hex: string;
  secondary_colors: string;
  pattern: string;
  material: string;
  style: string;
  occasion: string;
  season: string;
  brand: string;
  purchase_price: number;
  purchase_date: string;
  wear_count: number;
  favorite: boolean;
  image_path?: string;
  embedding?: string;
  cost_per_wear: number;
  match_count?: number;
  created_at: string;
  updated_at: string;
};

export type PaletteColor = {
  name: string;
  hex: string;
  percentage: number;
};

export type AIImageAnalysis = {
  category: string;
  subcategory: string;
  confidence: number;
  dominant_color: string;
  dominant_hex: string;
  secondary_colors: string[];
  palette: PaletteColor[];
  pattern: string;
  style?: string;
  occasion?: string;
  season?: string;
  brightness: number;
  saturation: number;
  contrast: number;
  embedding: number[];
  image_path?: string;
  detected_price?: number;
};

export type Outfit = {
  id?: number;
  name: string;
  occasion: string;
  season: string;
  style: string;
  compatibility_score: number;
  attention_score: number;
  color_score?: number;
  structure_score?: number;
  items: WardrobeItem[];
  explanation: string[];
  is_favorite?: boolean;
  created_at?: string;
};

export type WardrobeGapAlert = {
  category: string;
  message: string;
  severity: 'high' | 'medium' | 'low';
  recommendation: string;
};

export type DuplicatePair = {
  item1: WardrobeItem;
  item2: WardrobeItem;
  similarity_score: number;
  similarity_pct: number;
  message: string;
};

export type DuplicatesResponse = {
  total_duplicates: number;
  duplicate_pairs: DuplicatePair[];
};

export type ItemPairingProfile = {
  item: WardrobeItem;
  match_count: number;
  pairing_status: 'high_versatility' | 'moderate' | 'isolated';
  sample_matches: string[];
  pairing_advice: string;
};

export type GapAnalysisData = {
  total_items: number;
  category_counts: Record<string, number>;
  color_counts: Record<string, number>;
  gaps: WardrobeGapAlert[];
  repeated_categories: string[];
  repeated_colors: string[];
  underused_items: WardrobeItem[];
  isolated_items?: ItemPairingProfile[];
  versatile_items?: ItemPairingProfile[];
  total_outfit_combinations?: number;
  average_matches_per_item?: number;
};

export type WardrobeStats = {
  total_items: number;
  total_wardrobe_value: number;
  average_cost_per_wear: number;
  average_matches_per_item?: number;
  total_outfit_combinations?: number;
  most_common_category: string;
  most_common_color: string;
  most_worn_item?: WardrobeItem;
  most_versatile_item?: WardrobeItem;
  least_worn_items: WardrobeItem[];
  isolated_items?: WardrobeItem[];
  favorite_count: number;
  category_distribution: Record<string, number>;
  color_distribution: Record<string, number>;
};

export type ShouldIBuyResult = {
  decision: 'BUY' | 'MAYBE' | 'SKIP';
  reason: string;
  cost_per_wear: number;
  new_outfit_estimate: number;
  similar_count: number;
  similar_items: WardrobeItem[];
  is_standalone_piece?: boolean;
  paired_items?: WardrobeItem[];
  layering_items?: WardrobeItem[];
  gap_filling_score: number;
  similarity_penalty: number;
  factor_breakdown: {
    cpw_text: string;
    composite_index: number;
    gap_score: number;
    outfit_expansion_score: number;
    cpw_score: number;
    similarity_penalty: number;
    pairing_count?: number;
    layering_count?: number;
    is_standalone?: boolean;
  };
};

export type CostPerWearMilestone = {
  wears: number;
  cost_per_wear: number;
};

export type CostPerWearData = {
  price: number;
  wears: number;
  cost_per_wear: number;
  verdict: string;
  milestones: CostPerWearMilestone[];
};
