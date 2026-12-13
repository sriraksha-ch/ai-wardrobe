import React, { useEffect, useState } from 'react';
import { BookmarkCheck, Heart, Sparkles, Shirt, Trash2 } from 'lucide-react';
import { OutfitCard } from '../components/OutfitCard';
import { Outfit } from '../types';
import { favoritesApi } from '../services/api';

export const SavedOutfitsPage: React.FC = () => {
  const [savedOutfits, setSavedOutfits] = useState<Outfit[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadSaved();
  }, []);

  const loadSaved = async () => {
    setLoading(true);
    try {
      const res = await favoritesApi.getFavoriteOutfits();
      setSavedOutfits(res);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const handleRemove = async (outfitId: number) => {
    if (confirm('Remove this outfit from your saved collection?')) {
      try {
        await favoritesApi.removeOutfit(outfitId);
        setSavedOutfits((prev) => prev.filter((o) => o.id !== outfitId));
      } catch (err) {
        console.error(err);
      }
    }
  };

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="bg-white rounded-3xl border border-slate-200/90 p-6 sm:p-8 shadow-xs flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-2xl bg-rose-500/10 border border-rose-500/20 text-rose-500 flex items-center justify-center">
            <BookmarkCheck className="w-5 h-5" />
          </div>
          <div>
            <h2 className="text-xl font-bold text-slate-900 tracking-tight">Saved Outfits</h2>
            <p className="text-xs text-slate-500 font-medium">
              Your favorite curated looks ready for quick rotation
            </p>
          </div>
        </div>

        <span className="text-xs font-bold text-slate-500 bg-slate-100 px-3 py-1.5 rounded-full">
          {savedOutfits.length} Outfits Saved
        </span>
      </div>

      {loading ? (
        <div className="py-20 text-center text-slate-400 text-xs">
          Loading saved ensembles...
        </div>
      ) : savedOutfits.length > 0 ? (
        <div className="space-y-6">
          {savedOutfits.map((outfit) => (
            <OutfitCard
              key={outfit.id}
              outfit={outfit}
              isSaved={true}
              onRemove={handleRemove}
            />
          ))}
        </div>
      ) : (
        <div className="bg-white rounded-3xl border border-slate-200/90 p-12 text-center max-w-md mx-auto space-y-3">
          <Heart className="w-10 h-10 text-slate-300 mx-auto stroke-[1.2]" />
          <h4 className="font-bold text-slate-800 text-sm">No saved outfits yet</h4>
          <p className="text-xs text-slate-500">
            Generate outfits in the Outfit Generator and click the heart icon to save your favorite looks here.
          </p>
        </div>
      )}
    </div>
  );
};
