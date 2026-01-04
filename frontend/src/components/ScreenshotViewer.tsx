import React, { useState } from 'react';
import { X, ZoomIn, Download, ExternalLink, Image } from 'lucide-react';
import { api } from '../services/api';

interface ScreenshotViewerProps {
  screenshotIds: string[];
}

export const ScreenshotViewer: React.FC<ScreenshotViewerProps> = ({ screenshotIds }) => {
  const [selectedImage, setSelectedImage] = useState<string | null>(null);

  if (screenshotIds.length === 0) return null;

  const handleDownload = (screenshotId: string) => {
    const url = api.getScreenshotUrl(screenshotId);
    const link = document.createElement('a');
    link.href = url;
    link.download = `screenshot-${screenshotId}.png`;
    link.click();
  };

  return (
    <>
      {/* Thumbnail grid */}
      <div className="flex flex-wrap gap-3">
        {screenshotIds.map((id) => (
          <div
            key={id}
            className="relative group cursor-pointer"
            onClick={() => setSelectedImage(id)}
          >
            <img
              src={api.getScreenshotUrl(id)}
              alt="Screenshot"
              className="w-52 h-36 object-cover rounded-xl border-2 border-orange-200 dark:border-neutral-600
                       hover:border-orange-500 dark:hover:border-orange-500 transition-all duration-200
                       shadow-md hover:shadow-xl hover:shadow-orange-500/20"
            />
            <div className="absolute inset-0 bg-gradient-to-t from-black/60 via-transparent to-transparent opacity-0 group-hover:opacity-100 transition-opacity rounded-xl flex items-end justify-center pb-3">
              <div className="flex items-center gap-1.5 text-white text-sm font-medium">
                <ZoomIn className="w-4 h-4" />
                <span>View</span>
              </div>
            </div>
            <div className="absolute top-2 right-2 w-6 h-6 rounded-lg bg-orange-500 flex items-center justify-center opacity-0 group-hover:opacity-100 transition-opacity">
              <Image className="w-3.5 h-3.5 text-white" />
            </div>
          </div>
        ))}
      </div>

      {/* Full-screen modal */}
      {selectedImage && (
        <div
          className="fixed inset-0 z-50 bg-black/90 backdrop-blur-sm flex items-center justify-center p-4"
          onClick={() => setSelectedImage(null)}
        >
          <div className="relative max-w-full max-h-full" onClick={(e) => e.stopPropagation()}>
            {/* Controls */}
            <div className="absolute -top-12 right-0 flex items-center gap-2">
              <button
                onClick={() => handleDownload(selectedImage)}
                className="flex items-center gap-2 px-3 py-2 bg-white/10 hover:bg-orange-500 rounded-lg text-white transition-all duration-200"
                title="Download"
              >
                <Download className="w-4 h-4" />
                <span className="text-sm font-medium">Download</span>
              </button>
              <a
                href={api.getScreenshotUrl(selectedImage)}
                target="_blank"
                rel="noopener noreferrer"
                className="flex items-center gap-2 px-3 py-2 bg-white/10 hover:bg-orange-500 rounded-lg text-white transition-all duration-200"
                title="Open in new tab"
              >
                <ExternalLink className="w-4 h-4" />
                <span className="text-sm font-medium">Open</span>
              </a>
              <button
                onClick={() => setSelectedImage(null)}
                className="p-2 bg-white/10 hover:bg-red-500 rounded-lg text-white transition-all duration-200"
                title="Close"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            {/* Image */}
            <img
              src={api.getScreenshotUrl(selectedImage)}
              alt="Screenshot full view"
              className="max-w-[90vw] max-h-[85vh] object-contain rounded-xl shadow-2xl border-2 border-orange-500/30"
            />
          </div>
        </div>
      )}
    </>
  );
};
