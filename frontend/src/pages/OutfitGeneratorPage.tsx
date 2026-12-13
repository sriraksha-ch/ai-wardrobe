import React, { useState, useEffect } from 'react';
import {
  Wand2,
  Sparkles,
  RefreshCw,
  Shirt,
  CheckCircle2,
  Cpu,
  Database
} from 'lucide-react';
import { OutfitCard } from '../components/OutfitCard';
import { Outfit, WardrobeItem } from '../types';
import { recommendationApi, wardrobeApi, favoritesApi, evaluationApi } from '../services/api';

interface OutfitGeneratorPageProps {
  onSelectItem?: (item: WardrobeItem) => void;
}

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

const SEASONS = ['all-season', 'summer', 'winter', 'monsoon', 'spring'];

const STYLES = [
  'casual',
  'smart casual',
  'formal',
  'streetwear',
  'minimalist',
  'athleisure',
  'party',
  'ethnic'
];

const REAL_LIFE_EXAMPLES = [
  {
    label: 'Campus Everyday',
    occasion: 'college / campus',
    style: 'casual',
    season: 'all-season',
    description: 'crisp tee or plaid shirt with blue denim jeans and white sneakers'
  },
  {
    label: 'Office Presentation',
    occasion: 'formal presentation',
    style: 'formal',
    season: 'all-season',
    description: 'tailored blazer over crisp blouse and dark trousers with black boots'
  },
  {
    label: 'Weekend Brunch',
    occasion: 'weekend brunch',
    style: 'smart casual',
    season: 'spring',
    description: 'relaxed knit sweater or striped shirt with leather bag and sunglasses'
  },
  {
    label: 'Dinner Date',
    occasion: 'date night',
    style: 'party',
    season: 'summer',
    description: 'dress or sleek skirt paired with heels and clutch bag'
  },
  {
    label: 'Minimalist Commute',
    occasion: 'office / work',
    style: 'minimalist',
    season: 'all-season',
    description: 'black and beige tailored layers with everyday tote'
  },
  {
    label: 'Travel / Airport',
    occasion: 'travel / airport',
    style: 'streetwear',
    season: 'all-season',
    description: 'comfortable zipper sweater, relaxed denim, sneakers and backpack'
  }
];

export const OutfitGeneratorPage: React.FC<OutfitGeneratorPageProps> = () => {
  const [occasion, setOccasion] = useState('college / campus');
  const [season, setSeason] = useState('all-season');
  const [style, setStyle] = useState('casual');
  const [description, setDescription] = useState('');
  const [anchorItemId, setAnchorItemId] = useState<number | undefined>(undefined);
  const [wardrobeItems, setWardrobeItems] = useState<WardrobeItem[]>([]);

  const [outfits, setOutfits] = useState<Outfit[]>([]);
  const [loading, setLoading] = useState(false);
  const [hasGenerated, setHasGenerated] = useState(false);
  const [saveSuccessMsg, setSaveSuccessMsg] = useState('');
  const [evalInfo, setEvalInfo] = useState<any>(null);

  useEffect(() => {
    wardrobeApi.getItems().then(setWardrobeItems).catch(console.error);
    evaluationApi.getFramework().then(setEvalInfo).catch(() => {});
  }, []);

  const handleGenerate = async (overrideParams?: {
    occasion?: string;
    season?: string;
    style?: string;
    description?: string;
  }) => {
    setHasGenerated(true);
    setLoading(true);
    setSaveSuccessMsg('');
    try {
      const res = await recommendationApi.generateOutfits({
        occasion: overrideParams?.occasion ?? occasion,
        season: overrideParams?.season ?? season,
        style: overrideParams?.style ?? style,
        description: overrideParams?.description ?? description,
        anchor_item_id: anchorItemId
      });
      setOutfits(res);
    } catch (err: any) {
      console.error(err);
      if (wardrobeItems.length > 0) {
        alert(err.message || 'Error generating outfits. Please upload more clothes.');
      }
    } finally {
      setLoading(false);
    }
  };

  const applyPresetExample = (preset: typeof REAL_LIFE_EXAMPLES[number]) => {
    setOccasion(preset.occasion);
    setStyle(preset.style);
    setSeason(preset.season);
    setDescription(preset.description);
    handleGenerate({
      occasion: preset.occasion,
      style: preset.style,
      season: preset.season,
      description: preset.description
    });
  };

  const handleUpdateGeneratedOutfit = (index: number, updated: Outfit) => {
    setOutfits((prev) => prev.map((o, idx) => (idx === index ? updated : o)));
    setSaveSuccessMsg('Updated outfit pairing with your selected complementary piece!');
    setTimeout(() => setSaveSuccessMsg(''), 3500);
  };

  const handleSaveOutfit = async (outfit: Outfit) => {
    try {
      await favoritesApi.saveOutfit({
        name: outfit.name,
        occasion: outfit.occasion,
        season: outfit.season,
        style: outfit.style,
        compatibility_score: outfit.compatibility_score,
        attention_score: outfit.attention_score,
        item_ids: outfit.items.map((it) => it.id),
        explanation: outfit.explanation
      });
      setSaveSuccessMsg(`Saved "${outfit.name}" to your favorite outfits!`);
      setTimeout(() => setSaveSuccessMsg(''), 4000);
    } catch (err: any) {
      alert(err.message || 'Could not save outfit.');
    }
  };

  const cpAuc = evalInfo?.metrics?.outfit_compatibility?.measured?.test_cp_auc;
  const totalOutfits = evalInfo?.dataset?.total_outfits;

  return (
    <div className="space-y-8 animate-fade-in">
      {/* Control Panel Card */}
      <div className="bg-white rounded-3xl border border-slate-200/90 p-6 sm:p-8 shadow-xs space-y-6">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-2xl bg-amber-500/10 border border-amber-500/20 text-amber-500 flex items-center justify-center">
              <Wand2 className="w-5 h-5" />
            </div>
            <div>
              <h2 className="text-xl font-bold text-slate-900 tracking-tight">AI Outfit Generator</h2>
              <p className="text-xs text-slate-500 font-medium">
                Pick an occasion, style, or real-life vibe to get the top 2 highest-match outfits, then customize any item inside them
              </p>
            </div>
          </div>

          {cpAuc && (
            <div className="inline-flex items-center gap-2 px-3 py-1.5 rounded-xl bg-slate-900 text-white text-[11px] font-medium shrink-0">
              <Database className="w-3.5 h-3.5 text-amber-400" />
              <span>Polyvore Trained ({totalOutfits} outfits)</span>
            </div>
          )}
        </div>

        {/* Real-Life Scenario Quick Presets */}
        <div>
          <label className="block font-semibold text-slate-500 mb-2 uppercase tracking-wider text-[10px]">
            Quick Real-Life Scenarios
          </label>
          <div className="flex flex-wrap gap-2">
            {REAL_LIFE_EXAMPLES.map((ex) => (
              <button
                key={ex.label}
                type="button"
                onClick={() => applyPresetExample(ex)}
                className={`px-3 py-1.5 rounded-xl text-xs font-semibold border transition-all ${
                  description === ex.description
                    ? 'bg-rose-500 border-rose-500 text-white shadow-xs'
                    : 'bg-slate-50 border-slate-200 text-slate-700 hover:bg-rose-50 hover:border-rose-200 hover:text-rose-700'
                }`}
              >
                {ex.label}
              </button>
            ))}
          </div>
        </div>

        {saveSuccessMsg && (
          <div className="p-3.5 rounded-xl bg-emerald-50 border border-emerald-200 text-xs text-emerald-800 font-medium flex items-center gap-2">
            <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0" />
            <span>{saveSuccessMsg}</span>
          </div>
        )}

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 text-xs">
          <div>
            <label className="block font-semibold text-slate-700 mb-1.5 uppercase tracking-wider text-[10px]">
              Occasion Target
            </label>
            <select
              value={occasion}
              onChange={(e) => setOccasion(e.target.value)}
              className="w-full px-3.5 py-2.5 rounded-xl bg-slate-50 border border-slate-200 text-slate-800 font-medium focus:outline-none focus:ring-2 focus:ring-rose-500/20 capitalize"
            >
              {OCCASIONS.map((o) => (
                <option key={o} value={o}>{o}</option>
              ))}
            </select>
          </div>

          <div>
            <label className="block font-semibold text-slate-700 mb-1.5 uppercase tracking-wider text-[10px]">
              Season &amp; Weather
            </label>
            <select
              value={season}
              onChange={(e) => setSeason(e.target.value)}
              className="w-full px-3.5 py-2.5 rounded-xl bg-slate-50 border border-slate-200 text-slate-800 font-medium focus:outline-none focus:ring-2 focus:ring-rose-500/20 capitalize"
            >
              {SEASONS.map((s) => (
                <option key={s} value={s}>{s}</option>
              ))}
            </select>
          </div>

          <div>
            <label className="block font-semibold text-slate-700 mb-1.5 uppercase tracking-wider text-[10px]">
              Style Aesthetic
            </label>
            <select
              value={style}
              onChange={(e) => setStyle(e.target.value)}
              className="w-full px-3.5 py-2.5 rounded-xl bg-slate-50 border border-slate-200 text-slate-800 font-medium focus:outline-none focus:ring-2 focus:ring-rose-500/20 capitalize"
            >
              {STYLES.map((st) => (
                <option key={st} value={st}>{st}</option>
              ))}
            </select>
          </div>

          <div>
            <label className="block font-semibold text-slate-700 mb-1.5 uppercase tracking-wider text-[10px]">
              Anchor Garment (Optional)
            </label>
            <select
              value={anchorItemId || ''}
              onChange={(e) => setAnchorItemId(e.target.value ? Number(e.target.value) : undefined)}
              className="w-full px-3.5 py-2.5 rounded-xl bg-slate-50 border border-slate-200 text-slate-800 font-medium focus:outline-none focus:ring-2 focus:ring-rose-500/20"
            >
              <option value="">No Anchor (AI picks best match)</option>
              {wardrobeItems.map((it) => (
                <option key={it.id} value={it.id}>
                  {it.category}: {it.subcategory || it.dominant_color} ({it.dominant_color})
                </option>
              ))}
            </select>
          </div>

          <div className="sm:col-span-2 lg:col-span-4">
            <label className="block font-semibold text-slate-700 mb-1.5 uppercase tracking-wider text-[10px]">
              Describe Your Taste / What You Want to Wear (Optional)
            </label>
            <input
              type="text"
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder="e.g. tailored blazer with dark trousers and leather boots for a client pitch"
              className="w-full px-4 py-2.5 rounded-xl bg-slate-50 border border-slate-200 text-slate-800 font-medium focus:outline-none focus:ring-2 focus:ring-rose-500/20"
            />
          </div>
        </div>

        <div className="pt-4 border-t border-slate-100 flex items-center justify-between">
          <div className="flex items-center gap-2 text-xs text-slate-500">
            <Cpu className="w-4 h-4 text-indigo-500" />
            <span>Showing Top 2 Highest-Confidence Outfits</span>
          </div>

          <button
            onClick={() => handleGenerate()}
            disabled={loading}
            className="flex items-center gap-2 px-6 py-3 bg-gradient-to-r from-rose-500 to-amber-500 hover:from-rose-600 hover:to-amber-600 text-white rounded-xl text-xs font-bold shadow-md shadow-rose-500/20 transition-all active:scale-95 disabled:opacity-50"
          >
            {loading ? (
              <>
                <RefreshCw className="w-4 h-4 animate-spin" />
                <span>Selecting Top 2 Pairs...</span>
              </>
            ) : (
              <>
                <Sparkles className="w-4 h-4" />
                <span>Generate Top 2 Outfits</span>
              </>
            )}
          </button>
        </div>
      </div>

      {/* Generated Outfits Display */}
      {loading ? (
        <div className="py-20 text-center text-slate-400 text-xs">
          Evaluating all wardrobe combinations and selecting the top 2 highest-percentage matches...
        </div>
      ) : outfits.length > 0 ? (
        <div className="space-y-6">
          <div className="flex items-center justify-between px-2">
            <h3 className="font-bold text-slate-900 text-base">
              Top {outfits.length} Highest-Match Outfit{outfits.length > 1 ? 's' : ''}
            </h3>
            <span className="text-xs text-slate-500 font-medium">
              Click &ldquo;Change / Add Complementary Piece&rdquo; on either outfit to swap items by taste
            </span>
          </div>

          <div className="space-y-6">
            {outfits.map((outfit, idx) => (
              <OutfitCard
                key={idx}
                outfit={outfit}
                onSave={handleSaveOutfit}
                onUpdateOutfit={(updated) => handleUpdateGeneratedOutfit(idx, updated)}
              />
            ))}
          </div>
        </div>
      ) : hasGenerated ? (
        <div className="bg-white rounded-3xl border border-slate-200/90 p-12 text-center max-w-md mx-auto space-y-3">
          <Shirt className="w-10 h-10 text-slate-300 mx-auto stroke-[1.2]" />
          <h4 className="font-bold text-slate-800 text-sm">Not enough clothes to form an outfit</h4>
          <p className="text-xs text-slate-500">
            Add at least one top and one bottom to your wardrobe to generate your first AI outfit pairing.
          </p>
        </div>
      ) : (
        <div className="bg-white rounded-3xl border border-slate-200/90 p-10 text-center max-w-lg mx-auto space-y-2">
          <Sparkles className="w-8 h-8 text-amber-400 mx-auto" />
          <h4 className="font-bold text-slate-800 text-sm">Select your outfit type to get started</h4>
          <p className="text-xs text-slate-500">
            Choose an occasion, style, or scenario preset above and click Generate Top 2 Outfits.
          </p>
        </div>
      )}
    </div>
  );
};
