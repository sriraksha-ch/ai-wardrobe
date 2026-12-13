import React, { useState } from 'react';
import {
  Sparkles,
  Heart,
  CheckCircle2,
  Cpu,
  Shirt,
  Trash2,
  SlidersHorizontal,
  Search,
  Check,
  RefreshCw,
  Plus
} from 'lucide-react';
import { Outfit, WardrobeItem } from '../types';
import { API_BASE, recommendationApi } from '../services/api';

interface OutfitCardProps {
  outfit: Outfit;
  onSave?: (outfit: Outfit) => void;
  onRemove?: (outfitId: number) => void;
  onUpdateOutfit?: (updatedOutfit: Outfit) => void;
  isSaved?: boolean;
}

const TARGET_CATEGORIES = [
  '',
  'Tops',
  'Shirts',
  'T-Shirts',
  'Blouses',
  'Sweaters',
  'Jackets',
  'Jeans',
  'Trousers',
  'Skirts',
  'Dresses',
  'Shoes',
  'Bags',
  'Accessories'
];

const OCCASIONS = [
  'college / campus',
  'office / work',
  'casual outing',
  'weekend brunch',
  'date night',
  'party / night out',
  'formal presentation',
  'travel / airport',
  'festive / wedding',
  'gym / workout'
];

export const OutfitCard: React.FC<OutfitCardProps> = ({
  outfit,
  onSave,
  onRemove,
  onUpdateOutfit,
  isSaved = false
}) => {
  const [customizeOpen, setCustomizeOpen] = useState(false);
  const [selectedBaseIds, setSelectedBaseIds] = useState<number[]>(() =>
    outfit.items.map((it) => it.id)
  );
  const [targetCategory, setTargetCategory] = useState('Shoes');
  const [tasteDesc, setTasteDesc] = useState('');
  const [targetOccasion, setTargetOccasion] = useState(outfit.occasion || 'casual outing');
  const [searching, setSearching] = useState(false);
  const [hasSearched, setHasSearched] = useState(false);
  const [matches, setMatches] = useState<
    Array<{ item: WardrobeItem; cir_similarity_pct: number; compatibility_score: number; reasons: string[] }>
  >([]);
  const [applying, setApplying] = useState(false);

  const getScoreBadgeColor = (score: number) => {
    if (score >= 85) return 'from-emerald-500 to-teal-600 text-white shadow-emerald-500/20';
    if (score >= 70) return 'from-amber-500 to-orange-600 text-white shadow-amber-500/20';
    return 'from-slate-600 to-slate-700 text-white';
  };

  const toggleBaseItem = (id: number) => {
    setSelectedBaseIds((prev) => {
      if (prev.includes(id)) {
        return prev.length > 1 ? prev.filter((x) => x !== id) : prev;
      }
      return [...prev, id];
    });
  };

  const handleFindComplementary = async () => {
    if (selectedBaseIds.length === 0) return;
    setSearching(true);
    setHasSearched(true);
    try {
      // When searching for a specific garment type already present in the outfit,
      // score candidates against the remaining pieces rather than the item being swapped.
      const swapExcludeIds = new Set(
        targetCategory
          ? outfit.items
              .filter((it) => it.category.toLowerCase() === targetCategory.toLowerCase())
              .map((it) => it.id)
          : []
      );
      const contextIds = selectedBaseIds.filter((id) => !swapExcludeIds.has(id));
      const effectiveBaseIds = contextIds.length > 0 ? contextIds : selectedBaseIds;

      const res = await recommendationApi.retrieveCIR({
        partial_item_ids: effectiveBaseIds,
        target_category: targetCategory,
        target_description: tasteDesc,
        occasion: targetOccasion,
        style: outfit.style,
        top_k: 4
      });
      const filtered = targetCategory
        ? res.filter((m) => !swapExcludeIds.has(m.item.id))
        : res;
      setMatches(filtered);
    } catch (err: any) {
      alert(err.message || 'Could not find complementary pieces.');
    } finally {
      setSearching(false);
    }
  };

  const handleApplyCandidate = async (candidate: WardrobeItem) => {
    if (!onUpdateOutfit) return;
    setApplying(true);
    try {
      // Keep items from selected base (swapping out existing item of same category if present)
      const baseKept = outfit.items.filter((it) => selectedBaseIds.includes(it.id));
      const sameCatIdx = baseKept.findIndex(
        (it) => it.category.toLowerCase() === candidate.category.toLowerCase()
      );
      let newItems: WardrobeItem[];
      if (sameCatIdx >= 0) {
        newItems = [...baseKept];
        newItems[sameCatIdx] = candidate;
      } else {
        newItems = [...baseKept, candidate];
      }

      const evalRes = await recommendationApi.evaluateCompatibility(
        newItems.map((it) => it.id),
        targetOccasion,
        outfit.style
      );

      onUpdateOutfit({
        ...outfit,
        occasion: targetOccasion,
        items: newItems,
        compatibility_score: evalRes.overall_score ?? outfit.compatibility_score,
        attention_score: evalRes.attention_score ?? outfit.attention_score,
        color_score: evalRes.color_score ?? outfit.color_score,
        structure_score: evalRes.structure_score ?? outfit.structure_score,
        explanation: evalRes.explanations ?? outfit.explanation
      });
      setSelectedBaseIds(newItems.map((it) => it.id));
      setMatches([]);
    } catch (err: any) {
      alert(err.message || 'Could not update outfit.');
    } finally {
      setApplying(false);
    }
  };

  return (
    <div className="bg-white rounded-3xl border border-slate-200/90 shadow-sm hover:shadow-xl transition-all duration-300 overflow-hidden flex flex-col justify-between">
      {/* Header bar */}
      <div className="p-6 border-b border-slate-100 flex items-center justify-between">
        <div>
          <div className="flex items-center gap-2 mb-1">
            <span className="px-2.5 py-0.5 rounded-full text-[10px] font-bold tracking-wider uppercase bg-rose-50 text-rose-600 border border-rose-100">
              {outfit.occasion}
            </span>
            <span className="px-2.5 py-0.5 rounded-full text-[10px] font-medium bg-slate-100 text-slate-600 capitalize">
              {outfit.style}
            </span>
          </div>
          <h3 className="font-bold text-lg text-slate-900 tracking-tight">{outfit.name}</h3>
        </div>

        {/* Compatibility Score & Actions */}
        <div className="flex items-center gap-3">
          <div className={`flex flex-col items-center justify-center w-14 h-14 rounded-2xl bg-gradient-to-tr ${getScoreBadgeColor(outfit.compatibility_score)} shadow-lg`}>
            <span className="text-lg font-black leading-none">{Math.round(outfit.compatibility_score)}%</span>
            <span className="text-[9px] font-semibold uppercase tracking-wider opacity-90">Match</span>
          </div>

          {onSave && !isSaved && (
            <button
              onClick={() => onSave(outfit)}
              className="p-2.5 rounded-xl border border-slate-200 text-slate-600 hover:text-rose-500 hover:border-rose-200 hover:bg-rose-50/50 transition-all active:scale-95"
              title="Save to favorites"
            >
              <Heart className="w-5 h-5" />
            </button>
          )}

          {onRemove && outfit.id && (
            <button
              onClick={() => onRemove(outfit.id!)}
              className="p-2.5 rounded-xl border border-slate-200 text-slate-400 hover:text-rose-600 hover:border-rose-200 hover:bg-rose-50/50 transition-all active:scale-95"
              title="Remove from saved"
            >
              <Trash2 className="w-5 h-5" />
            </button>
          )}
        </div>
      </div>

      {/* Items Showcase Row */}
      <div className="p-6 bg-slate-50/60 border-b border-slate-100">
        {customizeOpen && (
          <p className="text-[11px] font-semibold text-indigo-700 mb-3 flex items-center gap-1.5">
            <CheckCircle2 className="w-3.5 h-3.5" />
            <span>Click items below to select which pieces from this pair you want complementary suggestions for:</span>
          </p>
        )}
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
          {outfit.items.map((item) => {
            const imageUrl = item.image_path
              ? `${API_BASE}/${item.image_path.replace(/^\.?\//, '')}`
              : undefined;
            const isSelected = selectedBaseIds.includes(item.id);

            return (
              <div
                key={item.id}
                onClick={() => customizeOpen && toggleBaseItem(item.id)}
                className={`bg-white rounded-2xl border p-3 flex flex-col items-center text-center shadow-2xs transition-all relative ${
                  customizeOpen ? 'cursor-pointer' : ''
                } ${
                  customizeOpen && isSelected
                    ? 'border-indigo-500 ring-2 ring-indigo-500/20'
                    : customizeOpen
                    ? 'border-slate-200 opacity-60 hover:opacity-100'
                    : 'border-slate-200/80 hover:border-slate-300'
                }`}
              >
                {customizeOpen && (
                  <div
                    className={`absolute top-2.5 right-2.5 w-5 h-5 rounded-full flex items-center justify-center text-[10px] font-bold ${
                      isSelected ? 'bg-indigo-600 text-white' : 'bg-slate-200 text-slate-500'
                    }`}
                  >
                    {isSelected && <Check className="w-3 h-3" />}
                  </div>
                )}

                <div className="w-full aspect-square rounded-xl bg-slate-100 overflow-hidden mb-2.5 flex items-center justify-center">
                  {imageUrl ? (
                    <img
                      src={imageUrl}
                      alt={item.subcategory || item.category}
                      className="w-full h-full object-cover"
                    />
                  ) : (
                    <Shirt className="w-8 h-8 text-slate-300 stroke-[1.2]" />
                  )}
                </div>
                <span className="text-[10px] font-bold text-slate-400 uppercase tracking-wider">
                  {item.category}
                </span>
                <p className="text-xs font-semibold text-slate-800 truncate w-full mt-0.5">
                  {item.subcategory || item.dominant_color}
                </p>
                <div className="flex items-center gap-1.5 mt-1.5">
                  <span
                    className="w-2 h-2 rounded-full border border-slate-300"
                    style={{ backgroundColor: item.dominant_hex || '#000' }}
                  />
                  <span className="text-[10px] text-slate-500 capitalize">{item.dominant_color}</span>
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* Interactive Complementary Customizer Drawer (Only on Generated Outfits!) */}
      {onUpdateOutfit && (
        <div className="border-b border-slate-100">
          <div className="px-6 py-3 bg-white flex items-center justify-between">
            <span className="text-[11px] text-slate-500 font-medium">
              Want to swap or add a matching piece for these garments?
            </span>
            <button
              type="button"
              onClick={() => setCustomizeOpen(!customizeOpen)}
              className={`flex items-center gap-1.5 px-3.5 py-1.5 rounded-xl text-xs font-bold transition-all ${
                customizeOpen
                  ? 'bg-indigo-600 text-white shadow-xs'
                  : 'bg-indigo-50 text-indigo-700 hover:bg-indigo-100'
              }`}
            >
              <SlidersHorizontal className="w-3.5 h-3.5" />
              <span>{customizeOpen ? 'Hide Pairing Options' : 'Change / Add Complementary Piece'}</span>
            </button>
          </div>

          {customizeOpen && (
            <div className="px-6 pb-6 pt-3 bg-indigo-50/40 space-y-4 text-xs animate-fade-in">
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                <div>
                  <label className="block font-semibold text-slate-700 mb-1 text-[10px] uppercase tracking-wider">
                    Piece to Change / Add
                  </label>
                  <select
                    value={targetCategory}
                    onChange={(e) => {
                      setTargetCategory(e.target.value);
                      setHasSearched(false);
                      setMatches([]);
                    }}
                    className="w-full px-3 py-2 rounded-xl bg-white border border-slate-200 focus:outline-none focus:ring-2 focus:ring-indigo-500/20 font-medium"
                  >
                    {TARGET_CATEGORIES.map((c) => (
                      <option key={c} value={c}>{c || 'Any Complementary Piece'}</option>
                    ))}
                  </select>
                </div>

                <div>
                  <label className="block font-semibold text-slate-700 mb-1 text-[10px] uppercase tracking-wider">
                    Target Occasion
                  </label>
                  <select
                    value={targetOccasion}
                    onChange={(e) => setTargetOccasion(e.target.value)}
                    className="w-full px-3 py-2 rounded-xl bg-white border border-slate-200 focus:outline-none focus:ring-2 focus:ring-indigo-500/20 font-medium capitalize"
                  >
                    {OCCASIONS.map((o) => (
                      <option key={o} value={o}>{o}</option>
                    ))}
                  </select>
                </div>

                <div>
                  <label className="block font-semibold text-slate-700 mb-1 text-[10px] uppercase tracking-wider">
                    Describe What You Want
                  </label>
                  <input
                    type="text"
                    value={tasteDesc}
                    onChange={(e) => setTasteDesc(e.target.value)}
                    placeholder="e.g. white sneakers, tailored coat, relaxed fit"
                    className="w-full px-3 py-2 rounded-xl bg-white border border-slate-200 focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
                  />
                </div>
              </div>

              <div className="flex items-center justify-between gap-2">
                <span className="text-[11px] text-slate-600">
                  Matching against <strong>{selectedBaseIds.length}</strong> selected item{selectedBaseIds.length === 1 ? '' : 's'} in this generated outfit
                </span>
                <button
                  type="button"
                  onClick={handleFindComplementary}
                  disabled={searching || selectedBaseIds.length === 0}
                  className="flex items-center gap-1.5 px-4 py-2 rounded-xl bg-slate-900 hover:bg-slate-800 text-white font-bold shadow-xs transition-all active:scale-95 disabled:opacity-50"
                >
                  {searching ? (
                    <>
                      <RefreshCw className="w-3.5 h-3.5 animate-spin" />
                      <span>Finding Matches...</span>
                    </>
                  ) : (
                    <>
                      <Search className="w-3.5 h-3.5" />
                      <span>Find Complementary Pieces</span>
                    </>
                  )}
                </button>
              </div>

              {matches.length > 0 && (
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 pt-2">
                  {matches.map((m) => {
                    const mImg = m.item.image_path
                      ? `${API_BASE}/${m.item.image_path.replace(/^\.?\//, '')}`
                      : undefined;
                    return (
                      <div
                        key={m.item.id}
                        className="p-3 rounded-2xl bg-white border border-indigo-100 flex items-center justify-between gap-3 shadow-2xs"
                      >
                        <div className="flex items-center gap-3 min-w-0">
                          <div className="w-11 h-11 rounded-xl bg-slate-100 overflow-hidden flex items-center justify-center shrink-0">
                            {mImg ? (
                              <img src={mImg} alt={m.item.subcategory} className="w-full h-full object-cover" />
                            ) : (
                              <Shirt className="w-5 h-5 text-slate-300" />
                            )}
                          </div>
                          <div className="min-w-0">
                            <p className="font-bold text-slate-900 truncate capitalize">
                              {m.item.subcategory || `${m.item.dominant_color} ${m.item.category}`}
                            </p>
                            <p className="text-[10px] text-slate-500 capitalize">
                              {m.item.category} · {m.item.dominant_color} ·{' '}
                              <span className="font-bold text-emerald-600">{Math.round(m.compatibility_score)}% Match</span>
                            </p>
                          </div>
                        </div>

                        <button
                          type="button"
                          onClick={() => handleApplyCandidate(m.item)}
                          disabled={applying}
                          className="px-3 py-1.5 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white font-bold text-[11px] shrink-0 flex items-center gap-1 transition-all active:scale-95 disabled:opacity-50"
                        >
                          <Plus className="w-3 h-3" />
                          <span>Use</span>
                        </button>
                      </div>
                    );
                  })}
                </div>
              )}

              {hasSearched && !searching && matches.length === 0 && (
                <div className="p-3.5 rounded-2xl bg-white/80 border border-indigo-100 text-slate-600 text-xs flex items-center justify-between gap-2">
                  <span>
                    No other matching <strong>{targetCategory || 'complementary'}</strong> items found in your wardrobe that fit this outfit&apos;s style and occasion.
                  </span>
                </div>
              )}
            </div>
          )}
        </div>
      )}

      {/* AI Explainability Section */}
      <div className="p-6 space-y-3">
        <div className="flex items-center justify-between text-xs font-semibold text-slate-700">
          <div className="flex items-center gap-2">
            <Sparkles className="w-4 h-4 text-amber-500" />
            <span>Why This Pairing Works</span>
          </div>
          <div className="flex items-center gap-1.5 px-2.5 py-1 rounded-md bg-slate-100 text-[10px] text-slate-600 font-mono">
            <Cpu className="w-3 h-3 text-indigo-500" />
            <span>Attention: {Math.round(outfit.attention_score)}%</span>
          </div>
        </div>

        <ul className="space-y-1.5">
          {outfit.explanation.map((reason, idx) => (
            <li key={idx} className="flex items-start gap-2 text-xs text-slate-600">
              <CheckCircle2 className="w-3.5 h-3.5 text-emerald-500 shrink-0 mt-0.5" />
              <span>{reason}</span>
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
};
