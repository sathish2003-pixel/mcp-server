import React from 'react';
import { Zap } from 'lucide-react';

interface QuickActionsProps {
  content: string;
  onActionClick: (action: string) => void;
}

export const QuickActions: React.FC<QuickActionsProps> = ({ content, onActionClick }) => {
  // Extract bullet points as actions
  const extractActions = (text: string): string[] => {
    const lines = text.split('\n');
    const actions: string[] = [];

    for (const line of lines) {
      const trimmed = line.trim();
      // Match bullet points (•, -, *, or numbered lists)
      if (trimmed.match(/^[•\-\*]\s+/) || trimmed.match(/^\d+\.\s+/)) {
        const action = trimmed
          .replace(/^[•\-\*]\s+/, '')
          .replace(/^\d+\.\s+/, '')
          .trim();
        if (action && action.length > 3) {
          actions.push(action);
        }
      }
    }

    return actions.slice(0, 4); // Max 4 actions
  };

  const actions = extractActions(content);

  if (actions.length === 0) {
    return null;
  }

  return (
    <div className="mt-4 space-y-2">
      <div className="flex items-center gap-2 text-xs font-semibold text-neutral-500 dark:text-neutral-400 uppercase tracking-wide mb-3">
        <Zap className="w-3.5 h-3.5" />
        Quick Actions
      </div>
      <div className="grid gap-2">
        {actions.map((action, index) => (
          <button
            key={index}
            onClick={() => onActionClick(action)}
            className="group w-full text-left px-4 py-3 rounded-lg bg-gradient-to-r from-orange-50 to-red-50 dark:from-orange-900/20 dark:to-red-900/20 border border-orange-200 dark:border-orange-800 hover:border-orange-400 dark:hover:border-orange-600 hover:shadow-lg hover:shadow-orange-500/20 hover:scale-[1.02] active:scale-[0.98] transition-all duration-200"
          >
            <div className="flex items-center gap-3">
              <div className="flex-shrink-0 w-6 h-6 rounded-md bg-orange-500/10 flex items-center justify-center text-orange-600 dark:text-orange-400 font-bold text-xs group-hover:bg-orange-500 group-hover:text-white transition-colors">
                {index + 1}
              </div>
              <span className="text-sm text-neutral-700 dark:text-neutral-200 group-hover:text-orange-700 dark:group-hover:text-orange-300 transition-colors">
                {action}
              </span>
            </div>
          </button>
        ))}
      </div>
    </div>
  );
};
