import React from 'react';
import { Sparkles, Plus, Cpu, Search } from 'lucide-react';

interface NavbarProps {
  title: string;
  subtitle?: string;
  onOpenAddModal: () => void;
  searchTerm?: string;
  onSearchChange?: (val: string) => void;
}

export const Navbar: React.FC<NavbarProps> = ({
  title,
  subtitle,
  onOpenAddModal,
  searchTerm,
  onSearchChange
}) => {
  return (
    <header className="h-18 px-8 bg-white border-b border-slate-200/80 flex items-center justify-between sticky top-0 z-20 backdrop-blur-md bg-white/90">
      <div>
        <h2 className="text-xl font-bold text-slate-900 tracking-tight">{title}</h2>
        {subtitle && <p className="text-xs text-slate-500 font-medium">{subtitle}</p>}
      </div>

      <div className="flex items-center gap-4">
        {onSearchChange && (
          <div className="relative w-64 hidden sm:block">
            <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              placeholder="Search wardrobe..."
              value={searchTerm || ''}
              onChange={(e) => onSearchChange(e.target.value)}
              className="w-full pl-9 pr-4 py-1.5 text-xs bg-slate-100 border border-slate-200 rounded-full focus:outline-none focus:ring-2 focus:ring-rose-500/20 focus:border-rose-400 transition-all text-slate-700"
            />
          </div>
        )}

        {/* AI Engine Status Badge */}
        <div className="hidden lg:flex items-center gap-2 px-3 py-1.5 rounded-full bg-slate-100 border border-slate-200/80 text-[11px] text-slate-700 font-medium shadow-xs">
          <Cpu className="w-3.5 h-3.5 text-indigo-500" />
          <span>PyTorch Transformer</span>
          <span className="w-1.5 h-1.5 rounded-full bg-emerald-500 animate-pulse" />
        </div>

        <button
          onClick={onOpenAddModal}
          className="flex items-center gap-2 px-4 py-2 bg-gradient-to-r from-rose-500 to-amber-500 text-white rounded-xl text-xs font-semibold shadow-md shadow-rose-500/20 hover:from-rose-600 hover:to-amber-600 transition-all transform active:scale-95"
        >
          <Plus className="w-4 h-4" />
          <span>Add Clothing</span>
        </button>
      </div>
    </header>
  );
};
