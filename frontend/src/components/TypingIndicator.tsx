import React from 'react';
import { Bot, Sparkles } from 'lucide-react';

export const TypingIndicator: React.FC = () => {
  return (
    <div className="message-animate flex items-start gap-3 mb-6">
      {/* Avatar */}
      <div className="flex-shrink-0 w-9 h-9 rounded-xl bg-gradient-to-br from-orange-400 to-red-500 flex items-center justify-center shadow-lg shadow-red-500/25 pulse-glow">
        <Bot className="w-5 h-5 text-white" />
      </div>

      {/* Typing bubble */}
      <div className="bg-white dark:bg-neutral-800 rounded-2xl rounded-tl-sm px-5 py-4 border border-orange-100 dark:border-neutral-700 shadow-sm">
        <div className="flex items-center gap-3">
          <div className="flex items-center gap-1">
            <div className="typing-dot w-2.5 h-2.5 bg-gradient-to-r from-orange-500 to-red-500 rounded-full"></div>
            <div className="typing-dot w-2.5 h-2.5 bg-gradient-to-r from-orange-500 to-red-500 rounded-full"></div>
            <div className="typing-dot w-2.5 h-2.5 bg-gradient-to-r from-orange-500 to-red-500 rounded-full"></div>
          </div>
          <span className="text-sm font-medium text-neutral-500 dark:text-neutral-400 flex items-center gap-1.5">
            <Sparkles className="w-3.5 h-3.5 text-orange-500" />
            AI is thinking...
          </span>
        </div>
      </div>
    </div>
  );
};
