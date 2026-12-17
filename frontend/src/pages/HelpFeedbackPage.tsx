import React, { useState } from 'react';
import { HelpCircle, Send, CheckCircle2 } from 'lucide-react';
import { useI18n } from '../hooks/useI18n';

export const HelpFeedbackPage: React.FC = () => {
  const { t } = useI18n();
  const [topic, setTopic] = useState('General Usage');
  const [message, setMessage] = useState('');
  const [submitted, setSubmitted] = useState(false);

  const handleFeedback = (e: React.FormEvent) => {
    e.preventDefault();
    if (!message.trim()) return;
    const saved = JSON.parse(localStorage.getItem('kisan_sahayak_feedback') || '[]') as Array<{
      topic: string;
      message: string;
      date: string;
    }>;
    saved.push({ topic, message: message.trim(), date: new Date().toISOString() });
    localStorage.setItem('kisan_sahayak_feedback', JSON.stringify(saved));
    setMessage('');
    setSubmitted(true);
  };

  return (
    <div className="max-w-4xl space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-[#1E3B23]">{t('help.title')}</h1>
        <p className="text-sm text-gray-600 mt-1">{t('help.subtitle')}</p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
        <div className="bg-white border border-[#E2E0D6] rounded-2xl p-5 space-y-3">
          <div className="flex items-center gap-2 text-[#1E3B23] font-bold">
            <HelpCircle className="h-5 w-5 text-[#2D5A34]" />
            <h2>Quick Instructions</h2>
          </div>
          <ul className="text-sm text-gray-700 space-y-2 list-disc pl-4">
            <li>
              <strong>My Farms:</strong> Register each plot with crop, soil type, and sowing dates.
            </li>
            <li>
              <strong>Scan a Leaf:</strong> Upload or capture a close-up photo of a crop leaf in
              daylight. Non-leaf photos are rejected automatically.
            </li>
            <li>
              <strong>Analyze Soil:</strong> Upload a Soil Health Card PDF/image, paste text, or
              enter lab values to compare against ICAR ranges.
            </li>
            <li>
              <strong>Estimate Yield:</strong> Forecast harvest based on crop, state, season, area,
              and rainfall, and log actual yields after harvest.
            </li>
          </ul>
        </div>

        <div className="bg-white border border-[#E2E0D6] rounded-2xl p-5 space-y-3">
          <h2 className="font-bold text-[#1E3B23]">Troubleshooting &amp; App Info</h2>
          <ul className="text-sm text-gray-700 space-y-2 list-disc pl-4">
            <li>
              <strong>“Please upload a Valid image only”:</strong> Ensure the photo clearly shows
              green plant foliage rather than documents, walls, or portraits.
            </li>
            <li>
              <strong>Scanned Image OCR:</strong> Requires Tesseract OCR installed on the host
              system; digital PDFs, text paste, and manual entry work directly.
            </li>
            <li>
              <strong>Advisory Notice:</strong> Kisan Sahayak provides decision support only. Always
              confirm field treatments with your local agricultural officer or KVK.
            </li>
          </ul>
        </div>
      </div>

      <form
        onSubmit={handleFeedback}
        className="bg-white border border-[#E2E0D6] rounded-2xl p-6 space-y-4"
      >
        <h2 className="font-bold text-[#1E3B23]">Send Feedback</h2>
        {submitted && (
          <div className="p-3 rounded-xl bg-[#EBF2EA] text-[#1E3B23] text-sm font-medium flex items-center gap-2">
            <CheckCircle2 className="h-4 w-4" />
            <span>Thank you. Your feedback has been saved locally.</span>
          </div>
        )}
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <div>
            <label className="block text-xs font-medium text-gray-700 mb-1">Topic</label>
            <select
              value={topic}
              onChange={(e) => setTopic(e.target.value)}
              className="w-full rounded-xl border border-[#D6D3C7] px-3 py-2.5 text-sm bg-white"
            >
              <option>General Usage</option>
              <option>Leaf Scanner Accuracy</option>
              <option>Soil Report Parsing</option>
              <option>Telugu Translation</option>
            </select>
          </div>
          <div className="sm:col-span-2">
            <label className="block text-xs font-medium text-gray-700 mb-1">Message</label>
            <input
              type="text"
              required
              placeholder="Share suggestions or report an issue..."
              value={message}
              onChange={(e) => setMessage(e.target.value)}
              className="w-full rounded-xl border border-[#D6D3C7] px-3.5 py-2.5 text-sm"
            />
          </div>
        </div>
        <button
          type="submit"
          className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-[#2D5A34] text-white text-sm font-semibold min-h-[44px]"
        >
          <Send className="h-4 w-4" />
          <span>Submit Feedback</span>
        </button>
      </form>
    </div>
  );
};
