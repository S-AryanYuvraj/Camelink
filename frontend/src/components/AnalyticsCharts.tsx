import React from 'react';
import {
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  BarChart,
  Bar,
  PieChart,
  Pie,
  Cell,
  Legend
} from 'recharts';
import type { CampaignAnalytics } from '../types';
import { ChannelBadge } from './ChannelBadge';
import { Compass, Smartphone } from 'lucide-react';

interface AnalyticsChartsProps {
  analytics: CampaignAnalytics;
  days: number;
  onDaysChange: (days: number) => void;
}

const COLORS = ['#10b981', '#0ea5e9', '#8b5cf6', '#ec4899', '#f59e0b', '#64748b'];

export const AnalyticsCharts: React.FC<AnalyticsChartsProps> = ({
  analytics,
  days,
  onDaysChange,
}) => {
  const topChannel = analytics.channels.reduce(
    (best, channel) => (best === null || channel.clicks > best.clicks ? channel : best),
    null as (typeof analytics.channels)[number] | null,
  );
  return (
    <div className="space-y-8">
      {/* Top summary cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="bg-slate-900 border border-slate-800 rounded-2xl p-5 shadow-sm">
          <p className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Total Clicks</p>
          <div className="mt-2 flex items-baseline gap-2">
            <span className="text-3xl font-bold text-white">
              {analytics.total_clicks.toLocaleString()}
            </span>
            <span className="text-xs text-emerald-400 font-medium">all channels</span>
          </div>
        </div>

        <div className="bg-slate-900 border border-slate-800 rounded-2xl p-5 shadow-sm">
          <p className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Unique Visitors</p>
          <div className="mt-2 flex items-baseline gap-2">
            <span className="text-3xl font-bold text-white">
              {analytics.unique_clicks.toLocaleString()}
            </span>
            <span className="text-xs text-sky-400 font-medium">
              {analytics.total_clicks > 0 
                ? `${Math.round((analytics.unique_clicks / analytics.total_clicks) * 100)}% unique`
                : '0% unique'}
            </span>
          </div>
        </div>

        <div className="bg-slate-900 border border-slate-800 rounded-2xl p-5 shadow-sm">
          <p className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Active Channel Slots</p>
          <div className="mt-2 flex items-baseline gap-2">
            <span className="text-3xl font-bold text-white">
              {analytics.channels.filter(c => c.is_active).length}
            </span>
            <span className="text-xs text-slate-400">of {analytics.channels.length} links</span>
          </div>
        </div>

        <div className="bg-slate-900 border border-slate-800 rounded-2xl p-5 shadow-sm">
          <p className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Top Performing Channel</p>
          <div className="mt-2 flex items-center gap-2">
            {topChannel ? (
              <>
                <ChannelBadge channel={topChannel.channel_tag} size="sm" />
                <span className="text-sm font-semibold text-slate-200">
                  {topChannel.clicks} clicks ({topChannel.share_percentage}%)
                </span>
              </>
            ) : (
              <span className="text-sm text-slate-500">No channels yet</span>
            )}
          </div>
        </div>
      </div>

      {/* Time-Series Trend */}
      <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6 shadow-sm">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-6">
          <div>
            <h3 className="text-lg font-semibold text-white">Attribution & Click Volume</h3>
            <p className="text-sm text-slate-400">Total clicks vs. unique visitors over time</p>
          </div>
          <div className="flex items-center gap-1.5 bg-slate-950 p-1 rounded-xl border border-slate-800 self-start sm:self-auto">
            {[7, 14, 30].map((d) => (
              <button
                key={d}
                onClick={() => onDaysChange(d)}
                className={`px-3 py-1 text-xs font-semibold rounded-lg transition ${
                  days === d 
                    ? 'bg-emerald-600 text-white shadow-sm' 
                    : 'text-slate-400 hover:text-white'
                }`}
              >
                {d}D
              </button>
            ))}
          </div>
        </div>

        <div className="h-72 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={analytics.timeline}>
              <defs>
                <linearGradient id="clickColor" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#10b981" stopOpacity={0.4}/>
                  <stop offset="95%" stopColor="#10b981" stopOpacity={0}/>
                </linearGradient>
                <linearGradient id="uniqueColor" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#0ea5e9" stopOpacity={0.3}/>
                  <stop offset="95%" stopColor="#0ea5e9" stopOpacity={0}/>
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" vertical={false} />
              <XAxis 
                dataKey="timestamp" 
                stroke="#64748b" 
                tick={{ fontSize: 11 }}
                tickFormatter={(val) => val.slice(5)} 
              />
              <YAxis stroke="#64748b" tick={{ fontSize: 11 }} allowDecimals={false} />
              <Tooltip 
                contentStyle={{ 
                  backgroundColor: '#0f172a', 
                  borderColor: '#334155', 
                  borderRadius: '0.75rem',
                  color: '#fff',
                  fontSize: '12px' 
                }} 
              />
              <Area 
                type="monotone" 
                dataKey="clicks" 
                name="Total Clicks" 
                stroke="#10b981" 
                strokeWidth={2}
                fillOpacity={1} 
                fill="url(#clickColor)" 
              />
              <Area 
                type="monotone" 
                dataKey="unique_clicks" 
                name="Unique Visitors" 
                stroke="#0ea5e9" 
                strokeWidth={2}
                fillOpacity={1} 
                fill="url(#uniqueColor)" 
              />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Channel Attribution Breakdown */}
      <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6 shadow-sm">
        <h3 className="text-lg font-semibold text-white mb-1">Channel Performance Comparison</h3>
        <p className="text-sm text-slate-400 mb-6">Attribution share driven by each short link in this campaign</p>

        {topChannel ? (
          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={analytics.channels} layout="vertical" margin={{ left: 20, right: 30 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" horizontal={false} />
                <XAxis type="number" stroke="#64748b" tick={{ fontSize: 11 }} />
                <YAxis 
                  dataKey="channel_tag" 
                  type="category" 
                  stroke="#94a3b8" 
                  tick={{ fontSize: 12, fill: '#cbd5e1' }}
                  width={90}
                />
                <Tooltip 
                  formatter={(value: any, _name: any, item: any) => [
                    `${value} clicks (${item.payload.share_percentage}%)`,
                    'Clicks'
                  ]}
                  contentStyle={{ 
                    backgroundColor: '#0f172a', 
                    borderColor: '#334155', 
                    borderRadius: '0.75rem',
                    color: '#fff',
                    fontSize: '12px' 
                  }} 
                />
                <Bar dataKey="clicks" fill="#10b981" radius={[0, 8, 8, 0]}>
                  {analytics.channels.map((_, index) => (
                    <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        ) : (
          <p className="text-sm text-slate-500 py-8 text-center">No channel links created yet.</p>
        )}
      </div>

      {/* Device & Referrers Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Device Breakdown */}
        <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6 shadow-sm">
          <div className="flex items-center gap-2 mb-4">
            <Smartphone className="w-5 h-5 text-emerald-400" />
            <h3 className="text-base font-semibold text-white">Device Breakdown</h3>
          </div>
          {analytics.devices.length > 0 ? (
            <div className="h-52 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={analytics.devices}
                    dataKey="count"
                    nameKey="name"
                    cx="50%"
                    cy="50%"
                    innerRadius={50}
                    outerRadius={75}
                    paddingAngle={4}
                  >
                    {analytics.devices.map((_, index) => (
                      <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip 
                    formatter={(val: any, _name: any, item: any) => [`${val} (${item.payload.percentage}%)`, item.payload.name]}
                    contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', borderRadius: '0.75rem', fontSize: '12px' }}
                  />
                  <Legend 
                    formatter={(value) => <span className="text-xs text-slate-300">{value}</span>}
                  />
                </PieChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <p className="text-sm text-slate-500 py-10 text-center">No device data available yet.</p>
          )}
        </div>

        {/* Top Referrers */}
        <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6 shadow-sm">
          <div className="flex items-center gap-2 mb-4">
            <Compass className="w-5 h-5 text-sky-400" />
            <h3 className="text-base font-semibold text-white">Top Referrers</h3>
          </div>
          {analytics.top_referrers.length > 0 ? (
            <div className="space-y-3">
              {analytics.top_referrers.slice(0, 5).map((ref, idx) => (
                <div key={idx} className="flex items-center justify-between text-sm py-1 border-b border-slate-800/60 last:border-0">
                  <span className="text-slate-300 truncate max-w-xs font-mono text-xs">{ref.name}</span>
                  <div className="flex items-center gap-2">
                    <span className="text-slate-400 font-medium text-xs">{ref.count}</span>
                    <span className="text-xs font-semibold text-sky-400 w-12 text-right">{ref.percentage}%</span>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <p className="text-sm text-slate-500 py-10 text-center">No referrer data recorded yet.</p>
          )}
        </div>
      </div>
    </div>
  );
};
