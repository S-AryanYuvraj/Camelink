import React from 'react';
import { 
  Mail, 
  Video, 
  QrCode, 
  Share2,
  Camera,
  MessageSquare,
  Users
} from 'lucide-react';

interface ChannelBadgeProps {
  channel: string;
  size?: 'sm' | 'md';
}

export const ChannelBadge: React.FC<ChannelBadgeProps> = ({ channel, size = 'md' }) => {
  const normalized = channel.toLowerCase().trim();

  let colorClasses = 'bg-slate-800 text-slate-300 border-slate-700';
  let Icon = Share2;

  if (normalized.includes('insta')) {
    colorClasses = 'bg-pink-950/60 text-pink-400 border-pink-800/50';
    Icon = Camera;
  } else if (normalized.includes('twit') || normalized === 'x') {
    colorClasses = 'bg-sky-950/60 text-sky-400 border-sky-800/50';
    Icon = MessageSquare;
  } else if (normalized.includes('email') || normalized.includes('letter')) {
    colorClasses = 'bg-emerald-950/60 text-emerald-400 border-emerald-800/50';
    Icon = Mail;
  } else if (normalized.includes('tiktok') || normalized.includes('you') || normalized.includes('yt')) {
    colorClasses = 'bg-rose-950/60 text-rose-400 border-rose-800/50';
    Icon = Video;
  } else if (normalized.includes('linked')) {
    colorClasses = 'bg-blue-950/60 text-blue-400 border-blue-800/50';
    Icon = Users;
  } else if (normalized.includes('qr')) {
    colorClasses = 'bg-purple-950/60 text-purple-400 border-purple-800/50';
    Icon = QrCode;
  }

  const sizeClasses = size === 'sm' 
    ? 'text-xs px-2 py-0.5 gap-1.5' 
    : 'text-sm px-2.5 py-1 gap-2';

  return (
    <span className={`inline-flex items-center font-medium rounded-full border ${colorClasses} ${sizeClasses}`}>
      <Icon className={size === 'sm' ? 'w-3 h-3' : 'w-4 h-4'} />
      <span className="capitalize">{channel}</span>
    </span>
  );
};
