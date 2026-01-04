import React, { useState, useRef, useEffect } from 'react';
import { Send, Loader2, Sparkles } from 'lucide-react';

interface InputBarProps {
  onSend: (message: string) => void;
  isLoading: boolean;
  disabled?: boolean;
  prefillText?: string;
  onPrefillUsed?: () => void;
}

export const InputBar: React.FC<InputBarProps> = ({ onSend, isLoading, disabled, prefillText, onPrefillUsed }) => {
  const [message, setMessage] = useState('');
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  // Handle prefill text from example cards
  useEffect(() => {
    if (prefillText) {
      setMessage(prefillText);
      textareaRef.current?.focus();
      if (onPrefillUsed) {
        onPrefillUsed();
      }
    }
  }, [prefillText, onPrefillUsed]);

  // Auto-resize textarea
  useEffect(() => {
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
      textareaRef.current.style.height = `${Math.min(textareaRef.current.scrollHeight, 120)}px`;
    }
  }, [message]);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (message.trim() && !isLoading && !disabled) {
      onSend(message.trim());
      setMessage('');
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSubmit(e);
    }
  };

  return (
    <div className="flex-shrink-0 bg-white dark:bg-neutral-800 border-t border-gray-200 dark:border-neutral-700">
      <form onSubmit={handleSubmit} className="p-4">
        <div className="max-w-4xl mx-auto">
          {/* Input container */}
          <div className="relative flex items-end gap-3 bg-gray-50 dark:bg-neutral-900 rounded-2xl border-2 border-gray-200 dark:border-neutral-700 focus-within:border-orange-500 dark:focus-within:border-orange-500 focus-within:shadow-lg focus-within:shadow-orange-500/10 transition-all duration-200 p-2">
            {/* AI indicator */}
            <div className="flex-shrink-0 w-10 h-10 rounded-xl bg-gradient-to-br from-orange-500 to-red-500 flex items-center justify-center shadow-md">
              <Sparkles className="w-5 h-5 text-white" />
            </div>

            {/* Textarea */}
            <div className="flex-1 min-w-0">
              <textarea
                ref={textareaRef}
                value={message}
                onChange={(e) => setMessage(e.target.value)}
                onKeyDown={handleKeyDown}
                placeholder="Ask me to control the browser..."
                disabled={disabled}
                rows={1}
                className="w-full bg-transparent text-gray-800 dark:text-neutral-200
                         placeholder-gray-400 dark:placeholder-neutral-500
                         resize-none border-0 focus:ring-0 focus:outline-none
                         text-sm py-2.5 px-1"
              />
            </div>

            {/* Send button */}
            <button
              type="submit"
              disabled={!message.trim() || isLoading || disabled}
              className={`flex-shrink-0 w-10 h-10 rounded-xl flex items-center justify-center transition-all duration-200 ${
                message.trim() && !isLoading && !disabled
                  ? 'bg-gradient-to-br from-orange-500 to-red-500 text-white shadow-md hover:shadow-lg hover:scale-105 active:scale-95'
                  : 'bg-gray-200 dark:bg-neutral-700 text-gray-400 dark:text-neutral-500 cursor-not-allowed'
              }`}
            >
              {isLoading ? (
                <Loader2 className="w-5 h-5 animate-spin" />
              ) : (
                <Send className="w-5 h-5" />
              )}
            </button>
          </div>

          {/* Hints */}
          <div className="flex items-center justify-center gap-6 mt-3">
            <span className="flex items-center gap-1.5 text-xs text-gray-400 dark:text-neutral-500">
              <kbd className="px-1.5 py-0.5 bg-gray-200 dark:bg-neutral-700 rounded text-[10px] font-mono font-medium">Enter</kbd>
              <span>to send</span>
            </span>
            <span className="flex items-center gap-1.5 text-xs text-gray-400 dark:text-neutral-500">
              <kbd className="px-1.5 py-0.5 bg-gray-200 dark:bg-neutral-700 rounded text-[10px] font-mono font-medium">Shift + Enter</kbd>
              <span>for new line</span>
            </span>
          </div>
        </div>
      </form>
    </div>
  );
};
