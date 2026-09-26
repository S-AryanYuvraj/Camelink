import React from 'react';
import { Link2, LogOut, ChevronLeft } from 'lucide-react';
import type { User } from '../types';

interface NavbarProps {
  user: User | null;
  onLogout: () => void;
  activeCampaignName?: string | null;
  onBackToCampaigns?: () => void;
}

export const Navbar: React.FC<NavbarProps> = ({
  user,
  onLogout,
  activeCampaignName,
  onBackToCampaigns,
}) => {
  return (
    <header className="sticky top-0 z-40 bg-slate-900/80 backdrop-blur-md border-b border-slate-800">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
        {/* Brand & Breadcrumb */}
        <div className="flex items-center gap-3">
          <div 
            onClick={onBackToCampaigns} 
            className="flex items-center gap-2 cursor-pointer group"
          >
            <div className="w-10 h-10 rounded-xl bg-gradient-to-tr from-emerald-600 to-teal-500 flex items-center justify-center shadow-lg shadow-emerald-500/20 group-hover:scale-105 transition-transform">
              <Link2 className="w-5 h-5 text-white" />
            </div>
            <div className="flex flex-col">
              <span className="text-xl font-bold tracking-tight text-white flex items-center gap-1.5">
                Camelink
                <span className="text-[10px] font-bold uppercase tracking-wider bg-emerald-500/20 text-emerald-400 px-1.5 py-0.5 rounded border border-emerald-500/30">
                  Analytics
                </span>
              </span>
            </div>
          </div>

          {activeCampaignName && (
            <div className="flex items-center gap-2 text-sm ml-4 pl-4 border-l border-slate-800">
              <button
                onClick={onBackToCampaigns}
                className="text-slate-400 hover:text-white flex items-center gap-1 font-medium transition"
              >
                <ChevronLeft className="w-4 h-4" />
                Campaigns
              </button>
              <span className="text-slate-600">/</span>
              <span className="text-slate-200 font-semibold truncate max-w-[200px] sm:max-w-xs">
                {activeCampaignName}
              </span>
            </div>
          )}
        </div>

        {/* User Info & Actions */}
        {user && (
          <div className="flex items-center gap-4">
            <div className="hidden sm:flex flex-col text-right">
              <span className="text-xs text-slate-400">Signed in as</span>
              <span className="text-sm font-medium text-slate-200 truncate max-w-[180px]">
                {user.email}
              </span>
            </div>
            <button
              onClick={onLogout}
              title="Sign Out"
              className="p-2 rounded-xl bg-slate-800/80 hover:bg-rose-950/50 hover:text-rose-400 text-slate-400 border border-slate-700/60 transition"
            >
              <LogOut className="w-4 h-4" />
            </button>
          </div>
        )}
      </div>
    </header>
  );
};
