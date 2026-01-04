import React from 'react';
import { Plus, MessageSquare, Trash2, Clock, Zap } from 'lucide-react';
import type { Session } from '../types';

interface SessionSidebarProps {
  sessions: Session[];
  currentSessionId: string | null;
  onSelectSession: (sessionId: string) => void;
  onNewSession: () => void;
  onCloseSession: (sessionId: string) => void;
  isOpen: boolean;
}

export const SessionSidebar: React.FC<SessionSidebarProps> = ({
  sessions,
  currentSessionId,
  onSelectSession,
  onNewSession,
  onCloseSession,
  isOpen,
}) => {
  const formatDate = (dateString: string) => {
    const date = new Date(dateString);
    const now = new Date();
    const diff = now.getTime() - date.getTime();
    const minutes = Math.floor(diff / 60000);
    const hours = Math.floor(diff / 3600000);
    const days = Math.floor(diff / 86400000);

    if (minutes < 1) return 'Just now';
    if (minutes < 60) return `${minutes}m ago`;
    if (hours < 24) return `${hours}h ago`;
    if (days < 7) return `${days}d ago`;
    return date.toLocaleDateString();
  };

  if (!isOpen) return null;

  return (
    <div className="w-72 bg-white dark:bg-neutral-800 border-r border-gray-200 dark:border-neutral-700 flex flex-col h-full">
      {/* Header */}
      <div className="flex-shrink-0 p-4 border-b border-gray-100 dark:border-neutral-700">
        <button
          onClick={onNewSession}
          className="w-full flex items-center justify-center space-x-2 px-4 py-3
                   btn-primary text-white rounded-xl font-semibold shadow-lg shadow-orange-500/25"
        >
          <Plus className="w-5 h-5" />
          <span>New Session</span>
        </button>
      </div>

      {/* Session list - scrollable */}
      <div className="flex-1 overflow-y-auto custom-scrollbar px-3 py-3">
        {sessions.length === 0 ? (
          <div className="text-center py-12 px-4">
            <div className="w-16 h-16 mx-auto mb-4 rounded-2xl bg-orange-50 dark:bg-orange-900/30 flex items-center justify-center">
              <Zap className="w-8 h-8 text-orange-500" />
            </div>
            <p className="text-sm font-medium text-gray-600 dark:text-neutral-300">No sessions yet</p>
            <p className="text-xs text-gray-400 dark:text-neutral-500 mt-1">Create one to get started</p>
          </div>
        ) : (
          <div className="space-y-2">
            {sessions.map((session) => (
              <div
                key={session.id}
                className={`session-item group relative rounded-xl transition-all duration-200 cursor-pointer ${
                  currentSessionId === session.id
                    ? 'bg-orange-50 dark:bg-orange-900/20 shadow-md shadow-orange-500/10 border border-orange-200 dark:border-orange-800/50'
                    : 'bg-gray-50 dark:bg-neutral-700/50 hover:bg-orange-50/50 dark:hover:bg-neutral-700 border border-transparent'
                }`}
                onClick={() => onSelectSession(session.id)}
              >
                <div className="p-3">
                  <div className="flex items-start justify-between">
                    <div className="flex-1 min-w-0">
                      <div className="flex items-center space-x-2">
                        <div className={`w-8 h-8 rounded-lg flex items-center justify-center flex-shrink-0 ${
                          currentSessionId === session.id
                            ? 'bg-gradient-to-br from-orange-500 to-red-500 shadow-sm'
                            : 'bg-orange-100 dark:bg-neutral-600'
                        }`}>
                          <MessageSquare className={`w-4 h-4 ${
                            currentSessionId === session.id ? 'text-white' : 'text-orange-600 dark:text-orange-400'
                          }`} />
                        </div>
                        <div className="flex-1 min-w-0">
                          <span className={`text-sm font-semibold truncate block ${
                            currentSessionId === session.id
                              ? 'text-orange-700 dark:text-orange-300'
                              : 'text-gray-700 dark:text-neutral-200'
                          }`}>
                            {session.page_title || session.id}
                          </span>
                          <div className="flex items-center space-x-1.5 mt-0.5">
                            <Clock className="w-3 h-3 text-gray-400 dark:text-neutral-400" />
                            <span className="text-xs text-gray-400 dark:text-neutral-400">{formatDate(session.last_activity_at)}</span>
                            <span className="text-gray-300 dark:text-neutral-600">•</span>
                            <span className="text-xs text-gray-400 dark:text-neutral-400">{session.message_count} msgs</span>
                          </div>
                        </div>
                      </div>
                      {session.current_url && (
                        <div className="text-xs text-gray-400 dark:text-neutral-500 truncate mt-2 pl-10">
                          {session.current_url}
                        </div>
                      )}
                    </div>

                    {/* Delete button */}
                    <button
                      onClick={(e) => {
                        e.stopPropagation();
                        onCloseSession(session.id);
                      }}
                      className="opacity-0 group-hover:opacity-100 p-1.5 hover:bg-red-100 dark:hover:bg-red-900/30
                               rounded-lg text-gray-400 hover:text-red-500 transition-all ml-2"
                      title="Close session"
                    >
                      <Trash2 className="w-4 h-4" />
                    </button>
                  </div>
                </div>

                {/* Active indicator */}
                {currentSessionId === session.id && (
                  <div className="absolute left-0 top-1/2 -translate-y-1/2 w-1 h-8 bg-gradient-to-b from-orange-500 to-red-500 rounded-r-full" />
                )}
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Footer */}
      <div className="flex-shrink-0 p-4 border-t border-gray-100 dark:border-neutral-700 bg-gray-50 dark:bg-neutral-800">
        <div className="flex items-center justify-between text-xs">
          <span className="text-gray-400 dark:text-neutral-500 font-medium">
            {sessions.length} session{sessions.length !== 1 ? 's' : ''}
          </span>
          <span className="text-orange-500 font-semibold">Browser AI</span>
        </div>
      </div>
    </div>
  );
};
