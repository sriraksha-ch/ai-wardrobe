import React, { useState, useRef } from 'react';
import { X, Upload, Sparkles, Check, Loader2, Shirt, Camera, Palette, Tag, Compass, Calendar } from 'lucide-react';
import { wardrobeApi } from '../services/api';
import { WardrobeItem, AIImageAnalysis } from '../types';

interface UploadModalProps {
  isOpen: boolean;
  onClose: () => void;
  onItemAdded: (item: WardrobeItem) => void;
}

const CATEGORIES = [
  'Tops', 'Shirts', 'T-Shirts', 'Blouses', 'Sweaters', 'Jackets',
  'Jeans', 'Trousers', 'Skirts', 'Dresses', 'Traditional Wear',
  'Shoes', 'Bags', 'Accessories'
];

const STYLES = ['casual', 'smart casual', 'formal', 'streetwear', 'ethnic', 'athleisure', 'minimalist', 'vintage'];
const OCCASIONS = ['college', 'casual outing', 'work', 'party', 'formal', 'date night', 'workout'];
const SEASONS = ['all-season', 'summer', 'winter', 'monsoon', 'spring'];

export const UploadModal: React.FC<UploadModalProps> = ({
  isOpen,
  onClose,
  onItemAdded
}) => {
  const [file, setFile] = useState<File | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [analyzing, setAnalyzing] = useState(false);
  const [saving, setSaving] = useState(false);
  const [analysis, setAnalysis] = useState<AIImageAnalysis | null>(null);

  const [category, setCategory] = useState('Tops');
  const [subcategory, setSubcategory] = useState('');
  const [dominantColor, setDominantColor] = useState('black');
  const [dominantHex, setDominantHex] = useState('#000000');
  const [style, setStyle] = useState('casual');
  const [occasion, setOccasion] = useState('college');
  const [season, setSeason] = useState('all-season');
  const [material, setMaterial] = useState('cotton');

  const fileInputRef = useRef<HTMLInputElement>(null);

  if (!isOpen) return null;

  const handleFileChange = async (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      const selectedFile = e.target.files[0];
      setFile(selectedFile);
      setPreviewUrl(URL.createObjectURL(selectedFile));

      // Trigger automatic AI analysis
      setAnalyzing(true);
      const fd = new FormData();
      fd.append('file', selectedFile);

      try {
        const res = await wardrobeApi.analyzeImage(fd);
        setAnalysis(res);
        if (res.category) setCategory(res.category);
        if (res.subcategory) setSubcategory(res.subcategory);
        if (res.dominant_color) setDominantColor(res.dominant_color);
        if (res.dominant_hex) setDominantHex(res.dominant_hex);
        if (res.style) setStyle(res.style);
        if (res.occasion) setOccasion(res.occasion);
        if (res.season) setSeason(res.season);
      } catch (err) {
        console.error('AI image analysis error:', err);
      } finally {
        setAnalyzing(false);
      }
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);

    try {
      if (file) {
        const fd = new FormData();
        fd.append('file', file);
        fd.append('category', category);
        fd.append('subcategory', subcategory || `${dominantColor} ${category}`);
        fd.append('dominant_color', dominantColor);
        fd.append('style', style);
        fd.append('occasion', occasion);
        fd.append('season', season);
        fd.append('material', material);
        // Brand and Price are omitted when adding existing wardrobe clothes!

        const newItem = await wardrobeApi.uploadItem(fd);
        onItemAdded(newItem);
      } else {
        // Manual creation without image
        const newItem = await wardrobeApi.createItem({
          category,
          subcategory: subcategory || `${dominantColor} ${category}`,
          dominant_color: dominantColor,
          dominant_hex: dominantHex,
          style,
          occasion,
          season,
          material,
          wear_count: 0
        });
        onItemAdded(newItem);
      }
      onClose();
    } catch (err: any) {
      alert(err.message || 'Error saving clothing item.');
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/60 backdrop-blur-sm animate-fade-in overflow-y-auto">
      <div className="bg-white rounded-3xl max-w-2xl w-full border border-slate-200 shadow-2xl overflow-hidden my-8">
        <div className="px-6 py-4 border-b border-slate-100 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Camera className="w-5 h-5 text-rose-500" />
            <h3 className="font-bold text-slate-900 text-lg">Add to Wardrobe</h3>
          </div>
          <button
            onClick={onClose}
            className="p-2 rounded-full text-slate-400 hover:text-slate-600 hover:bg-slate-100 transition-colors"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="p-6 space-y-6 max-h-[75vh] overflow-y-auto">
          {/* Image Upload Area */}
          <div>
            <div
              onClick={() => fileInputRef.current?.click()}
              className="border-2 border-dashed border-slate-200 hover:border-rose-400 rounded-2xl p-6 text-center cursor-pointer transition-all bg-slate-50/50 hover:bg-rose-50/20 flex flex-col items-center justify-center min-h-[170px]"
            >
              {previewUrl ? (
                <div className="relative group w-36 h-36 rounded-2xl overflow-hidden shadow-md">
                  <img src={previewUrl} alt="Preview" className="w-full h-full object-cover" />
                  <div className="absolute inset-0 bg-black/40 opacity-0 group-hover:opacity-100 transition-opacity flex items-center justify-center text-white text-xs font-semibold">
                    Change Photo
                  </div>
                </div>
              ) : (
                <>
                  <div className="w-12 h-12 rounded-2xl bg-rose-50 border border-rose-100 flex items-center justify-center text-rose-500 mb-2">
                    <Upload className="w-6 h-6" />
                  </div>
                  <p className="text-sm font-bold text-slate-800">
                    Upload Garment Photo
                  </p>
                  <p className="text-xs text-slate-400 mt-0.5">
                    AI automatically detects color, style, category & occasion
                  </p>
                </>
              )}
              <input
                ref={fileInputRef}
                type="file"
                accept="image/*"
                onChange={handleFileChange}
                className="hidden"
              />
            </div>

            {/* AI Auto-Detection Feedback Banner */}
            {analyzing && (
              <div className="mt-3 p-3.5 rounded-xl bg-indigo-50 border border-indigo-100 flex items-center gap-2.5 text-xs text-indigo-700 animate-pulse font-medium">
                <Loader2 className="w-4 h-4 animate-spin text-indigo-600" />
                <span>AI is scanning colors, silhouette cut, style aesthetic, and occasion...</span>
              </div>
            )}

            {analysis && !analyzing && (
              <div className="mt-3 p-4 rounded-2xl bg-gradient-to-r from-emerald-50 to-teal-50 border border-emerald-200/80 text-xs text-emerald-900 space-y-2">
                <div className="flex items-center justify-between font-bold">
                  <div className="flex items-center gap-1.5 text-emerald-900">
                    <Sparkles className="w-4 h-4 text-emerald-600" />
                    <span>AI Recognized Attributes ({Math.round(analysis.confidence * 100)}% Match)</span>
                  </div>
                  <span className="text-[10px] uppercase font-bold text-emerald-700 bg-emerald-100/70 px-2 py-0.5 rounded">
                    Verified
                  </span>
                </div>

                <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 pt-1 text-[11px]">
                  <div className="bg-white/80 p-2 rounded-xl border border-emerald-100">
                    <span className="text-slate-400 block text-[9px] uppercase font-bold">Color</span>
                    <div className="flex items-center gap-1.5 mt-0.5 font-bold text-slate-800 capitalize">
                      <span
                        className="w-2.5 h-2.5 rounded-full border border-slate-300"
                        style={{ backgroundColor: analysis.dominant_hex || '#000' }}
                      />
                      <span>{analysis.dominant_color}</span>
                    </div>
                  </div>

                  <div className="bg-white/80 p-2 rounded-xl border border-emerald-100">
                    <span className="text-slate-400 block text-[9px] uppercase font-bold">Category</span>
                    <span className="font-bold text-slate-800 block mt-0.5">{analysis.category}</span>
                  </div>

                  <div className="bg-white/80 p-2 rounded-xl border border-emerald-100">
                    <span className="text-slate-400 block text-[9px] uppercase font-bold">Style</span>
                    <span className="font-bold text-slate-800 block mt-0.5 capitalize">{analysis.style || style}</span>
                  </div>

                  <div className="bg-white/80 p-2 rounded-xl border border-emerald-100">
                    <span className="text-slate-400 block text-[9px] uppercase font-bold">Occasion</span>
                    <span className="font-bold text-slate-800 block mt-0.5 capitalize">{analysis.occasion || occasion}</span>
                  </div>
                </div>
              </div>
            )}
          </div>

          {/* Form Fields: Quick Adjustment without Brand or Price */}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-xs">
            <div>
              <label className="block font-semibold text-slate-700 mb-1">Category</label>
              <select
                value={category}
                onChange={(e) => setCategory(e.target.value)}
                className="w-full px-3 py-2 rounded-xl bg-slate-50 border border-slate-200 focus:outline-none focus:ring-2 focus:ring-rose-500/20"
              >
                {CATEGORIES.map((c) => (
                  <option key={c} value={c}>{c}</option>
                ))}
              </select>
            </div>

            <div>
              <label className="block font-semibold text-slate-700 mb-1">Subcategory / Cut</label>
              <input
                type="text"
                value={subcategory}
                onChange={(e) => setSubcategory(e.target.value)}
                placeholder="e.g. Slim Denim Jeans"
                className="w-full px-3 py-2 rounded-xl bg-slate-50 border border-slate-200 focus:outline-none focus:ring-2 focus:ring-rose-500/20"
              />
            </div>

            <div>
              <label className="block font-semibold text-slate-700 mb-1">Color</label>
              <input
                type="text"
                value={dominantColor}
                onChange={(e) => setDominantColor(e.target.value)}
                placeholder="e.g. black, navy, white"
                className="w-full px-3 py-2 rounded-xl bg-slate-50 border border-slate-200 focus:outline-none focus:ring-2 focus:ring-rose-500/20 capitalize"
              />
            </div>

            <div>
              <label className="block font-semibold text-slate-700 mb-1">Style Aesthetic</label>
              <select
                value={style}
                onChange={(e) => setStyle(e.target.value)}
                className="w-full px-3 py-2 rounded-xl bg-slate-50 border border-slate-200 focus:outline-none focus:ring-2 focus:ring-rose-500/20 capitalize"
              >
                {STYLES.map((s) => (
                  <option key={s} value={s}>{s}</option>
                ))}
              </select>
            </div>

            <div>
              <label className="block font-semibold text-slate-700 mb-1">Occasion</label>
              <select
                value={occasion}
                onChange={(e) => setOccasion(e.target.value)}
                className="w-full px-3 py-2 rounded-xl bg-slate-50 border border-slate-200 focus:outline-none focus:ring-2 focus:ring-rose-500/20 capitalize"
              >
                {OCCASIONS.map((o) => (
                  <option key={o} value={o}>{o}</option>
                ))}
              </select>
            </div>

            <div>
              <label className="block font-semibold text-slate-700 mb-1">Season</label>
              <select
                value={season}
                onChange={(e) => setSeason(e.target.value)}
                className="w-full px-3 py-2 rounded-xl bg-slate-50 border border-slate-200 focus:outline-none focus:ring-2 focus:ring-rose-500/20 capitalize"
              >
                {SEASONS.map((s) => (
                  <option key={s} value={s}>{s}</option>
                ))}
              </select>
            </div>
          </div>

          {/* Submit Action */}
          <div className="pt-4 border-t border-slate-100 flex items-center justify-end gap-3">
            <button
              type="button"
              onClick={onClose}
              className="px-4 py-2 rounded-xl text-xs font-semibold text-slate-600 hover:bg-slate-100 transition-colors"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={saving}
              className="flex items-center gap-2 px-6 py-2.5 rounded-xl text-xs font-semibold bg-gradient-to-r from-rose-500 to-amber-500 hover:from-rose-600 hover:to-amber-600 text-white shadow-md shadow-rose-500/20 transition-all active:scale-95 disabled:opacity-50"
            >
              {saving ? (
                <>
                  <Loader2 className="w-4 h-4 animate-spin" />
                  <span>Adding to Wardrobe...</span>
                </>
              ) : (
                <>
                  <Check className="w-4 h-4" />
                  <span>Confirm & Add to Wardrobe</span>
                </>
              )}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};
