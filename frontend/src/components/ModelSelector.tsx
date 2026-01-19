import React from 'react';
import { Cpu, ChevronDown } from 'lucide-react';

export type AIModel =
  // Claude
  | 'claude-sonnet-4-20250514'
  | 'claude-opus-4-20250514'
  // OpenAI
  | 'gpt-4o'
  | 'gpt-4o-mini'
  | 'gpt-4-turbo'
  | 'gpt-3.5-turbo'
  // Google
  | 'gemini-2.0-flash-exp'
  | 'gemini-1.5-pro'
  | 'gemini-1.5-flash';

interface ModelSelectorProps {
  selectedModel: AIModel;
  onModelChange: (model: AIModel) => void;
}

const models: { id: AIModel; name: string; description: string; icon: string; provider: string }[] = [
  // Claude Models
  {
    id: 'claude-sonnet-4-20250514',
    name: 'Claude Sonnet 4',
    description: 'Latest Sonnet - Balanced & Fast',
    icon: '⚡',
    provider: 'Anthropic',
  },
  {
    id: 'claude-opus-4-20250514',
    name: 'Claude Opus 4',
    description: 'Most Capable - Best Quality',
    icon: '🧠',
    provider: 'Anthropic',
  },
  // OpenAI Models
  {
    id: 'gpt-4o',
    name: 'GPT-4o',
    description: 'Latest GPT-4 - Multimodal',
    icon: '🤖',
    provider: 'OpenAI',
  },
  {
    id: 'gpt-4o-mini',
    name: 'GPT-4o Mini',
    description: 'Affordable GPT-4 - Fast',
    icon: '⚙️',
    provider: 'OpenAI',
  },
  {
    id: 'gpt-4-turbo',
    name: 'GPT-4 Turbo',
    description: 'Previous GPT-4 - Reliable',
    icon: '🔥',
    provider: 'OpenAI',
  },
  {
    id: 'gpt-3.5-turbo',
    name: 'GPT-3.5 Turbo',
    description: 'Fast & Economical',
    icon: '💨',
    provider: 'OpenAI',
  },
  // Google Gemini Models
  {
    id: 'gemini-2.0-flash-exp',
    name: 'Gemini 2.0 Flash',
    description: 'Latest Gemini - Experimental',
    icon: '✨',
    provider: 'Google',
  },
  {
    id: 'gemini-1.5-pro',
    name: 'Gemini 1.5 Pro',
    description: 'Most Capable Gemini',
    icon: '🌟',
    provider: 'Google',
  },
  {
    id: 'gemini-1.5-flash',
    name: 'Gemini 1.5 Flash',
    description: 'Fast & Efficient',
    icon: '⚡',
    provider: 'Google',
  },
];

export const ModelSelector: React.FC<ModelSelectorProps> = ({ selectedModel, onModelChange }) => {
  const [isOpen, setIsOpen] = React.useState(false);
  const dropdownRef = React.useRef<HTMLDivElement>(null);

  const currentModel = models.find((m) => m.id === selectedModel) || models[0];

  // Close dropdown when clicking outside
  React.useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      if (dropdownRef.current && !dropdownRef.current.contains(event.target as Node)) {
        setIsOpen(false);
      }
    };

    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  return (
    <div className="relative" ref={dropdownRef}>
      <button
        onClick={() => setIsOpen(!isOpen)}
        className="flex items-center gap-2 px-3 py-2 bg-white dark:bg-neutral-700 border-2 border-gray-200 dark:border-neutral-600 rounded-xl hover:border-orange-300 dark:hover:border-orange-600 transition-all"
        title="Switch AI Model"
      >
        <Cpu className="w-4 h-4 text-orange-600 dark:text-orange-400" />
        <div className="flex items-center gap-2">
          <span className="text-lg">{currentModel.icon}</span>
          <span className="text-sm font-medium text-gray-700 dark:text-neutral-200 hidden sm:block">
            {currentModel.name}
          </span>
        </div>
        <ChevronDown className={`w-4 h-4 text-gray-500 transition-transform ${isOpen ? 'rotate-180' : ''}`} />
      </button>

      {isOpen && (
        <div className="absolute right-0 mt-2 w-72 bg-white dark:bg-neutral-800 border-2 border-gray-200 dark:border-neutral-700 rounded-xl shadow-2xl z-50 overflow-hidden">
          <div className="px-4 py-3 border-b border-gray-200 dark:border-neutral-700 bg-gradient-to-r from-orange-50 to-red-50 dark:from-orange-900/20 dark:to-red-900/20">
            <h3 className="text-sm font-semibold text-gray-900 dark:text-white flex items-center gap-2">
              <Cpu className="w-4 h-4" />
              Select AI Model
            </h3>
          </div>

          <div className="max-h-96 overflow-y-auto custom-scrollbar">
            {/* Group models by provider */}
            {['Anthropic', 'OpenAI', 'Google'].map((provider) => (
              <div key={provider}>
                <div className="px-4 py-2 bg-gray-100 dark:bg-neutral-900/50 border-b border-gray-200 dark:border-neutral-700">
                  <span className="text-xs font-bold text-gray-600 dark:text-neutral-400 uppercase tracking-wider">
                    {provider}
                  </span>
                </div>
                {models
                  .filter((m) => m.provider === provider)
                  .map((model) => (
                    <button
                      key={model.id}
                      onClick={() => {
                        onModelChange(model.id);
                        setIsOpen(false);
                      }}
                      className={`w-full px-4 py-3 text-left hover:bg-orange-50 dark:hover:bg-neutral-700 transition-colors ${
                        selectedModel === model.id
                          ? 'bg-orange-100 dark:bg-orange-900/30'
                          : ''
                      }`}
                    >
                      <div className="flex items-start gap-3">
                        <span className="text-2xl">{model.icon}</span>
                        <div className="flex-1">
                          <div className="flex items-center gap-2">
                            <span className="font-semibold text-gray-900 dark:text-white text-sm">
                              {model.name}
                            </span>
                            {selectedModel === model.id && (
                              <span className="px-2 py-0.5 text-xs font-medium bg-orange-500 text-white rounded-full">
                                Active
                              </span>
                            )}
                          </div>
                          <p className="text-xs text-gray-500 dark:text-neutral-400 mt-0.5">
                            {model.description}
                          </p>
                        </div>
                      </div>
                    </button>
                  ))}
              </div>
            ))}
          </div>

          <div className="px-4 py-2 border-t border-gray-200 dark:border-neutral-700 bg-gray-50 dark:bg-neutral-900/50">
            <p className="text-xs text-gray-500 dark:text-neutral-400">
              Model can be changed anytime during conversation
            </p>
          </div>
        </div>
      )}
    </div>
  );
};
