import React, { useEffect, useState } from 'react';
import { Shirt, Filter, Search, Heart, Sparkles, Plus, RefreshCw } from 'lucide-react';
import { ItemCard } from '../components/ItemCard';
import { WardrobeItem } from '../types';
import { wardrobeApi } from '../services/api';

interface WardrobePageProps {
  onSelectItem: (item: WardrobeItem) => void;
  onOpenAddModal: () => void;
}

const CATEGORIES = ['All', 'Tops', 'Shirts', 'Jeans', 'Trousers', 'Dresses', 'Jackets', 'Shoes', 'Bags', 'Accessories'];
const SEASONS = ['All', 'all-season', 'summer', 'winter', 'monsoon', 'spring'];

export const WardrobePage: React.FC<WardrobePageProps> = ({
  onSelectItem,
  onOpenAddModal
}) => {
  const [items, setItems] = useState<WardrobeItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [selectedCategory, setSelectedCategory] = useState('All');
  const [selectedSeason, setSelectedSeason] = useState('All');
  const [onlyFavorites, setOnlyFavorites] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');

  useEffect(() => {
    loadWardrobe();
  }, [selectedCategory, selectedSeason, onlyFavorites, searchQuery]);

  const loadWardrobe = async () => {
    setLoading(true);
    try {
      const res = await wardrobeApi.getItems({
        category: selectedCategory === 'All' ? undefined : selectedCategory,
        season: selectedSeason === 'All' ? undefined : selectedSeason,
        favorite: onlyFavorites ? true : undefined,
        search: searchQuery || undefined
      });
      setItems(res);
    } catch (err) {
      console.error('Error fetching wardrobe:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleFavoriteToggle = async (id: number) => {
    try {
      await wardrobeApi.toggleFavorite(id);
      setItems((prev) =>
        prev.map((it) => (it.id === id ? { ...it, favorite: !it.favorite } : it))
      );
    } catch (err) {
      console.error(err);
    }
  };

  const handleLogWear = async (id: number) => {
    try {
      const updated = await wardrobeApi.incrementWear(id);
      setItems((prev) => prev.map((it) => (it.id === id ? updated : it)));
    } catch (err) {
      console.error(err);
    }
  };

  const handleDelete = async (id: number) => {
    if (confirm('Are you sure you want to remove this garment from your wardrobe?')) {
      try {
        await wardrobeApi.deleteItem(id);
        setItems((prev) => prev.filter((it) => it.id !== id));
      } catch (err) {
        console.error(err);
      }
    }
  };

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Top Filter and Search Bar */}
      <div className="bg-white rounded-3xl border border-slate-200/90 p-5 shadow-xs space-y-4">
        <div className="flex flex-col sm:flex-row items-center justify-between gap-4">
          <div className="relative w-full sm:w-80">
            <Search className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              placeholder="Search by brand, category, style, color..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="w-full pl-10 pr-4 py-2 text-xs bg-slate-50 border border-slate-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-rose-500/20 focus:border-rose-400 text-slate-700"
            />
          </div>

          <div className="flex items-center gap-3 w-full sm:w-auto justify-end">
            <button
              onClick={() => setOnlyFavorites(!onlyFavorites)}
              className={`flex items-center gap-1.5 px-3.5 py-2 rounded-xl text-xs font-semibold border transition-all ${
                onlyFavorites
                  ? 'bg-rose-50 border-rose-200 text-rose-600'
                  : 'bg-white border-slate-200 text-slate-600 hover:bg-slate-50'
              }`}
            >
              <Heart className={`w-3.5 h-3.5 ${onlyFavorites ? 'fill-current' : ''}`} />
              <span>Favorites Only</span>
            </button>

            <select
              value={selectedSeason}
              onChange={(e) => setSelectedSeason(e.target.value)}
              className="px-3 py-2 rounded-xl text-xs font-semibold bg-slate-50 border border-slate-200 text-slate-700 focus:outline-none focus:ring-2 focus:ring-rose-500/20"
            >
              {SEASONS.map((s) => (
                <option key={s} value={s}>
                  Season: {s}
                </option>
              ))}
            </select>
          </div>
        </div>

        {/* Category Horizontal Filter Pills */}
        <div className="flex items-center gap-2 overflow-x-auto pb-1 scrollbar-none">
          {CATEGORIES.map((cat) => {
            const isActive = selectedCategory === cat;
            return (
              <button
                key={cat}
                onClick={() => setSelectedCategory(cat)}
                className={`px-3.5 py-1.5 rounded-full text-xs font-medium whitespace-nowrap transition-all ${
                  isActive
                    ? 'bg-slate-900 text-white shadow-xs'
                    : 'bg-slate-100 text-slate-600 hover:bg-slate-200'
                }`}
              >
                {cat}
              </button>
            );
          })}
        </div>
      </div>

      {/* Wardrobe Items Count Banner */}
      <div className="flex items-center justify-between px-2 text-xs text-slate-500 font-medium">
        <span>Showing {items.length} garments in your collection</span>
        <button
          onClick={loadWardrobe}
          className="flex items-center gap-1 hover:text-slate-800 transition-colors"
        >
          <RefreshCw className="w-3 h-3" />
          <span>Refresh</span>
        </button>
      </div>

      {/* Grid of Clothes */}
      {loading ? (
        <div className="py-20 text-center text-slate-400 text-xs">
          Loading digital closet...
        </div>
      ) : items.length > 0 ? (
        <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-6">
          {items.map((item) => (
            <ItemCard
              key={item.id}
              item={item}
              onSelect={onSelectItem}
              onFavoriteToggle={handleFavoriteToggle}
              onLogWear={handleLogWear}
              onDelete={handleDelete}
            />
          ))}
        </div>
      ) : (
        <div className="bg-white rounded-3xl border border-slate-200/90 p-12 text-center max-w-md mx-auto space-y-4 shadow-xs">
          <div className="w-14 h-14 rounded-2xl bg-rose-50 text-rose-500 flex items-center justify-center mx-auto">
            <Shirt className="w-7 h-7" />
          </div>
          <div>
            <h3 className="font-bold text-slate-800 text-base">No clothes match your filter</h3>
            <p className="text-xs text-slate-400 mt-1">
              Try adjusting your category/season filter, or add new clothing pieces to your collection.
            </p>
          </div>
          <button
            onClick={onOpenAddModal}
            className="inline-flex items-center gap-2 px-5 py-2.5 bg-gradient-to-r from-rose-500 to-amber-500 text-white rounded-xl text-xs font-bold shadow-md shadow-rose-500/20 hover:from-rose-600 hover:to-amber-600 transition-all"
          >
            <Plus className="w-4 h-4" />
            <span>Add Clothing</span>
          </button>
        </div>
      )}
    </div>
  );
};
