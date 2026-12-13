import React from 'react';
import { Heart, Plus, Sparkles, Shirt, Eye, Trash2 } from 'lucide-react';
import { WardrobeItem } from '../types';
import { API_BASE } from '../services/api';

interface ItemCardProps {
  item: WardrobeItem;
  onSelect?: (item: WardrobeItem) => void;
  onFavoriteToggle?: (id: number) => void;
  onLogWear?: (id: number) => void;
  onDelete?: (id: number) => void;
}

export const ItemCard: React.FC<ItemCardProps> = ({
  item,
  onSelect,
  onFavoriteToggle,
  onLogWear,
  onDelete
}) => {
  const imageUrl = item.image_path
    ? `${API_BASE}/${item.image_path.replace(/^\.?\//, '')}`
    : undefined;

  return (
    <div className="group bg-white rounded-2xl border border-slate-200/90 shadow-xs hover:shadow-xl transition-all duration-300 overflow-hidden flex flex-col justify-between">
      {/* Image container */}
      <div className="relative aspect-4/5 w-full bg-slate-100 overflow-hidden flex items-center justify-center">
        {imageUrl ? (
          <img
            src={imageUrl}
            alt={item.subcategory || item.category}
            className="w-full h-full object-cover group-hover:scale-105 transition-transform duration-500"
            onError={(e) => {
              (e.target as HTMLElement).style.display = 'none';
            }}
          />
        ) : (
          <div className="flex flex-col items-center justify-center text-slate-400 gap-2 p-4 text-center">
            <Shirt className="w-12 h-12 stroke-[1.2] text-slate-300" />
            <span className="text-[11px] font-medium text-slate-400">Digital Silhouette</span>
          </div>
        )}

        {/* Favorite badge */}
        {onFavoriteToggle && (
          <button
            onClick={(e) => {
              e.stopPropagation();
              onFavoriteToggle(item.id);
            }}
            className={`absolute top-3 right-3 w-8 h-8 rounded-full flex items-center justify-center backdrop-blur-md transition-transform active:scale-90 shadow-sm ${
              item.favorite
                ? 'bg-rose-500 text-white shadow-rose-500/30'
                : 'bg-white/80 text-slate-600 hover:text-rose-500 hover:bg-white'
            }`}
          >
            <Heart className={`w-4 h-4 ${item.favorite ? 'fill-current' : ''}`} />
          </button>
        )}

        {/* Pairing matches pill */}
        <div className="absolute bottom-3 left-3 px-2.5 py-1 rounded-full bg-slate-900/80 backdrop-blur-md text-[11px] text-white font-medium flex items-center gap-1.5 shadow-sm">
          <Sparkles className="w-3 h-3 text-amber-400" />
          <span>{item.match_count !== undefined ? `${item.match_count} outfit pairs` : 'AI Indexed'}</span>
        </div>
      </div>

      {/* Item info */}
      <div className="p-4 flex-1 flex flex-col justify-between">
        <div>
          <div className="flex items-center justify-between gap-2 mb-1.5">
            <span className="text-[11px] font-bold uppercase tracking-wider text-rose-600 bg-rose-50 px-2 py-0.5 rounded-md">
              {item.category}
            </span>
            <div className="flex items-center gap-1.5">
              <span
                className="w-2.5 h-2.5 rounded-full border border-slate-300 shadow-2xs"
                style={{ backgroundColor: item.dominant_hex || '#000000' }}
              />
              <span className="text-[11px] text-slate-500 capitalize">{item.dominant_color}</span>
            </div>
          </div>

          <h3 className="font-semibold text-slate-800 text-sm tracking-tight truncate group-hover:text-rose-600 transition-colors">
            {item.subcategory || `${item.dominant_color} ${item.category}`}
          </h3>

          <div className="flex flex-wrap gap-1.5 mt-2">
            {item.style && (
              <span className="text-[10px] text-slate-600 bg-slate-100 px-2 py-0.5 rounded-md capitalize">
                {item.style}
              </span>
            )}
            {item.occasion && (
              <span className="text-[10px] text-slate-600 bg-slate-100 px-2 py-0.5 rounded-md capitalize">
                {item.occasion}
              </span>
            )}
          </div>
        </div>

        {/* Quick action footer */}
        <div className="mt-4 pt-3 border-t border-slate-100 flex items-center justify-between gap-2">
          {onSelect && (
            <button
              onClick={() => onSelect(item)}
              className="flex-1 flex items-center justify-center gap-1.5 py-1.5 px-3 rounded-lg text-xs font-semibold text-indigo-700 bg-indigo-50 hover:bg-indigo-100 transition-colors"
            >
              <Sparkles className="w-3.5 h-3.5 text-indigo-500" />
              <span>Matches & Styling</span>
            </button>
          )}

          {onDelete && (
            <button
              onClick={() => onDelete(item.id)}
              title="Delete item"
              className="flex items-center justify-center p-1.5 rounded-lg text-xs font-medium text-slate-400 hover:text-rose-600 hover:bg-rose-50 transition-colors"
            >
              <Trash2 className="w-4 h-4" />
            </button>
          )}
        </div>
      </div>
    </div>
  );
};
