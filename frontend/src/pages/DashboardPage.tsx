import React, { useEffect, useState } from 'react';
import {
  Shirt,
  Sparkles,
  BarChart3,
  DollarSign,
  TrendingDown,
  Palette,
  AlertTriangle,
  ArrowRight,
  Eye,
  Plus
} from 'lucide-react';
import { StatCard } from '../components/StatCard';
import { ItemCard } from '../components/ItemCard';
import { WardrobeItem, WardrobeStats, GapAnalysisData, Outfit } from '../types';
import { intelligenceApi, wardrobeApi, favoritesApi } from '../services/api';

interface DashboardPageProps {
  onNavigate: (page: string) => void;
  onSelectItem: (item: WardrobeItem) => void;
  onOpenAddModal: () => void;
}

export const DashboardPage: React.FC<DashboardPageProps> = ({
  onNavigate,
  onSelectItem,
  onOpenAddModal
}) => {
  const [stats, setStats] = useState<WardrobeStats | null>(null);
  const [gapsData, setGapsData] = useState<GapAnalysisData | null>(null);
  const [recentItems, setRecentItems] = useState<WardrobeItem[]>([]);
  const [favoriteOutfits, setFavoriteOutfits] = useState<Outfit[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadDashboard();
  }, []);

  const loadDashboard = async () => {
    setLoading(true);
    try {
      const [s, g, items, favOutfits] = await Promise.all([
        intelligenceApi.getStats().catch(() => null),
        intelligenceApi.getGaps().catch(() => null),
        wardrobeApi.getItems().catch(() => []),
        favoritesApi.getFavoriteOutfits().catch(() => [])
      ]);
      setStats(s);
      setGapsData(g);
      setRecentItems(items.slice(0, 4));
      setFavoriteOutfits(favOutfits.slice(0, 2));
    } catch (err) {
      console.error('Dashboard load error:', err);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-8 animate-fade-in">
      {/* Hero Styling Banner */}
      <div className="relative rounded-3xl overflow-hidden bg-gradient-to-r from-slate-900 via-indigo-950 to-slate-900 border border-slate-800 p-8 sm:p-10 shadow-xl">
        <div className="relative z-10 max-w-2xl">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-rose-500/20 border border-rose-500/30 text-rose-300 text-[11px] font-semibold mb-4">
            <Sparkles className="w-3.5 h-3.5" />
            <span>AI Wardrobe Intelligence Activated</span>
          </div>
          <h2 className="text-2xl sm:text-3xl font-black text-white tracking-tight leading-snug">
            Curate conscious outfits with self-attention & vision intelligence.
          </h2>
          <p className="text-slate-400 text-xs sm:text-sm mt-3 leading-relaxed">
            Your personal AI analyzes color harmony, clothing categories, and combinatorial pairing potential to recommend styling that makes the most of every piece you own.
          </p>
          <div className="flex flex-wrap items-center gap-3 mt-6">
            <button
              onClick={() => onNavigate('outfits')}
              className="flex items-center gap-2 px-5 py-2.5 bg-gradient-to-r from-rose-500 to-amber-500 hover:from-rose-600 hover:to-amber-600 text-white rounded-xl text-xs font-bold shadow-md shadow-rose-500/20 transition-all active:scale-95"
            >
              <Sparkles className="w-4 h-4" />
              <span>Generate Today's Outfit</span>
            </button>
            <button
              onClick={onOpenAddModal}
              className="flex items-center gap-2 px-5 py-2.5 bg-slate-800/90 hover:bg-slate-700 text-slate-200 border border-slate-700 rounded-xl text-xs font-semibold transition-all"
            >
              <Plus className="w-4 h-4" />
              <span>Add Clothing Item</span>
            </button>
          </div>
        </div>
      </div>

      {/* KPI Stats Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
        <StatCard
          title="Total Clothes"
          value={stats?.total_items || 0}
          subtitle="Indexed in digital closet"
          icon={Shirt}
          color="rose"
        />
        <StatCard
          title="Top Category"
          value={stats?.most_common_category || 'N/A'}
          subtitle="Dominant classification"
          icon={BarChart3}
          color="purple"
        />
        <StatCard
          title="Top Color"
          value={stats?.most_common_color || 'N/A'}
          subtitle="Primary palette base"
          icon={Palette}
          color="amber"
        />
        <StatCard
          title="Pairing Versatility"
          value={`${stats?.average_matches_per_item || 0} pairs`}
          subtitle="Average matches per piece"
          icon={Sparkles}
          color="emerald"
        />
        <StatCard
          title="Wardrobe Gaps"
          value={gapsData?.gaps?.length || 0}
          subtitle="Actionable styling alerts"
          icon={AlertTriangle}
          color="blue"
        />
      </div>

      {/* Two Column Section: Category Distribution + AI Insights */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Category Distribution Bar Chart */}
        <div className="lg:col-span-2 bg-white rounded-3xl border border-slate-200/90 p-6 shadow-xs">
          <div className="flex items-center justify-between mb-6">
            <div>
              <h3 className="font-bold text-slate-900 text-base">Wardrobe Category Distribution</h3>
              <p className="text-xs text-slate-400 mt-0.5">Real-time breakdown of current apparel balance</p>
            </div>
            <button
              onClick={() => onNavigate('analysis')}
              className="text-xs font-semibold text-rose-600 hover:text-rose-700 flex items-center gap-1"
            >
              <span>Full Analysis</span>
              <ArrowRight className="w-3.5 h-3.5" />
            </button>
          </div>

          {stats?.category_distribution && Object.keys(stats.category_distribution).length > 0 ? (
            <div className="space-y-3.5">
              {Object.entries(stats.category_distribution).map(([cat, count]) => {
                const total = stats.total_items || 1;
                const pct = Math.round((count / total) * 100);
                return (
                  <div key={cat} className="space-y-1">
                    <div className="flex justify-between text-xs font-semibold">
                      <span className="text-slate-700 capitalize">{cat}</span>
                      <span className="text-slate-400 font-mono">{count} items ({pct}%)</span>
                    </div>
                    <div className="w-full h-2.5 bg-slate-100 rounded-full overflow-hidden">
                      <div
                        className="h-full bg-gradient-to-r from-rose-500 to-amber-500 rounded-full transition-all duration-700"
                        style={{ width: `${pct}%` }}
                      />
                    </div>
                  </div>
                );
              })}
            </div>
          ) : (
            <div className="py-12 text-center text-slate-400 text-xs">
              Upload your first clothing items to generate wardrobe distribution charts.
            </div>
          )}
        </div>

        {/* AI Gaps & Recommendations Preview */}
        <div className="bg-white rounded-3xl border border-slate-200/90 p-6 shadow-xs flex flex-col justify-between">
          <div>
            <div className="flex items-center justify-between mb-4">
              <div className="flex items-center gap-2">
                <Sparkles className="w-4 h-4 text-amber-500" />
                <h3 className="font-bold text-slate-900 text-base">Wardrobe Gaps</h3>
              </div>
              <span className="text-[11px] font-bold text-amber-600 bg-amber-50 px-2.5 py-0.5 rounded-full border border-amber-200">
                {gapsData?.gaps?.length || 0} Alerts
              </span>
            </div>

            <div className="space-y-3 mt-4">
              {(gapsData?.gaps || []).slice(0, 3).map((gap, i) => (
                <div key={i} className="p-3.5 rounded-2xl bg-slate-50 border border-slate-100 space-y-1">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-bold text-slate-800">{gap.category}</span>
                    <span className={`text-[10px] font-bold uppercase px-2 py-0.5 rounded-md ${
                      gap.severity === 'high' ? 'bg-rose-100 text-rose-700' : 'bg-amber-100 text-amber-700'
                    }`}>
                      {gap.severity}
                    </span>
                  </div>
                  <p className="text-[11px] text-slate-600 leading-snug">{gap.message}</p>
                </div>
              ))}
              {(!gapsData?.gaps || gapsData.gaps.length === 0) && (
                <p className="text-xs text-slate-400 py-6 text-center">
                  No critical wardrobe imbalances detected!
                </p>
              )}
            </div>
          </div>

          <button
            onClick={() => onNavigate('analysis')}
            className="w-full mt-4 py-2.5 rounded-xl border border-slate-200 text-xs font-semibold text-slate-700 hover:bg-slate-50 transition-colors flex items-center justify-center gap-1.5"
          >
            <span>Explore Gap Analysis</span>
            <ArrowRight className="w-3.5 h-3.5" />
          </button>
        </div>
      </div>

      {/* Recent Wardrobe Additions */}
      <div className="bg-white rounded-3xl border border-slate-200/90 p-6 shadow-xs">
        <div className="flex items-center justify-between mb-6">
          <div>
            <h3 className="font-bold text-slate-900 text-base">Recent Closet Additions</h3>
            <p className="text-xs text-slate-400 mt-0.5">Quick access to your most recently uploaded garments</p>
          </div>
          <button
            onClick={() => onNavigate('wardrobe')}
            className="text-xs font-semibold text-rose-600 hover:text-rose-700 flex items-center gap-1"
          >
            <span>View All Clothes</span>
            <ArrowRight className="w-3.5 h-3.5" />
          </button>
        </div>

        {recentItems.length > 0 ? (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            {recentItems.map((item) => (
              <ItemCard
                key={item.id}
                item={item}
                onSelect={onSelectItem}
                onFavoriteToggle={async () => {
                  await wardrobeApi.toggleFavorite(item.id);
                  loadDashboard();
                }}
                onLogWear={async () => {
                  await wardrobeApi.incrementWear(item.id);
                  loadDashboard();
                }}
              />
            ))}
          </div>
        ) : (
          <div className="py-12 text-center text-slate-400 text-xs">
            Your wardrobe is empty. Click "Add Clothing" to upload your first garment photo!
          </div>
        )}
      </div>
    </div>
  );
};
