import React from 'react';
import { Sparkles, Shirt, Wand2, ShoppingBag, BarChart3, ArrowRight, ShieldCheck, Cpu } from 'lucide-react';

interface LandingPageProps {
  onGetStarted: () => void;
  onLogin: () => void;
}

export const LandingPage: React.FC<LandingPageProps> = ({ onGetStarted, onLogin }) => {
  return (
    <div className="min-h-screen bg-slate-950 text-white flex flex-col justify-between selection:bg-rose-500 selection:text-white">
      {/* Top Navbar */}
      <header className="px-8 py-6 max-w-7xl mx-auto w-full flex items-center justify-between border-b border-slate-900">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-gradient-to-tr from-rose-500 to-amber-500 flex items-center justify-center shadow-lg shadow-rose-500/20">
            <Sparkles className="w-5 h-5 text-white" />
          </div>
          <div>
            <h1 className="font-bold text-lg tracking-tight bg-gradient-to-r from-white via-slate-200 to-amber-200 bg-clip-text text-transparent">
              VogueAI
            </h1>
            <p className="text-[10px] text-slate-400 font-mono tracking-widest uppercase">
              Academic CSE Prototype
            </p>
          </div>
        </div>

        <div className="flex items-center gap-4">
          <button
            onClick={onLogin}
            className="text-xs font-semibold text-slate-300 hover:text-white px-4 py-2 rounded-xl transition-colors"
          >
            Sign In
          </button>
          <button
            onClick={onGetStarted}
            className="flex items-center gap-2 px-5 py-2.5 bg-gradient-to-r from-rose-500 to-amber-500 hover:from-rose-600 hover:to-amber-600 rounded-xl text-xs font-bold text-white shadow-lg shadow-rose-500/25 transition-all transform active:scale-95"
          >
            <span>Get Started</span>
            <ArrowRight className="w-3.5 h-3.5" />
          </button>
        </div>
      </header>

      {/* Hero Section */}
      <main className="max-w-7xl mx-auto px-8 py-16 flex-1 flex flex-col items-center justify-center text-center">
        <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-slate-900 border border-slate-800 text-xs text-amber-300 font-medium mb-6">
          <Cpu className="w-3.5 h-3.5 text-rose-400" />
          <span>Self-Attention Transformer + Computer Vision Feature Pipeline</span>
        </div>

        <h2 className="text-4xl sm:text-6xl font-black tracking-tight max-w-4xl leading-tight">
          Dress Better. Buy Less.{' '}
          <span className="bg-gradient-to-r from-rose-400 via-amber-300 to-amber-500 bg-clip-text text-transparent">
            Use What You Own.
          </span>
        </h2>

        <p className="text-slate-400 max-w-2xl text-base sm:text-lg mt-6 leading-relaxed">
          An AI-powered wardrobe intelligence platform combining automated computer-vision attribute extraction, PyTorch self-attention outfit compatibility scoring, wardrobe gap detection, and smarter purchase decision support.
        </p>

        <div className="flex flex-wrap items-center justify-center gap-4 mt-10">
          <button
            onClick={onGetStarted}
            className="flex items-center gap-2.5 px-8 py-4 bg-gradient-to-r from-rose-500 to-amber-500 hover:from-rose-600 hover:to-amber-600 text-white font-bold rounded-2xl shadow-xl shadow-rose-500/20 text-sm transition-all transform active:scale-95"
          >
            <Sparkles className="w-4 h-4" />
            <span>Launch Digital Wardrobe</span>
          </button>
          <button
            onClick={onLogin}
            className="px-8 py-4 bg-slate-900 hover:bg-slate-800 text-slate-200 border border-slate-800 font-semibold rounded-2xl text-sm transition-all"
          >
            Demo Sign In
          </button>
        </div>

        {/* Feature Grid */}
        <div className="grid grid-cols-1 md:grid-cols-4 gap-6 max-w-6xl w-full mt-20 text-left">
          <div className="p-6 rounded-3xl bg-slate-900/60 border border-slate-800/80 backdrop-blur-sm">
            <div className="w-10 h-10 rounded-xl bg-rose-500/10 border border-rose-500/20 flex items-center justify-center text-rose-400 mb-4">
              <Shirt className="w-5 h-5" />
            </div>
            <h3 className="font-bold text-slate-100 text-sm mb-1">Visual Feature Extraction</h3>
            <p className="text-xs text-slate-400 leading-relaxed">
              Auto-classifies categories, extracts K-Means color palettes, and encodes 128-dim visual feature vectors.
            </p>
          </div>

          <div className="p-6 rounded-3xl bg-slate-900/60 border border-slate-800/80 backdrop-blur-sm">
            <div className="w-10 h-10 rounded-xl bg-amber-500/10 border border-amber-500/20 flex items-center justify-center text-amber-400 mb-4">
              <Wand2 className="w-5 h-5" />
            </div>
            <h3 className="font-bold text-slate-100 text-sm mb-1">Transformer Attention</h3>
            <p className="text-xs text-slate-400 leading-relaxed">
              PyTorch MultiheadAttention computes inter-item affinity with transparent color harmony and structure rules.
            </p>
          </div>

          <div className="p-6 rounded-3xl bg-slate-900/60 border border-slate-800/80 backdrop-blur-sm">
            <div className="w-10 h-10 rounded-xl bg-indigo-500/10 border border-indigo-500/20 flex items-center justify-center text-indigo-400 mb-4">
              <BarChart3 className="w-5 h-5" />
            </div>
            <h3 className="font-bold text-slate-100 text-sm mb-1">Wardrobe Gap Analytics</h3>
            <p className="text-xs text-slate-400 leading-relaxed">
              Detects category deficits, repeated color saturation, underutilized clothing, and near-identical duplicates.
            </p>
          </div>

          <div className="p-6 rounded-3xl bg-slate-900/60 border border-slate-800/80 backdrop-blur-sm">
            <div className="w-10 h-10 rounded-xl bg-emerald-500/10 border border-emerald-500/20 flex items-center justify-center text-emerald-400 mb-4">
              <ShoppingBag className="w-5 h-5" />
            </div>
            <h3 className="font-bold text-slate-100 text-sm mb-1">Should I Buy? MCDA</h3>
            <p className="text-xs text-slate-400 leading-relaxed">
              Multi-criteria decision analysis predicts BUY, MAYBE, or SKIP based on cost-per-wear and wardrobe synergy.
            </p>
          </div>
        </div>
      </main>

      {/* Footer */}
      <footer className="border-t border-slate-900 py-6 px-8 text-center text-xs text-slate-400 font-mono">
        B.Tech Computer Science & Engineering Final-Year Academic Prototype · Python FastAPI + PyTorch + React Vite
      </footer>
    </div>
  );
};
