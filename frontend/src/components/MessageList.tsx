import React, { useEffect, useRef } from 'react';
import type { Message } from '../types';
import { MessageBubble } from './MessageBubble';
import { TypingIndicator } from './TypingIndicator';
import { Globe, MousePointer, Camera, FileText, Sparkles } from 'lucide-react';

interface MessageListProps {
  messages: Message[];
  isTyping: boolean;
  streamingMessage?: Message | null;
  currentTool?: { name: string; params: Record<string, any> } | null;
  onExampleClick?: (text: string) => void;
}

export const MessageList: React.FC<MessageListProps> = ({
  messages,
  isTyping,
  streamingMessage,
  currentTool,
  onExampleClick,
}) => {
  const bottomRef = useRef<HTMLDivElement>(null);

  // Auto-scroll to bottom when new messages arrive
  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isTyping, streamingMessage]);

  const handleExampleClick = (text: string) => {
    if (onExampleClick) {
      onExampleClick(text);
    }
  };

  return (
    <div className="flex-1 overflow-y-auto custom-scrollbar bg-gray-50 dark:bg-neutral-900">
      {messages.length === 0 && !isTyping ? (
        // Empty state - centered content with proper spacing
        <div className="min-h-full flex flex-col items-center justify-center p-8 py-12">
          <div className="max-w-lg text-center">
            {/* Animated icon */}
            <div className="float-animation mb-8">
              <div className="w-24 h-24 mx-auto rounded-3xl bg-gradient-to-br from-orange-500 to-red-500 flex items-center justify-center shadow-2xl shadow-orange-500/30">
                <Globe className="w-12 h-12 text-white" />
              </div>
            </div>

            <h3 className="text-3xl font-bold gradient-text mb-4">
              Welcome to Browser AI
            </h3>
            <p className="text-gray-500 dark:text-neutral-400 mb-10 text-lg">
              Control your browser using natural language. Just tell me what you want to do!
            </p>

            {/* Example commands */}
            <div className="space-y-4">
              <p className="text-xs font-semibold text-gray-400 dark:text-neutral-500 uppercase tracking-wider mb-5">
                Click to try these commands
              </p>

              <div className="grid gap-3">
                <ExampleCard
                  icon={<Globe className="w-4 h-4" />}
                  text="Go to google.com and search for cats"
                  onClick={() => handleExampleClick("Go to google.com and search for cats")}
                />
                <ExampleCard
                  icon={<Camera className="w-4 h-4" />}
                  text="Take a screenshot of the current page"
                  onClick={() => handleExampleClick("Take a screenshot of the current page")}
                />
                <ExampleCard
                  icon={<MousePointer className="w-4 h-4" />}
                  text="Click the login button"
                  onClick={() => handleExampleClick("Click the login button")}
                />
                <ExampleCard
                  icon={<FileText className="w-4 h-4" />}
                  text="Fill the form with my details"
                  onClick={() => handleExampleClick("Fill the form with my details")}
                />
              </div>
            </div>

            {/* AI badge */}
            <div className="mt-10 inline-flex items-center gap-2 px-4 py-2 rounded-full bg-orange-100 dark:bg-orange-900/30">
              <Sparkles className="w-4 h-4 text-orange-500" />
              <span className="text-sm font-medium text-orange-700 dark:text-orange-300">
                Powered by AI
              </span>
            </div>
          </div>
        </div>
      ) : (
        // Messages list
        <div className="p-6">
          <div className="max-w-4xl mx-auto">
            {messages.map((message) => (
              <MessageBubble
                key={message.id}
                message={message}
                onActionClick={onExampleClick}
              />
            ))}
            {streamingMessage && (
              <MessageBubble
                key={streamingMessage.id}
                message={streamingMessage}
                onActionClick={onExampleClick}
              />
            )}
            {(isTyping || currentTool) && (
              <TypingIndicator
                status={currentTool ? 'tool' : 'thinking'}
                toolName={currentTool?.name}
                toolParams={currentTool?.params}
              />
            )}
            <div ref={bottomRef} />
          </div>
        </div>
      )}
    </div>
  );
};

// Example card component - clickable to fill input
const ExampleCard: React.FC<{ icon: React.ReactNode; text: string; onClick?: () => void }> = ({ icon, text, onClick }) => (
  <button
    onClick={onClick}
    className="group w-full flex items-center gap-4 px-5 py-4 rounded-xl bg-white dark:bg-neutral-800 border-2 border-gray-200 dark:border-neutral-700 hover:border-orange-400 dark:hover:border-orange-600 hover:shadow-xl hover:shadow-orange-500/15 hover:scale-[1.02] active:scale-[0.98] transition-all duration-200 cursor-pointer text-left"
  >
    <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-orange-100 to-orange-50 dark:from-orange-900/40 dark:to-orange-800/20 flex items-center justify-center text-orange-600 dark:text-orange-400 group-hover:scale-110 group-hover:rotate-3 transition-all duration-200">
      {icon}
    </div>
    <span className="text-sm text-gray-700 dark:text-neutral-200 font-medium group-hover:text-orange-600 dark:group-hover:text-orange-400 transition-colors">
      "{text}"
    </span>
  </button>
);
