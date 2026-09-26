import React, { useRef, useState } from 'react';
import { QRCodeCanvas } from 'qrcode.react';
import { Check, Copy, Download } from 'lucide-react';
import { Modal } from './Modal';
import { ChannelBadge } from './ChannelBadge';

interface QRModalProps {
  isOpen: boolean;
  onClose: () => void;
  shortUrl: string;
  channelTag: string;
  title?: string;
}

export const QRModal: React.FC<QRModalProps> = ({
  isOpen,
  onClose,
  shortUrl,
  channelTag,
  title
}) => {
  const qrRef = useRef<HTMLDivElement>(null);
  const [copied, setCopied] = useState(false);

  const handleCopy = async () => {
    await navigator.clipboard.writeText(shortUrl);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const handleDownload = () => {
    if (!qrRef.current) return;
    const canvas = qrRef.current.querySelector('canvas');
    if (!canvas) return;

    const image = canvas.toDataURL('image/png');
    const link = document.createElement('a');
    link.href = image;
    link.download = `qr_${channelTag}_${Date.now()}.png`;
    link.click();
  };

  return (
    <Modal isOpen={isOpen} onClose={onClose} title="QR Code & Channel Link" maxWidth="max-w-md">
      <div className="flex flex-col items-center space-y-5">
        <div className="flex items-center gap-2">
          <ChannelBadge channel={channelTag} />
          {title && <span className="text-sm font-medium text-slate-300">{title}</span>}
        </div>

        {/* QR Code Container */}
        <div 
          ref={qrRef} 
          className="p-4 bg-white rounded-2xl shadow-xl flex items-center justify-center border-4 border-slate-700/50"
        >
          <QRCodeCanvas 
            value={shortUrl} 
            size={220} 
            level="H" 
            includeMargin={true}
          />
        </div>

        {/* Short URL input */}
        <div className="w-full flex items-center gap-2 bg-slate-950 border border-slate-800 rounded-xl p-2">
          <input
            type="text"
            readOnly
            value={shortUrl}
            className="flex-1 bg-transparent text-sm text-slate-200 px-2 outline-none font-mono"
          />
          <button
            onClick={handleCopy}
            className="px-3 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-semibold flex items-center gap-1.5 transition"
          >
            {copied ? <Check className="w-3.5 h-3.5" /> : <Copy className="w-3.5 h-3.5" />}
            {copied ? 'Copied' : 'Copy'}
          </button>
        </div>

        <button
          onClick={handleDownload}
          className="w-full py-2.5 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-200 text-sm font-medium flex items-center justify-center gap-2 border border-slate-700 transition"
        >
          <Download className="w-4 h-4" />
          Download High-Res PNG
        </button>
      </div>
    </Modal>
  );
};
