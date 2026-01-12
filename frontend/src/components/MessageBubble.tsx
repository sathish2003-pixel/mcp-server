import React from 'react';
import ReactMarkdown from 'react-markdown';
import { User, Bot, AlertCircle, Sparkles } from 'lucide-react';
import type { Message } from '../types';
import { ScreenshotViewer } from './ScreenshotViewer';
import { QuickActions } from './QuickActions';

interface MessageBubbleProps {
  message: Message;
  onActionClick?: (action: string) => void;
}

export const MessageBubble: React.FC<MessageBubbleProps> = ({ message, onActionClick }) => {
  const isUser = message.role === 'user';
  const isSystem = message.role === 'system';
  const hasError = message.metadata?.error;
  const screenshots = message.metadata?.screenshots || [];
  const isAssistant = message.role === 'assistant';

  return (
    <div
      className={`message-animate flex ${isUser ? 'justify-end' : 'justify-start'} mb-6`}
    >
      <div
        className={`flex max-w-[85%] ${isUser ? 'flex-row-reverse' : 'flex-row'} items-start gap-3`}
      >
        {/* Avatar */}
        <div
          className={`flex-shrink-0 w-9 h-9 rounded-xl flex items-center justify-center shadow-lg ${
            isUser
              ? 'bg-gradient-to-br from-orange-500 to-red-500 shadow-orange-500/25'
              : isSystem
                ? 'bg-gray-500 shadow-gray-500/25'
                : 'bg-gradient-to-br from-orange-400 to-red-500 shadow-red-500/25'
          }`}
        >
          {isUser ? (
            <User className="w-5 h-5 text-white" />
          ) : (
            <Bot className="w-5 h-5 text-white" />
          )}
        </div>

        {/* Message content */}
        <div
          className={`rounded-2xl px-4 py-3 ${
            isUser
              ? 'bg-gradient-to-br from-orange-500 to-red-500 text-white rounded-tr-sm shadow-lg shadow-orange-500/20'
              : hasError
                ? 'bg-red-50 dark:bg-red-900/20 text-red-800 dark:text-red-200 border border-red-200 dark:border-red-800/50 rounded-tl-sm'
                : 'bg-white dark:bg-neutral-800 text-gray-800 dark:text-neutral-200 rounded-tl-sm border border-gray-200 dark:border-neutral-700 shadow-sm'
          }`}
        >
          {/* AI indicator for assistant messages */}
          {!isUser && !hasError && (
            <div className="flex items-center gap-1.5 mb-2 pb-2 border-b border-gray-100 dark:border-neutral-700">
              <Sparkles className="w-3.5 h-3.5 text-orange-500" />
              <span className="text-xs font-semibold text-orange-600 dark:text-orange-400">AI Response</span>
            </div>
          )}

          {hasError && (
            <div className="flex items-center space-x-2 mb-2 text-red-600 dark:text-red-400">
              <AlertCircle className="w-4 h-4" />
              <span className="text-sm font-semibold">Error</span>
            </div>
          )}

          <div className={`prose prose-sm max-w-none ${isUser ? 'prose-invert' : 'dark:prose-invert'}`}>
            <ReactMarkdown
              components={{
                p: ({ children }) => <p className="mb-2 last:mb-0 leading-relaxed">{children}</p>,
                code: ({ className, children, ...props }) => {
                  const isInline = !className;
                  if (isInline) {
                    return (
                      <code
                        className={`px-1.5 py-0.5 rounded-md text-sm font-medium ${
                          isUser
                            ? 'bg-white/20 text-white'
                            : 'bg-orange-50 dark:bg-orange-900/30 text-orange-700 dark:text-orange-300'
                        }`}
                        {...props}
                      >
                        {children}
                      </code>
                    );
                  }
                  return (
                    <code className={className} {...props}>
                      {children}
                    </code>
                  );
                },
                pre: ({ children }) => (
                  <pre className="bg-gray-900 text-gray-100 rounded-xl p-4 overflow-x-auto my-3 border border-orange-500/20">
                    {children}
                  </pre>
                ),
              }}
            >
              {message.content}
            </ReactMarkdown>
          </div>

          {/* Screenshots */}
          {screenshots.length > 0 && (
            <div className="mt-3 pt-3 border-t border-gray-100 dark:border-neutral-700">
              <ScreenshotViewer screenshotIds={screenshots} />
            </div>
          )}

          {/* Quick Actions for assistant messages */}
          {isAssistant && onActionClick && !hasError && (
            <QuickActions content={message.content} onActionClick={onActionClick} />
          )}

          {/* Timestamp */}
          <div
            className={`text-xs mt-3 pt-2 border-t ${
              isUser
                ? 'text-white/70 border-white/20'
                : 'text-gray-400 dark:text-neutral-500 border-gray-100 dark:border-neutral-700'
            }`}
          >
            {new Date(message.timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
          </div>
        </div>
      </div>
    </div>
  );
};
