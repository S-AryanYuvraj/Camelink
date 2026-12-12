import React, { useState, useEffect } from 'react';
import { api } from '../services/api';
import type { Campaign, CampaignAnalytics, LinkItem } from '../types';
import { ChannelBadge } from '../components/ChannelBadge';
import { AnalyticsCharts } from '../components/AnalyticsCharts';
import { Modal } from '../components/Modal';
import { QRModal } from '../components/QRModal';
import {
  Plus,
  Copy,
  Check,
  QrCode,
  Power,
  Trash2,
  ExternalLink,
  Download,
  BarChart3,
  Link as LinkIcon,
  RefreshCw,
  Edit2,
  ChevronLeft
} from 'lucide-react';

interface CampaignDetailPageProps {
  campaign: Campaign;
  onUpdateCampaign: (campaign: Campaign) => void;
  onBack: () => void;
}

const PRESET_CHANNELS = [
  'instagram',
  'twitter',
  'email',
  'tiktok',
  'linkedin',
  'youtube',
  'qr-flyer',
  'facebook'
];

export const CampaignDetailPage: React.FC<CampaignDetailPageProps> = ({
  campaign,
  onUpdateCampaign,
  onBack,
}) => {
  const [activeTab, setActiveTab] = useState<'links' | 'analytics'>('links');
  const [links, setLinks] = useState<LinkItem[]>([]);
  const [analytics, setAnalytics] = useState<CampaignAnalytics | null>(null);
  const [loadingLinks, setLoadingLinks] = useState(true);
  const [loadingAnalytics, setLoadingAnalytics] = useState(false);
  const [days, setDays] = useState(30);

  // Copy state
  const [copiedId, setCopiedId] = useState<string | null>(null);

  // New Link Modal State
  const [isAddLinkOpen, setIsAddLinkOpen] = useState(false);
  const [selectedPreset, setSelectedPreset] = useState('instagram');
  const [linkTitle, setLinkTitle] = useState('');
  const [customCode, setCustomCode] = useState('');
  const [creatingLink, setCreatingLink] = useState(false);

  // Edit Campaign Modal State
  const [isEditCampOpen, setIsEditCampOpen] = useState(false);
  const [editName, setEditName] = useState(campaign.name);
  const [editDestUrl, setEditDestUrl] = useState(campaign.destination_url);
  const [savingCamp, setSavingCamp] = useState(false);

  // QR Modal State
  const [qrModalData, setQrModalData] = useState<{
    shortUrl: string;
    channelTag: string;
    title?: string;
  } | null>(null);

  const fetchLinks = async () => {
    try {
      setLoadingLinks(true);
      const data = await api.listLinks(campaign.id);
      setLinks(data);
    } catch (err: any) {
      console.error('Error fetching links:', err);
    } finally {
      setLoadingLinks(false);
    }
  };

  const fetchAnalytics = async (lookbackDays = days) => {
    try {
      setLoadingAnalytics(true);
      const data = await api.getCampaignAnalytics(campaign.id, lookbackDays);
      setAnalytics(data);
    } catch (err: any) {
      console.error('Error fetching analytics:', err);
    } finally {
      setLoadingAnalytics(false);
    }
  };

  useEffect(() => {
    fetchLinks();
    fetchAnalytics(days);
  }, [campaign.id]);

  const handleCopyLink = async (link: LinkItem) => {
    await navigator.clipboard.writeText(link.short_url);
    setCopiedId(link.id);
    setTimeout(() => setCopiedId(null), 2000);
  };

  const handleCreateLink = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      setCreatingLink(true);
      const created = await api.createLink(campaign.id, {
        channel_tag: selectedPreset,
        title: linkTitle || undefined,
        custom_code: customCode ? customCode.trim() : undefined,
      });

      setLinks((prev) => [created, ...prev]);
      setIsAddLinkOpen(false);
      setLinkTitle('');
      setCustomCode('');
      // refresh analytics in background
      fetchAnalytics(days);
    } catch (err: any) {
      alert(err.message || 'Failed to create channel link');
    } finally {
      setCreatingLink(false);
    }
  };

  const handleToggleLinkActive = async (link: LinkItem) => {
    try {
      const updated = await api.updateLink(link.id, { is_active: !link.is_active });
      setLinks((prev) => prev.map((l) => (l.id === link.id ? updated : l)));
    } catch (err: any) {
      alert(err.message || 'Failed to update link status');
    }
  };

  const handleDeleteLink = async (linkId: string) => {
    if (!window.confirm('Delete this channel link? Visitors will no longer be redirected.')) return;
    try {
      await api.deleteLink(linkId);
      setLinks((prev) => prev.filter((l) => l.id !== linkId));
      fetchAnalytics(days);
    } catch (err: any) {
      alert(err.message || 'Failed to delete link');
    }
  };

  const handleSaveCampaign = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      setSavingCamp(true);
      const updated = await api.updateCampaign(campaign.id, {
        name: editName,
        destination_url: editDestUrl,
      });
      onUpdateCampaign(updated);
      setIsEditCampOpen(false);
    } catch (err: any) {
      alert(err.message || 'Failed to update campaign');
    } finally {
      setSavingCamp(false);
    }
  };

  const handleExportCsv = async () => {
    try {
      await api.downloadExportCsv(campaign.id);
    } catch (err: any) {
      alert(err.message || 'Failed to export CSV');
    }
  };

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-8">
      {/* Campaign Details Header Banner */}
      <div className="bg-slate-900 border border-slate-800 rounded-3xl p-6 sm:p-8 shadow-sm">
        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-6">
          <div className="space-y-2">
            <div className="flex items-center gap-3">
              <button
                onClick={onBack}
                title="Back to all campaigns"
                className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800 transition mr-1"
              >
                <ChevronLeft className="w-5 h-5" />
              </button>
              <h1 className="text-2xl sm:text-3xl font-bold text-white tracking-tight">
                {campaign.name}
              </h1>
              <button
                onClick={() => setIsEditCampOpen(true)}
                title="Edit Campaign Details"
                className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800 transition"
              >
                <Edit2 className="w-4 h-4" />
              </button>
            </div>
            {campaign.description && (
              <p className="text-sm text-slate-400 max-w-2xl">{campaign.description}</p>
            )}

            {/* Destination URL Display */}
            <div className="flex items-center gap-2 pt-2">
              <span className="text-xs font-semibold text-slate-400 uppercase tracking-wider">
                Destination:
              </span>
              <a
                href={campaign.destination_url}
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center gap-1.5 text-xs text-emerald-400 hover:text-emerald-300 font-mono bg-emerald-950/40 border border-emerald-800/40 px-3 py-1 rounded-lg truncate max-w-md transition"
              >
                <span className="truncate">{campaign.destination_url}</span>
                <ExternalLink className="w-3 h-3 flex-shrink-0" />
              </a>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-3">
            <button
              onClick={handleExportCsv}
              className="inline-flex items-center gap-2 px-3.5 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-200 text-xs font-semibold border border-slate-700 transition"
            >
              <Download className="w-3.5 h-3.5" />
              Export CSV
            </button>
            <button
              onClick={() => setIsAddLinkOpen(true)}
              className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-semibold shadow-lg shadow-emerald-600/30 transition"
            >
              <Plus className="w-4 h-4" />
              New Channel Link
            </button>
          </div>
        </div>

        {/* Tab Switcher */}
        <div className="mt-8 flex items-center gap-4 border-b border-slate-800">
          <button
            onClick={() => setActiveTab('links')}
            className={`flex items-center gap-2 pb-3 text-sm font-semibold border-b-2 transition ${
              activeTab === 'links'
                ? 'border-emerald-500 text-emerald-400'
                : 'border-transparent text-slate-400 hover:text-slate-200'
            }`}
          >
            <LinkIcon className="w-4 h-4" />
            Channel Links ({links.length})
          </button>
          <button
            onClick={() => {
              setActiveTab('analytics');
              fetchAnalytics(days);
            }}
            className={`flex items-center gap-2 pb-3 text-sm font-semibold border-b-2 transition ${
              activeTab === 'analytics'
                ? 'border-emerald-500 text-emerald-400'
                : 'border-transparent text-slate-400 hover:text-slate-200'
            }`}
          >
            <BarChart3 className="w-4 h-4" />
            Attribution Analytics
          </button>
        </div>
      </div>

      {/* Tab 1: Channel Links */}
      {activeTab === 'links' && (
        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <p className="text-xs font-semibold text-slate-400 uppercase tracking-wider">
              Assigned Channel Slots ({links.length})
            </p>
            <button
              onClick={fetchLinks}
              className="p-1 rounded-lg text-slate-400 hover:text-white transition"
              title="Refresh Links"
            >
              <RefreshCw className="w-4 h-4" />
            </button>
          </div>

          {loadingLinks ? (
            <div className="py-16 text-center text-slate-400 text-sm">Loading channel links...</div>
          ) : links.length === 0 ? (
            <div className="bg-slate-900 border border-dashed border-slate-800 rounded-3xl p-12 text-center max-w-md mx-auto">
              <LinkIcon className="w-10 h-10 text-emerald-400 mx-auto mb-3" />
              <h3 className="text-base font-semibold text-white">No channel links created yet</h3>
              <p className="text-xs text-slate-400 mt-1 mb-5">
                Generate tailored short codes for Instagram, Twitter, Emails, or Flyers pointing to this campaign.
              </p>
              <button
                onClick={() => setIsAddLinkOpen(true)}
                className="px-4 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white font-semibold text-xs transition"
              >
                Create First Channel Link
              </button>
            </div>
          ) : (
            <div className="bg-slate-900 border border-slate-800 rounded-2xl overflow-hidden shadow-sm">
              <div className="overflow-x-auto">
                <table className="w-full text-left text-sm">
                  <thead className="bg-slate-950/60 text-slate-400 text-xs font-semibold uppercase tracking-wider border-b border-slate-800">
                    <tr>
                      <th className="px-6 py-4">Channel / Slot</th>
                      <th className="px-6 py-4">Short Link</th>
                      <th className="px-6 py-4">Total Clicks</th>
                      <th className="px-6 py-4">Status</th>
                      <th className="px-6 py-4 text-right">Actions</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-800/60">
                    {links.map((link) => (
                      <tr key={link.id} className="hover:bg-slate-800/30 transition">
                        <td className="px-6 py-4">
                          <div className="flex items-center gap-3">
                            <ChannelBadge channel={link.channel_tag} />
                            {link.title && (
                              <span className="text-slate-300 font-medium text-xs">
                                {link.title}
                              </span>
                            )}
                          </div>
                        </td>
                        <td className="px-6 py-4">
                          <div className="flex items-center gap-2">
                            <span className="font-mono text-emerald-400 text-xs font-semibold bg-emerald-950/40 px-2.5 py-1 rounded-lg border border-emerald-800/40">
                              {link.short_url}
                            </span>
                            <button
                              onClick={() => handleCopyLink(link)}
                              title="Copy Short Link"
                              className="p-1 rounded-md text-slate-400 hover:text-white transition"
                            >
                              {copiedId === link.id ? (
                                <Check className="w-3.5 h-3.5 text-emerald-400" />
                              ) : (
                                <Copy className="w-3.5 h-3.5" />
                              )}
                            </button>
                          </div>
                        </td>
                        <td className="px-6 py-4">
                          <span className="text-white font-semibold text-sm">
                            {link.click_count.toLocaleString()}
                          </span>
                        </td>
                        <td className="px-6 py-4">
                          <span
                            className={`inline-flex items-center text-xs font-semibold px-2 py-0.5 rounded-full ${
                              link.is_active
                                ? 'bg-emerald-950/60 text-emerald-400 border border-emerald-800/50'
                                : 'bg-slate-800 text-slate-400 border border-slate-700'
                            }`}
                          >
                            {link.is_active ? 'Active' : 'Paused'}
                          </span>
                        </td>
                        <td className="px-6 py-4 text-right">
                          <div className="flex items-center justify-end gap-2">
                            <button
                              onClick={() =>
                                setQrModalData({
                                  shortUrl: link.short_url,
                                  channelTag: link.channel_tag,
                                  title: link.title,
                                })
                              }
                              title="Generate QR Code"
                              className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800 transition"
                            >
                              <QrCode className="w-4 h-4" />
                            </button>
                            <button
                              onClick={() => handleToggleLinkActive(link)}
                              title={link.is_active ? 'Pause Link' : 'Activate Link'}
                              className={`p-1.5 rounded-lg transition ${
                                link.is_active
                                  ? 'text-slate-400 hover:text-amber-400 hover:bg-amber-950/30'
                                  : 'text-emerald-400 hover:bg-emerald-950/30'
                              }`}
                            >
                              <Power className="w-4 h-4" />
                            </button>
                            <button
                              onClick={() => handleDeleteLink(link.id)}
                              title="Delete Link"
                              className="p-1.5 rounded-lg text-slate-400 hover:text-rose-400 hover:bg-rose-950/30 transition"
                            >
                              <Trash2 className="w-4 h-4" />
                            </button>
                          </div>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </div>
      )}

      {/* Tab 2: Attribution Analytics */}
      {activeTab === 'analytics' && (
        <div>
          {loadingAnalytics ? (
            <div className="py-20 text-center text-slate-400 text-sm">Loading attribution metrics...</div>
          ) : analytics ? (
            <AnalyticsCharts
              analytics={analytics}
              days={days}
              onDaysChange={(newDays) => {
                setDays(newDays);
                fetchAnalytics(newDays);
              }}
            />
          ) : (
            <div className="py-12 text-center text-slate-500">No analytics data found.</div>
          )}
        </div>
      )}

      {/* Add Channel Link Modal */}
      <Modal isOpen={isAddLinkOpen} onClose={() => setIsAddLinkOpen(false)} title="Create Channel Link Slot">
        <form onSubmit={handleCreateLink} className="space-y-5">
          {/* Preset Chips */}
          <div>
            <label className="block text-xs font-semibold text-slate-300 uppercase tracking-wider mb-2">
              Select Marketing Channel
            </label>
            <div className="flex flex-wrap gap-2">
              {PRESET_CHANNELS.map((preset) => (
                <button
                  key={preset}
                  type="button"
                  onClick={() => setSelectedPreset(preset)}
                  className={`px-3 py-1.5 rounded-xl text-xs font-semibold capitalize border transition ${
                    selectedPreset === preset
                      ? 'bg-emerald-600 text-white border-emerald-500 shadow-sm'
                      : 'bg-slate-950 text-slate-300 border-slate-800 hover:border-slate-700'
                  }`}
                >
                  {preset}
                </button>
              ))}
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-300 uppercase tracking-wider mb-1.5">
              Slot Title / Placement (Optional)
            </label>
            <input
              type="text"
              value={linkTitle}
              onChange={(e) => setLinkTitle(e.target.value)}
              placeholder="e.g., Bio Link, Story Swipe-up, Newsletter Footer"
              className="w-full bg-slate-950 border border-slate-800 rounded-xl px-4 py-2.5 text-sm text-white placeholder-slate-500 focus:outline-none focus:border-emerald-500 focus:ring-1 focus:ring-emerald-500 transition"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-300 uppercase tracking-wider mb-1.5">
              Custom Short Code (Optional Alias)
            </label>
            <div className="flex items-center bg-slate-950 border border-slate-800 rounded-xl px-3 py-2">
              <span className="text-slate-500 text-sm font-mono mr-1">/</span>
              <input
                type="text"
                value={customCode}
                onChange={(e) => setCustomCode(e.target.value)}
                placeholder="e.g., insta23 (leave empty for auto 6-char code)"
                className="flex-1 bg-transparent text-sm text-white placeholder-slate-500 focus:outline-none font-mono"
              />
            </div>
            <p className="text-[11px] text-slate-400 mt-1">
              If left blank, Camelink will generate a collision-resistant 6-character code.
            </p>
          </div>

          <div className="pt-2 flex justify-end gap-3">
            <button
              type="button"
              onClick={() => setIsAddLinkOpen(false)}
              className="px-4 py-2.5 rounded-xl text-slate-400 hover:text-white text-sm font-medium transition"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={creatingLink}
              className="px-5 py-2.5 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white font-semibold text-sm shadow-lg shadow-emerald-600/30 transition disabled:opacity-50"
            >
              {creatingLink ? 'Generating...' : 'Create Short Link'}
            </button>
          </div>
        </form>
      </Modal>

      {/* Edit Campaign Destination Modal */}
      <Modal isOpen={isEditCampOpen} onClose={() => setIsEditCampOpen(false)} title="Edit Campaign Details">
        <form onSubmit={handleSaveCampaign} className="space-y-4">
          <div>
            <label className="block text-xs font-semibold text-slate-300 uppercase tracking-wider mb-1.5">
              Campaign Name
            </label>
            <input
              type="text"
              required
              value={editName}
              onChange={(e) => setEditName(e.target.value)}
              className="w-full bg-slate-950 border border-slate-800 rounded-xl px-4 py-2.5 text-sm text-white placeholder-slate-500 focus:outline-none focus:border-emerald-500 focus:ring-1 focus:ring-emerald-500 transition"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-300 uppercase tracking-wider mb-1.5">
              Destination URL
            </label>
            <input
              type="url"
              required
              value={editDestUrl}
              onChange={(e) => setEditDestUrl(e.target.value)}
              className="w-full bg-slate-950 border border-slate-800 rounded-xl px-4 py-2.5 text-sm text-white placeholder-slate-500 focus:outline-none focus:border-emerald-500 focus:ring-1 focus:ring-emerald-500 transition"
            />
            <p className="text-[11px] text-amber-400/90 mt-1">
              Updating this URL will automatically update the redirect destination for all channel links in this campaign!
            </p>
          </div>

          <div className="pt-2 flex justify-end gap-3">
            <button
              type="button"
              onClick={() => setIsEditCampOpen(false)}
              className="px-4 py-2.5 rounded-xl text-slate-400 hover:text-white text-sm font-medium transition"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={savingCamp}
              className="px-5 py-2.5 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white font-semibold text-sm shadow-lg shadow-emerald-600/30 transition disabled:opacity-50"
            >
              {savingCamp ? 'Saving...' : 'Save Changes'}
            </button>
          </div>
        </form>
      </Modal>

      {/* QR Code Modal */}
      {qrModalData && (
        <QRModal
          isOpen={true}
          onClose={() => setQrModalData(null)}
          shortUrl={qrModalData.shortUrl}
          channelTag={qrModalData.channelTag}
          title={qrModalData.title}
        />
      )}
    </div>
  );
};
