import React, { useState, useEffect } from 'react';
import { api } from '../services/api';
import type { Campaign } from '../types';
import { Modal } from '../components/Modal';
import { Plus, ExternalLink, Trash2, ArrowUpRight, BarChart3, Layers, MousePointerClick } from 'lucide-react';

interface CampaignListPageProps {
  onSelectCampaign: (campaign: Campaign) => void;
}

export const CampaignListPage: React.FC<CampaignListPageProps> = ({ onSelectCampaign }) => {
  const [campaigns, setCampaigns] = useState<Campaign[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // New Campaign Modal State
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [name, setName] = useState('');
  const [destinationUrl, setDestinationUrl] = useState('');
  const [description, setDescription] = useState('');
  const [creating, setCreating] = useState(false);

  const fetchCampaigns = async () => {
    try {
      setLoading(true);
      const data = await api.listCampaigns();
      setCampaigns(data);
    } catch (err: any) {
      setError(err.message || 'Failed to load campaigns');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchCampaigns();
  }, []);

  const handleCreateCampaign = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!name || !destinationUrl) return;

    try {
      setCreating(true);
      const newCamp = await api.createCampaign({
        name,
        destination_url: destinationUrl,
        description: description || undefined,
      });
      setIsModalOpen(false);
      setName('');
      setDestinationUrl('');
      setDescription('');
      // Open the newly created campaign immediately
      onSelectCampaign(newCamp);
    } catch (err: any) {
      alert(err.message || 'Failed to create campaign');
    } finally {
      setCreating(false);
    }
  };

  const handleDeleteCampaign = async (e: React.MouseEvent, id: string) => {
    e.stopPropagation();
    if (!window.confirm('Are you sure you want to delete this campaign and all its channel links?')) return;

    try {
      await api.deleteCampaign(id);
      setCampaigns((prev) => prev.filter((c) => c.id !== id));
    } catch (err: any) {
      alert(err.message || 'Failed to delete campaign');
    }
  };

  const totalLinks = campaigns.reduce((acc, c) => acc + c.total_links, 0);
  const totalClicks = campaigns.reduce((acc, c) => acc + c.total_clicks, 0);

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-8">
      {/* Header & Stats */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl sm:text-3xl font-bold text-white tracking-tight">Campaigns</h1>
          <p className="text-sm text-slate-400 mt-1">
            Manage your destination targets and multi-channel attribution links
          </p>
        </div>

        <button
          onClick={() => setIsModalOpen(true)}
          className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white font-semibold text-sm shadow-lg shadow-emerald-600/30 transition self-start sm:self-auto"
        >
          <Plus className="w-4 h-4" />
          Create Campaign
        </button>
      </div>

      {/* Aggregate Overview Metrics */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <div className="bg-slate-900 border border-slate-800 rounded-2xl p-5 shadow-sm flex items-center gap-4">
          <div className="w-12 h-12 rounded-xl bg-emerald-950/70 border border-emerald-800/60 flex items-center justify-center text-emerald-400">
            <Layers className="w-6 h-6" />
          </div>
          <div>
            <p className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Total Campaigns</p>
            <p className="text-2xl font-bold text-white mt-1">{campaigns.length}</p>
          </div>
        </div>

        <div className="bg-slate-900 border border-slate-800 rounded-2xl p-5 shadow-sm flex items-center gap-4">
          <div className="w-12 h-12 rounded-xl bg-sky-950/70 border border-sky-800/60 flex items-center justify-center text-sky-400">
            <BarChart3 className="w-6 h-6" />
          </div>
          <div>
            <p className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Channel Links</p>
            <p className="text-2xl font-bold text-white mt-1">{totalLinks}</p>
          </div>
        </div>

        <div className="bg-slate-900 border border-slate-800 rounded-2xl p-5 shadow-sm flex items-center gap-4">
          <div className="w-12 h-12 rounded-xl bg-purple-950/70 border border-purple-800/60 flex items-center justify-center text-purple-400">
            <MousePointerClick className="w-6 h-6" />
          </div>
          <div>
            <p className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Total Clicks Tracked</p>
            <p className="text-2xl font-bold text-white mt-1">{totalClicks.toLocaleString()}</p>
          </div>
        </div>
      </div>

      {error && (
        <div className="p-4 rounded-xl bg-rose-950/60 border border-rose-800/80 text-rose-300 text-sm">
          {error}
        </div>
      )}

      {/* Campaign Cards List */}
      {loading ? (
        <div className="py-20 text-center text-slate-400 text-sm">Loading campaigns...</div>
      ) : campaigns.length === 0 ? (
        <div className="bg-slate-900/60 border border-dashed border-slate-800 rounded-3xl p-12 text-center max-w-lg mx-auto">
          <div className="w-12 h-12 rounded-2xl bg-emerald-950/80 border border-emerald-800/60 text-emerald-400 flex items-center justify-center mx-auto mb-4">
            <Plus className="w-6 h-6" />
          </div>
          <h3 className="text-lg font-semibold text-white">No campaigns yet</h3>
          <p className="text-sm text-slate-400 mt-1 mb-6">
            Create your first campaign to set a destination URL and generate channel links.
          </p>
          <button
            onClick={() => setIsModalOpen(true)}
            className="px-4 py-2.5 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white font-semibold text-sm shadow-lg shadow-emerald-600/30 transition"
          >
            Create Your First Campaign
          </button>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {campaigns.map((camp) => (
            <div
              key={camp.id}
              onClick={() => onSelectCampaign(camp)}
              className="group bg-slate-900 border border-slate-800 hover:border-emerald-500/50 rounded-2xl p-6 shadow-sm hover:shadow-xl hover:shadow-emerald-500/5 transition cursor-pointer flex flex-col justify-between"
            >
              <div>
                <div className="flex items-start justify-between gap-3">
                  <h3 className="text-lg font-semibold text-white group-hover:text-emerald-400 transition truncate">
                    {camp.name}
                  </h3>
                  <button
                    onClick={(e) => handleDeleteCampaign(e, camp.id)}
                    title="Delete Campaign"
                    className="p-1 rounded-lg text-slate-500 hover:text-rose-400 hover:bg-rose-950/50 transition opacity-0 group-hover:opacity-100"
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>

                {camp.description && (
                  <p className="text-xs text-slate-400 mt-1 line-clamp-2">{camp.description}</p>
                )}

                {/* Target URL */}
                <div className="mt-4 flex items-center gap-1.5 text-xs text-slate-400 bg-slate-950/80 px-3 py-2 rounded-xl border border-slate-800/80 truncate">
                  <ExternalLink className="w-3.5 h-3.5 flex-shrink-0 text-slate-500" />
                  <span className="truncate">{camp.destination_url}</span>
                </div>
              </div>

              {/* Stats Footer */}
              <div className="mt-6 pt-4 border-t border-slate-800/80 flex items-center justify-between text-xs text-slate-400">
                <div className="flex items-center gap-3">
                  <span><strong className="text-white font-semibold">{camp.total_links}</strong> links</span>
                  <span>•</span>
                  <span><strong className="text-emerald-400 font-semibold">{camp.total_clicks}</strong> clicks</span>
                </div>
                <span className="inline-flex items-center gap-1 text-emerald-400 font-medium group-hover:translate-x-0.5 transition-transform">
                  View Analytics <ArrowUpRight className="w-3.5 h-3.5" />
                </span>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Create Campaign Modal */}
      <Modal isOpen={isModalOpen} onClose={() => setIsModalOpen(false)} title="Create New Campaign">
        <form onSubmit={handleCreateCampaign} className="space-y-4">
          <div>
            <label className="block text-xs font-semibold text-slate-300 uppercase tracking-wider mb-1.5">
              Campaign Name
            </label>
            <input
              type="text"
              required
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="e.g., Summer 2026 Sneaker Drop"
              className="w-full bg-slate-950 border border-slate-800 rounded-xl px-4 py-2.5 text-sm text-white placeholder-slate-500 focus:outline-none focus:border-emerald-500 focus:ring-1 focus:ring-emerald-500 transition"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-300 uppercase tracking-wider mb-1.5">
              Destination URL (The Target to Shorten)
            </label>
            <input
              type="url"
              required
              value={destinationUrl}
              onChange={(e) => setDestinationUrl(e.target.value)}
              placeholder="https://www.amazon.com/dp/B08N5WRWNW or https://yoursite.com"
              className="w-full bg-slate-950 border border-slate-800 rounded-xl px-4 py-2.5 text-sm text-white placeholder-slate-500 focus:outline-none focus:border-emerald-500 focus:ring-1 focus:ring-emerald-500 transition"
            />
            <p className="text-[11px] text-slate-400 mt-1">
              All channel links created inside this campaign will redirect visitors to this address.
            </p>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-300 uppercase tracking-wider mb-1.5">
              Description (Optional)
            </label>
            <textarea
              rows={2}
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder="Notes on the marketing objective, client, or campaign schedule"
              className="w-full bg-slate-950 border border-slate-800 rounded-xl px-4 py-2 text-sm text-white placeholder-slate-500 focus:outline-none focus:border-emerald-500 focus:ring-1 focus:ring-emerald-500 transition resize-none"
            />
          </div>

          <div className="pt-2 flex justify-end gap-3">
            <button
              type="button"
              onClick={() => setIsModalOpen(false)}
              className="px-4 py-2.5 rounded-xl text-slate-400 hover:text-white text-sm font-medium transition"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={creating}
              className="px-5 py-2.5 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white font-semibold text-sm shadow-lg shadow-emerald-600/30 transition disabled:opacity-50"
            >
              {creating ? 'Creating...' : 'Create Campaign'}
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
};
