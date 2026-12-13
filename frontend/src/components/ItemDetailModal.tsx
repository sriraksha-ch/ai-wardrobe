import React, { useEffect, useState } from 'react';
import { X, Heart, Plus, Sparkles, Shirt, Layers, DollarSign, Calendar, Tag } from 'lucide-react';
import { WardrobeItem } from '../types';
import { API_BASE, recommendationApi } from '../services/api';

interface ItemDetailModalProps {
  item: WardrobeItem | null;
  onClose: () => void;
  onFavoriteToggle: (id: number) => void;
  onLogWear: (id: number) => void;
  onSelectSimilarItem?: (item: WardrobeItem) => void;
}

export const ItemDetailModal: React.FC<ItemDetailModalProps> = ({
  item,
  onClose,
  onFavoriteToggle,
  onLogWear,
  onSelectSimilarItem
}) => {
  const [similarItems, setSimilarItems] = useState<any[]>([]);
  const [complementaryItems, setComplementaryItems] = useState<any[]>([]);
  const [loadingExtras, setLoadingExtras] = useState(false);

  useEffect(() => {
    if (!item) return;
    setLoadingExtras(true);
    Promise.all([
      recommendationApi.getSimilar(item.id).catch(() => []),
      recommendationApi.getComplementary(item.id).catch(() => [])
    ]).then(([sim, comp]) => {
      setSimilarItems(sim);
      setComplementaryItems(comp);
      setLoadingExtras(false);
    });
  }, [item?.id]);

  if (!item) return null;

  const imageUrl = item.image_path
    ? `${API_BASE}/${item.image_path.replace(/^\.?\//, '')}`
    : undefined;

  let secondaryList: string[] = [];
  try {
    secondaryList = JSON.parse(item.secondary_colors || '[]');
  } catch {
    secondaryList = [];
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/60 backdrop-blur-sm animate-fade-in overflow-y-auto">
      <div className="bg-white rounded-3xl max-w-4xl w-full border border-slate-200 shadow-2xl overflow-hidden my-8">
        {/* Header */}
        <div className="px-6 py-4 border-b border-slate-100 flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <span className="text-xs font-bold uppercase tracking-wider text-rose-600 bg-rose-50 px-2.5 py-1 rounded-full">
              {item.category}
            </span>
            <h3 className="font-bold text-slate-900 text-lg">
              {item.subcategory || item.dominant_color}
            </h3>
          </div>
          <button
            onClick={onClose}
            className="p-2 rounded-full text-slate-400 hover:text-slate-600 hover:bg-slate-100 transition-colors"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Content Body */}
        <div className="p-6 grid grid-cols-1 md:grid-cols-2 gap-8 max-h-[75vh] overflow-y-auto">
          {/* Left Column: Image and wear actions */}
          <div>
            <div className="aspect-square w-full rounded-2xl bg-slate-100 overflow-hidden flex items-center justify-center border border-slate-200/80 mb-4">
              {imageUrl ? (
                <img src={imageUrl} alt={item.subcategory} className="w-full h-full object-cover" />
              ) : (
                <Shirt className="w-20 h-20 text-slate-300 stroke-[1.2]" />
              )}
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div className="flex items-center justify-center gap-1.5 py-2.5 px-3 rounded-xl text-xs font-bold bg-indigo-50 border border-indigo-100 text-indigo-700">
                <Sparkles className="w-4 h-4 text-indigo-500" />
                <span>{item.match_count !== undefined ? `${item.match_count} Matches in Closet` : `${complementaryItems.length} Matches`}</span>
              </div>

              <button
                onClick={() => onFavoriteToggle(item.id)}
                className={`flex items-center justify-center gap-2 py-2.5 px-4 rounded-xl text-xs font-semibold border transition-all active:scale-95 ${
                  item.favorite
                    ? 'bg-rose-50 border-rose-200 text-rose-600'
                    : 'border-slate-200 text-slate-700 hover:bg-slate-50'
                }`}
              >
                <Heart className={`w-4 h-4 ${item.favorite ? 'fill-current' : ''}`} />
                <span>{item.favorite ? 'Favorited' : 'Favorite'}</span>
              </button>
            </div>
          </div>

          {/* Right Column: Metadata and AI Analysis */}
          <div className="space-y-6">
            <div>
              <h4 className="text-xs font-bold text-slate-400 uppercase tracking-wider mb-3">
                Garment Attributes
              </h4>
              <div className="grid grid-cols-2 gap-3 text-xs">
                <div className="p-3 rounded-xl bg-slate-50 border border-slate-100">
                  <span className="text-slate-400 text-[10px] block uppercase font-semibold">Dominant Color</span>
                  <div className="flex items-center gap-2 mt-1">
                    <span
                      className="w-3.5 h-3.5 rounded-full border border-slate-300"
                      style={{ backgroundColor: item.dominant_hex || '#000' }}
                    />
                    <span className="font-semibold text-slate-800 capitalize">{item.dominant_color}</span>
                  </div>
                </div>

                <div className="p-3 rounded-xl bg-slate-50 border border-slate-100">
                  <span className="text-slate-400 text-[10px] block uppercase font-semibold">Style / Occasion</span>
                  <p className="font-semibold text-slate-800 mt-1 capitalize">
                    {item.style} · {item.occasion}
                  </p>
                </div>

                <div className="p-3 rounded-xl bg-slate-50 border border-slate-100">
                  <span className="text-slate-400 text-[10px] block uppercase font-semibold">Material & Pattern</span>
                  <p className="font-semibold text-slate-800 mt-1 capitalize">
                    {item.material} ({item.pattern})
                  </p>
                </div>

                <div className="p-3 rounded-xl bg-slate-50 border border-slate-100">
                  <span className="text-slate-400 text-[10px] block uppercase font-semibold">Pairing Versatility</span>
                  <p className="font-bold text-indigo-600 mt-1">
                    {item.match_count !== undefined ? `${item.match_count} Pairs` : `${complementaryItems.length} Pairs`}
                    <span className="text-[10px] text-slate-400 font-normal ml-1">in closet</span>
                  </p>
                </div>
              </div>
            </div>

            {/* Secondary Colors */}
            {secondaryList.length > 0 && (
              <div>
                <h4 className="text-xs font-bold text-slate-400 uppercase tracking-wider mb-2">
                  Accent & Secondary Colors
                </h4>
                <div className="flex flex-wrap gap-2">
                  {secondaryList.map((c, i) => (
                    <span
                      key={i}
                      className="px-2.5 py-1 rounded-full text-xs font-medium bg-slate-100 text-slate-700 capitalize"
                    >
                      {c}
                    </span>
                  ))}
                </div>
              </div>
            )}

            {/* AI Vector Similarity: Similar items in wardrobe */}
            <div>
              <div className="flex items-center gap-1.5 text-xs font-bold text-slate-800 uppercase tracking-wider mb-3">
                <Sparkles className="w-3.5 h-3.5 text-amber-500" />
                <span>Visually Similar In Your Wardrobe</span>
              </div>
              {loadingExtras ? (
                <p className="text-xs text-slate-400">Comparing vector embeddings...</p>
              ) : similarItems.length === 0 ? (
                <p className="text-xs text-slate-500 bg-slate-50 p-3 rounded-xl">
                  No near-identical duplicate pieces found. Unique wardrobe piece!
                </p>
              ) : (
                <div className="grid grid-cols-3 gap-2">
                  {similarItems.slice(0, 3).map((sim, i) => (
                    <div
                      key={i}
                      onClick={() => onSelectSimilarItem && onSelectSimilarItem(sim.item)}
                      className="p-2 rounded-xl border border-slate-200 bg-white hover:border-slate-300 transition-all cursor-pointer text-center"
                    >
                      <p className="text-[11px] font-semibold text-slate-800 truncate">
                        {sim.item.subcategory || sim.item.category}
                      </p>
                      <span className="text-[10px] font-bold text-rose-600">
                        {sim.similarity_pct}% similar
                      </span>
                    </div>
                  ))}
                </div>
              )}
            </div>

            {/* AI Complementary Pairings */}
            <div>
              <div className="flex items-center gap-1.5 text-xs font-bold text-slate-800 uppercase tracking-wider mb-3">
                <Layers className="w-3.5 h-3.5 text-indigo-500" />
                <span>Recommended Complementary Pairings</span>
              </div>
              {loadingExtras ? (
                <p className="text-xs text-slate-400">Computing compatibility...</p>
              ) : complementaryItems.length === 0 ? (
                <p className="text-xs text-slate-500 bg-slate-50 p-3 rounded-xl">
                  Add more bottoms and shoes to unlock complementary pairings.
                </p>
              ) : (
                <div className="space-y-2">
                  {complementaryItems.slice(0, 3).map((comp, i) => (
                    <div
                      key={i}
                      className="p-2.5 rounded-xl border border-slate-100 bg-slate-50 flex items-center justify-between"
                    >
                      <div>
                        <p className="text-xs font-semibold text-slate-800">
                          {comp.item.category}: {comp.item.subcategory || comp.item.dominant_color}
                        </p>
                        <p className="text-[10px] text-slate-500 truncate max-w-xs">
                          {comp.reasons[0] || 'High color and stylistic compatibility'}
                        </p>
                      </div>
                      <span className="text-xs font-bold text-emerald-600 bg-emerald-50 px-2 py-0.5 rounded-md">
                        {Math.round(comp.compatibility_score)}%
                      </span>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
