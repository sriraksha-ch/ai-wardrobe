import React, { useEffect, useState } from 'react';
import { Heart, Shirt, Sparkles, BookmarkCheck } from 'lucide-react';
import { ItemCard } from '../components/ItemCard';
import { OutfitCard } from '../components/OutfitCard';
import { WardrobeItem, Outfit } from '../types';
import { favoritesApi, wardrobeApi } from '../services/api';

interface FavoritesPageProps {
  onSelectItem: (item: WardrobeItem) => void;
}

export const FavoritesPage: React.FC<FavoritesPageProps> = ({ onSelectItem }) => {
  const [tab, setTab] = useState<'clothes' | 'outfits'>('clothes');
  const [clothes, setClothes] = useState<WardrobeItem[]>([]);
  const [outfits, setOutfits] = useState<Outfit[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadFavorites();
  }, [tab]);

  const loadFavorites = async () => {
    setLoading(true);
    try {
      if (tab === 'clothes') {
        const res = await favoritesApi.getFavoriteClothes();
        setClothes(res);
      } else {
        const res = await favoritesApi.getFavoriteOutfits();
        setOutfits(res);
      }
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const handleRemoveOutfit = async (id: number) => {
    try {
      await favoritesApi.removeOutfit(id);
      setOutfits((prev) => prev.filter((o) => o.id !== id));
    } catch (err) {
      console.error(err);
    }
  };

  const handleFavoriteToggle = async (id: number) => {
    try {
      await wardrobeApi.toggleFavorite(id);
      setClothes((prev) => prev.filter((it) => it.id !== id));
    } catch (err) {
      console.error(err);
    }
  };

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="bg-white rounded-3xl border border-slate-200/90 p-6 sm:p-8 shadow-xs flex flex-col sm:flex-row items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-2xl bg-rose-500/10 border border-rose-500/20 text-rose-500 flex items-center justify-center">
            <Heart className="w-5 h-5 fill-current" />
          </div>
          <div>
            <h2 className="text-xl font-bold text-slate-900 tracking-tight">Curated Favorites</h2>
            <p className="text-xs text-slate-500 font-medium">
              Your most cherished wardrobe staples and favorite styled outfits
            </p>
          </div>
        </div>

        {/* Tab Switcher */}
        <div className="flex items-center p-1 rounded-2xl bg-slate-100 border border-slate-200">
          <button
            onClick={() => setTab('clothes')}
            className={`flex items-center gap-2 px-4 py-2 rounded-xl text-xs font-semibold transition-all ${
              tab === 'clothes'
                ? 'bg-white text-slate-900 shadow-xs'
                : 'text-slate-600 hover:text-slate-900'
            }`}
          >
            <Shirt className="w-3.5 h-3.5" />
            <span>Clothes ({clothes.length})</span>
          </button>
          <button
            onClick={() => setTab('outfits')}
            className={`flex items-center gap-2 px-4 py-2 rounded-xl text-xs font-semibold transition-all ${
              tab === 'outfits'
                ? 'bg-white text-slate-900 shadow-xs'
                : 'text-slate-600 hover:text-slate-900'
            }`}
          >
            <BookmarkCheck className="w-3.5 h-3.5" />
            <span>Outfits ({outfits.length})</span>
          </button>
        </div>
      </div>

      {loading ? (
        <div className="py-20 text-center text-slate-400 text-xs">
          Loading favorites...
        </div>
      ) : tab === 'clothes' ? (
        clothes.length > 0 ? (
          <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-6">
            {clothes.map((item) => (
              <ItemCard
                key={item.id}
                item={item}
                onSelect={onSelectItem}
                onFavoriteToggle={handleFavoriteToggle}
              />
            ))}
          </div>
        ) : (
          <div className="bg-white rounded-3xl border border-slate-200/90 p-12 text-center max-w-md mx-auto space-y-3">
            <Heart className="w-10 h-10 text-slate-300 mx-auto stroke-[1.2]" />
            <h4 className="font-bold text-slate-800 text-sm">No favorited clothes yet</h4>
            <p className="text-xs text-slate-500">
              Click the heart icon on any garment in your wardrobe to pin it here.
            </p>
          </div>
        )
      ) : outfits.length > 0 ? (
        <div className="space-y-6">
          {outfits.map((outfit) => (
            <OutfitCard
              key={outfit.id}
              outfit={outfit}
              isSaved={true}
              onRemove={handleRemoveOutfit}
            />
          ))}
        </div>
      ) : (
        <div className="bg-white rounded-3xl border border-slate-200/90 p-12 text-center max-w-md mx-auto space-y-3">
          <BookmarkCheck className="w-10 h-10 text-slate-300 mx-auto stroke-[1.2]" />
          <h4 className="font-bold text-slate-800 text-sm">No favorited outfits yet</h4>
          <p className="text-xs text-slate-500">
            Generate combinations in the Outfit Generator and save them for instant lookbook access.
          </p>
        </div>
      )}
    </div>
  );
};
