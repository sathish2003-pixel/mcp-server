import React from 'react';
import { Bot, Sparkles, Wrench, CheckCircle, XCircle, Loader2 } from 'lucide-react';

interface TypingIndicatorProps {
  status?: string;
  toolName?: string;
  toolParams?: Record<string, any>;
}

export const TypingIndicator: React.FC<TypingIndicatorProps> = ({
  status = 'thinking',
  toolName,
  toolParams
}) => {
  const getStatusDisplay = () => {
    if (toolName) {
      return (
        <div className="space-y-2">
          <div className="flex items-center gap-2">
            <Wrench className="w-4 h-4 text-orange-500 animate-pulse" />
            <span className="text-sm font-medium text-neutral-700 dark:text-neutral-300">
              Executing: <code className="px-1.5 py-0.5 bg-orange-50 dark:bg-orange-900/20 text-orange-600 dark:text-orange-400 rounded text-xs font-mono">{toolName}</code>
            </span>
          </div>
          {toolParams && Object.keys(toolParams).length > 0 && (
            <div className="text-xs text-neutral-500 dark:text-neutral-400 pl-6 font-mono">
              {JSON.stringify(toolParams, null, 2).split('\n').slice(0, 3).join('\n')}
              {JSON.stringify(toolParams, null, 2).split('\n').length > 3 && '...'}
            </div>
          )}
        </div>
      );
    }

    return (
      <div className="flex items-center gap-3">
        <div className="flex items-center gap-1">
          <div className="typing-dot w-2.5 h-2.5 bg-gradient-to-r from-orange-500 to-red-500 rounded-full"></div>
          <div className="typing-dot w-2.5 h-2.5 bg-gradient-to-r from-orange-500 to-red-500 rounded-full"></div>
          <div className="typing-dot w-2.5 h-2.5 bg-gradient-to-r from-orange-500 to-red-500 rounded-full"></div>
        </div>
        <span className="text-sm font-medium text-neutral-500 dark:text-neutral-400 flex items-center gap-1.5">
          <Sparkles className="w-3.5 h-3.5 text-orange-500" />
          {status === 'thinking' ? 'AI is thinking...' : status}
        </span>
      </div>
    );
  };

  return (
    <div className="message-animate flex items-start gap-3 mb-6">
      {/* Avatar */}
      <div className="flex-shrink-0 w-9 h-9 rounded-xl bg-gradient-to-br from-orange-400 to-red-500 flex items-center justify-center shadow-lg shadow-red-500/25 pulse-glow">
        <Bot className="w-5 h-5 text-white" />
      </div>

      {/* Typing bubble */}
      <div className="bg-white dark:bg-neutral-800 rounded-2xl rounded-tl-sm px-5 py-4 border border-orange-100 dark:border-neutral-700 shadow-sm min-w-[200px]">
        {getStatusDisplay()}
      </div>
    </div>
  );
};
