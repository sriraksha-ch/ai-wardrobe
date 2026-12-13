import React, { useEffect, useState } from 'react';
import { BarChart3, AlertTriangle, Copy, Palette, Shirt, RefreshCw, Sparkles } from 'lucide-react';
import { GapAnalysisData } from '../types';
import { intelligenceApi, API_BASE } from '../services/api';

const getImageUrl = (path?: string) =>
  path ? `${API_BASE}/${path.replace(/^\.?\//, '')}` : undefined;

const isAccessoryCategory = (cat?: string) => {
  const c = (cat || '').toLowerCase().trim();
  return c === 'accessories' || c === 'bags';
};

export const WardrobeAnalysisPage: React.FC = () => {
  const [gapData, setGapData] = useState<GapAnalysisData | null>(null);
  const [duplicates, setDuplicates] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [pairingTab, setPairingTab] = useState<'staples' | 'isolated'>('staples');

  useEffect(() => {
    loadAnalysis();
  }, []);

  const loadAnalysis = async () => {
    setLoading(true);
    try {
      const [gaps, dups] = await Promise.all([
        intelligenceApi.getGaps(),
        intelligenceApi.getDuplicates()
      ]);
      setGapData(gaps);
      setDuplicates(dups.duplicate_pairs || []);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-8 animate-fade-in">
      {/* Title Card */}
      <div className="bg-white rounded-3xl border border-slate-200/90 p-6 sm:p-8 shadow-xs flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-2xl bg-indigo-500/10 border border-indigo-500/20 text-indigo-500 flex items-center justify-center">
            <BarChart3 className="w-5 h-5" />
          </div>
          <div>
            <h2 className="text-xl font-bold text-slate-900 tracking-tight">Wardrobe Intelligence & Gap Analysis</h2>
            <p className="text-xs text-slate-500 font-medium">
              Data-driven insights into silhouette imbalances, color repetition, and garment pairing versatility
            </p>
          </div>
        </div>

        <button
          onClick={loadAnalysis}
          className="flex items-center gap-1.5 px-3 py-1.5 rounded-xl border border-slate-200 text-xs font-semibold text-slate-600 hover:bg-slate-50"
        >
          <RefreshCw className="w-3.5 h-3.5" />
          <span>Refresh Analysis</span>
        </button>
      </div>

      {loading ? (
        <div className="py-20 text-center text-slate-400 text-xs">
          Computing wardrobe gaps and vector similarities...
        </div>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* Card 1: Missing Categories & Gaps */}
          <div className="bg-white rounded-3xl border border-slate-200/90 p-6 shadow-xs space-y-4">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <AlertTriangle className="w-4 h-4 text-rose-500" />
                <h3 className="font-bold text-slate-900 text-base">Category Gaps & Missing Pieces</h3>
              </div>
              <span className="text-xs font-bold text-rose-600 bg-rose-50 px-2.5 py-0.5 rounded-full">
                {gapData?.gaps.length || 0} Gaps
              </span>
            </div>

            <div className="space-y-3">
              {gapData?.gaps.map((gap, i) => (
                <div key={i} className="p-4 rounded-2xl bg-slate-50 border border-slate-100 space-y-1.5">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-bold text-slate-800">{gap.category}</span>
                    <span className={`text-[10px] font-bold uppercase px-2 py-0.5 rounded-md ${
                      gap.severity === 'high' ? 'bg-rose-100 text-rose-700' : 'bg-amber-100 text-amber-700'
                    }`}>
                      {gap.severity} Priority
                    </span>
                  </div>
                  <p className="text-xs text-slate-600">{gap.message}</p>
                  <p className="text-xs font-semibold text-indigo-600 pt-1">
                    Recommendation: {gap.recommendation}
                  </p>
                </div>
              ))}

              {(!gapData?.gaps || gapData.gaps.length === 0) && (
                <p className="text-xs text-slate-400 py-6 text-center">
                  Your wardrobe categories are currently balanced.
                </p>
              )}
            </div>
          </div>

          {/* Card 2: Color Saturation & Concentration */}
          <div className="bg-white rounded-3xl border border-slate-200/90 p-6 shadow-xs space-y-4">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Palette className="w-4 h-4 text-amber-500" />
                <h3 className="font-bold text-slate-900 text-base">Color Palette Distribution</h3>
              </div>
              <span className="text-xs font-bold text-slate-500 bg-slate-100 px-2.5 py-0.5 rounded-full">
                {Object.keys(gapData?.color_counts || {}).length} Colors
              </span>
            </div>

            <div className="space-y-3">
              {Object.entries(gapData?.color_counts || {}).map(([col, count]) => {
                const total = gapData?.total_items || 1;
                const pct = Math.round((count / total) * 100);
                const isRepeated = pct >= 35;
                return (
                  <div key={col} className="space-y-1">
                    <div className="flex justify-between text-xs font-semibold">
                      <span className="text-slate-700 capitalize flex items-center gap-1.5">
                        <span>{col}</span>
                        {isRepeated && (
                          <span className="text-[10px] font-bold text-amber-600 bg-amber-50 px-1.5 rounded">
                            Concentrated
                          </span>
                        )}
                      </span>
                      <span className="text-slate-400 font-mono">{count} items ({pct}%)</span>
                    </div>
                    <div className="w-full h-2 bg-slate-100 rounded-full overflow-hidden">
                      <div
                        className={`h-full rounded-full transition-all duration-700 ${
                          isRepeated ? 'bg-amber-500' : 'bg-slate-700'
                        }`}
                        style={{ width: `${pct}%` }}
                      />
                    </div>
                  </div>
                );
              })}

              {gapData?.repeated_colors && gapData.repeated_colors.length > 0 && (
                <div className="p-3.5 rounded-2xl bg-amber-50/70 border border-amber-200/80 text-xs text-amber-800 space-y-1 mt-4">
                  <div className="font-bold text-amber-900">Stylist Note on Color Palette:</div>
                  {gapData.repeated_colors.map((c, idx) => (
                    <p key={idx}>{c}</p>
                  ))}
                </div>
              )}
            </div>
          </div>

          {/* Card 3: Similar Items (Visual Comparison Only) */}
          <div className="bg-white rounded-3xl border border-slate-200/90 p-6 shadow-xs space-y-4">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Copy className="w-4 h-4 text-purple-500" />
                <h3 className="font-bold text-slate-900 text-base">Similar Clothes</h3>
              </div>
              <span className="text-xs font-bold text-purple-600 bg-purple-50 px-2.5 py-0.5 rounded-full">
                {duplicates.length} Pairs
              </span>
            </div>

            {duplicates.length > 0 ? (
              <div className="space-y-3 max-h-72 overflow-y-auto pr-1">
                {duplicates.map((dup, i) => {
                  const img1 = getImageUrl(dup.item1.image_path);
                  const img2 = getImageUrl(dup.item2.image_path);
                  return (
                    <div key={i} className="p-3 rounded-2xl bg-slate-50 border border-slate-100 flex items-center justify-between gap-3">
                      <div className="flex items-center gap-3 min-w-0">
                        <div className="flex items-center -space-x-2 shrink-0">
                          <div className="w-12 h-12 rounded-xl bg-white border border-slate-200 overflow-hidden flex items-center justify-center shadow-2xs">
                            {img1 ? <img src={img1} alt={dup.item1.category} className="w-full h-full object-cover" /> : <Shirt className="w-5 h-5 text-slate-300" />}
                          </div>
                          <div className="w-12 h-12 rounded-xl bg-white border border-slate-200 overflow-hidden flex items-center justify-center shadow-2xs">
                            {img2 ? <img src={img2} alt={dup.item2.category} className="w-full h-full object-cover" /> : <Shirt className="w-5 h-5 text-slate-300" />}
                          </div>
                        </div>
                        <div className="min-w-0">
                          <p className="text-xs font-bold text-slate-900 truncate">
                            {dup.item1.subcategory || dup.item1.category} ↔ {dup.item2.subcategory || dup.item2.category}
                          </p>
                          <p className="text-[11px] text-slate-500 capitalize">
                            {dup.item1.category} · {dup.item1.dominant_color} / {dup.item2.dominant_color}
                          </p>
                        </div>
                      </div>
                      <span className="text-[11px] font-bold text-purple-700 bg-purple-100 px-2.5 py-1 rounded-full shrink-0">
                        {Math.round(dup.similarity_pct)}% similar
                      </span>
                    </div>
                  );
                })}
              </div>
            ) : (
              <div className="p-8 text-center bg-slate-50 rounded-2xl text-xs text-slate-400">
                No similar garments found in your closet.
              </div>
            )}
          </div>

          {/* Card 4: Item Pairing & Isolated Category */}
          <div className="bg-white rounded-3xl border border-slate-200/90 p-6 shadow-xs space-y-4">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Sparkles className="w-4 h-4 text-indigo-500" />
                <h3 className="font-bold text-slate-900 text-base">Item Pairing & Isolated Items</h3>
              </div>
              <span className="text-[11px] font-bold text-indigo-700 bg-indigo-50 px-2.5 py-0.5 rounded-full border border-indigo-100">
                {gapData?.total_outfit_combinations || 0} Outfits Possible
              </span>
            </div>

            <div className="grid grid-cols-2 gap-2 p-1 bg-slate-100 rounded-xl text-xs font-semibold">
              <button
                type="button"
                onClick={() => setPairingTab('staples')}
                className={`py-1.5 px-3 rounded-lg transition-all ${
                  pairingTab === 'staples'
                    ? 'bg-white text-indigo-600 shadow-xs'
                    : 'text-slate-600 hover:text-slate-900'
                }`}
              >
                Core Staples ({gapData?.versatile_items?.length || 0})
              </button>
              <button
                type="button"
                onClick={() => setPairingTab('isolated')}
                className={`py-1.5 px-3 rounded-lg transition-all ${
                  pairingTab === 'isolated'
                    ? 'bg-white text-rose-600 shadow-xs'
                    : 'text-slate-600 hover:text-slate-900'
                }`}
              >
                Isolated Category ({gapData?.isolated_items?.length || 0})
              </button>
            </div>

            <div className="space-y-2.5 max-h-72 overflow-y-auto pr-1">
              {pairingTab === 'staples' ? (
                gapData?.versatile_items && gapData.versatile_items.length > 0 ? (
                  gapData.versatile_items.map((itemProfile, i) => {
                    const img = getImageUrl(itemProfile.item.image_path);
                    const isAcc = isAccessoryCategory(itemProfile.item.category);
                    return (
                      <div
                        key={i}
                        className="p-3 rounded-2xl bg-indigo-50/50 border border-indigo-100/80 flex items-center justify-between gap-3 text-xs"
                      >
                        <div className="flex items-center gap-3 min-w-0">
                          <div className="w-11 h-11 rounded-xl bg-white border border-indigo-100 overflow-hidden flex items-center justify-center shrink-0">
                            {img ? <img src={img} alt={itemProfile.item.category} className="w-full h-full object-cover" /> : <Shirt className="w-5 h-5 text-slate-300" />}
                          </div>
                          <div className="min-w-0">
                            <p className="font-bold text-slate-900 truncate">
                              {itemProfile.item.subcategory || `${itemProfile.item.dominant_color} ${itemProfile.item.category}`}
                            </p>
                            <p className="text-[11px] text-slate-500 capitalize">
                              {isAcc ? 'Accessory' : 'Clothing'} · {itemProfile.item.category} · {itemProfile.item.dominant_color}
                            </p>
                          </div>
                        </div>
                        <span className="px-2.5 py-0.5 rounded-full bg-indigo-100 text-indigo-700 font-bold font-mono text-[11px] shrink-0">
                          {itemProfile.match_count} pairs
                        </span>
                      </div>
                    );
                  })
                ) : (
                  <p className="text-xs text-slate-400 py-6 text-center">
                    No core staples found yet.
                  </p>
                )
              ) : (
                gapData?.isolated_items && gapData.isolated_items.length > 0 ? (
                  <div className="space-y-3">
                    {(['clothing', 'accessory'] as const).map((groupType) => {
                      const groupItems = gapData.isolated_items!.filter((p) =>
                        groupType === 'accessory'
                          ? isAccessoryCategory(p.item.category)
                          : !isAccessoryCategory(p.item.category)
                      );
                      if (groupItems.length === 0) return null;
                      return (
                        <div key={groupType} className="space-y-2">
                          <div className="text-[10px] font-bold uppercase tracking-wider text-slate-500 px-1">
                            {groupType === 'accessory' ? 'Accessory' : 'Clothing'} ({groupItems.length})
                          </div>
                          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
                            {groupItems.map((itemProfile, idx) => {
                              const img = getImageUrl(itemProfile.item.image_path);
                              return (
                                <div
                                  key={idx}
                                  className="p-2.5 rounded-2xl bg-rose-50/50 border border-rose-100/80 flex items-center gap-3 text-xs"
                                >
                                  <div className="w-14 h-14 rounded-xl bg-white border border-rose-100 overflow-hidden flex items-center justify-center shrink-0">
                                    {img ? <img src={img} alt={itemProfile.item.category} className="w-full h-full object-cover" /> : <Shirt className="w-5 h-5 text-slate-300" />}
                                  </div>
                                  <div className="min-w-0 flex-1">
                                    <p className="font-bold text-slate-900 truncate">
                                      {itemProfile.item.subcategory || `${itemProfile.item.dominant_color} ${itemProfile.item.category}`}
                                    </p>
                                    <p className="text-[11px] text-slate-500 capitalize truncate">
                                      {itemProfile.item.category} · {itemProfile.item.dominant_color}
                                    </p>
                                    <span className="inline-block mt-1 px-2 py-0.5 rounded-full bg-rose-100 text-rose-700 font-bold font-mono text-[10px]">
                                      {itemProfile.match_count} matches
                                    </span>
                                  </div>
                                </div>
                              );
                            })}
                          </div>
                        </div>
                      );
                    })}
                  </div>
                ) : (
                  <p className="text-xs text-slate-400 py-6 text-center">
                    No isolated items found.
                  </p>
                )
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
