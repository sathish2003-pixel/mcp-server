import React, { useEffect, useState, useCallback } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { Menu, Moon, Sun, X, AlertCircle, Sparkles, Globe, Server } from 'lucide-react';
import { useChatStore } from '../store/chatStore';
import { useChat } from '../hooks/useChat';
import { useSession } from '../hooks/useSession';
import { MessageList } from './MessageList';
import { InputBar } from './InputBar';
import { SessionSidebar } from './SessionSidebar';
import { ServerManager } from './ServerManager';
import { ModelSelector } from './ModelSelector';

export const ChatInterface: React.FC = () => {
  const { sessionId: urlSessionId } = useParams<{ sessionId: string }>();
  const navigate = useNavigate();
  const { darkMode, sidebarOpen, toggleDarkMode, toggleSidebar, streamingMessage, currentTool, selectedModel, setSelectedModel } = useChatStore();
  const [prefillText, setPrefillText] = useState<string | undefined>(undefined);
  const [serverManagerOpen, setServerManagerOpen] = useState(false);
  const {
    messages,
    currentSessionId,
    isLoading,
    isTyping,
    error,
    sendMessage,
    createNewSession,
    loadSession,
    clearError,
  } = useChat();
  const { sessions, closeSession, selectSession } = useSession();

  // Initialize dark mode
  useEffect(() => {
    if (darkMode) {
      document.documentElement.classList.add('dark');
    } else {
      document.documentElement.classList.remove('dark');
    }
  }, [darkMode]);

  // Track which session we've already loaded to prevent duplicate calls
  const loadedSessionRef = React.useRef<string | null>(null);
  const isLoadingRef = React.useRef(false);

  // Store refs to avoid dependency issues
  const selectSessionRef = React.useRef(selectSession);
  const loadSessionRef = React.useRef(loadSession);
  selectSessionRef.current = selectSession;
  loadSessionRef.current = loadSession;

  useEffect(() => {
    // Only load if:
    // 1. We have a URL session ID
    // 2. It's different from what we've already loaded
    // 3. We're not currently loading
    if (urlSessionId && loadedSessionRef.current !== urlSessionId && !isLoadingRef.current) {
      isLoadingRef.current = true;
      loadedSessionRef.current = urlSessionId;

      // Update current session in store
      selectSessionRef.current(urlSessionId);

      // Load messages for this session
      loadSessionRef.current(urlSessionId).finally(() => {
        isLoadingRef.current = false;
      });
    }
  }, [urlSessionId]); // Only depend on urlSessionId

  // Update URL when session changes programmatically (e.g., after creating new session)
  useEffect(() => {
    if (currentSessionId && currentSessionId !== urlSessionId && loadedSessionRef.current !== currentSessionId) {
      loadedSessionRef.current = currentSessionId;
      navigate(`/sessions/${currentSessionId}`, { replace: true });
    }
  }, [currentSessionId, urlSessionId, navigate]);

  const handleSelectSession = async (sessionId: string) => {
    navigate(`/sessions/${sessionId}`);
  };

  const handleNewSession = async () => {
    const session = await createNewSession();
    if (session) {
      navigate(`/sessions/${session.id}`);
    }
  };

  const handleCloseSession = async (sessionId: string) => {
    await closeSession(sessionId);
    if (sessionId === currentSessionId) {
      navigate('/');
    }
  };

  // Handle example card click - prefill the input
  const handleExampleClick = useCallback((text: string) => {
    setPrefillText(text);
  }, []);

  // Clear prefill after it's been used
  const handlePrefillUsed = useCallback(() => {
    setPrefillText(undefined);
  }, []);

  return (
    <div className="h-full flex bg-gray-50 dark:bg-neutral-900">
      {/* Sidebar */}
      <SessionSidebar
        sessions={sessions}
        currentSessionId={currentSessionId}
        onSelectSession={handleSelectSession}
        onNewSession={handleNewSession}
        onCloseSession={handleCloseSession}
        isOpen={sidebarOpen}
      />

      {/* Main content */}
      <div className="flex-1 flex flex-col min-w-0 bg-white dark:bg-neutral-900">
        {/* Header */}
        <header className="flex-shrink-0 bg-white dark:bg-neutral-800 border-b border-gray-200 dark:border-neutral-700 shadow-sm">
          <div className="flex items-center justify-between px-4 py-3">
            <div className="flex items-center space-x-4">
              <button
                onClick={toggleSidebar}
                className="p-2.5 hover:bg-orange-50 dark:hover:bg-neutral-700 rounded-xl transition-all duration-200 group"
                title={sidebarOpen ? 'Close sidebar' : 'Open sidebar'}
              >
                {sidebarOpen ? (
                  <X className="w-5 h-5 text-orange-600 dark:text-orange-400 group-hover:rotate-90 transition-transform" />
                ) : (
                  <Menu className="w-5 h-5 text-orange-600 dark:text-orange-400" />
                )}
              </button>

              <div className="flex items-center space-x-3">
                <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-orange-500 to-red-500 flex items-center justify-center shadow-lg shadow-orange-500/25">
                  <Globe className="w-5 h-5 text-white" />
                </div>
                <div>
                  <h1 className="text-lg font-bold gradient-text flex items-center gap-2">
                    Browser AI
                    <Sparkles className="w-4 h-4 text-orange-500" />
                  </h1>
                  <p className="text-xs text-gray-500 dark:text-neutral-400 font-medium">
                    {currentSessionId ? (
                      <span className="flex items-center gap-1.5">
                        <span className="w-1.5 h-1.5 rounded-full bg-green-500 animate-pulse"></span>
                        {currentSessionId}
                      </span>
                    ) : (
                      'Control browsers with natural language'
                    )}
                  </p>
                </div>
              </div>
            </div>

            <div className="flex items-center space-x-2">
              <ModelSelector
                selectedModel={selectedModel}
                onModelChange={setSelectedModel}
              />
              <button
                onClick={() => setServerManagerOpen(true)}
                className="p-2.5 hover:bg-orange-50 dark:hover:bg-neutral-700 rounded-xl transition-all duration-200"
                title="Manage MCP Servers"
              >
                <Server className="w-5 h-5 text-orange-600 dark:text-orange-400" />
              </button>
              <button
                onClick={toggleDarkMode}
                className="p-2.5 hover:bg-orange-50 dark:hover:bg-neutral-700 rounded-xl transition-all duration-200"
                title={darkMode ? 'Light mode' : 'Dark mode'}
              >
                {darkMode ? (
                  <Sun className="w-5 h-5 text-orange-400" />
                ) : (
                  <Moon className="w-5 h-5 text-orange-600" />
                )}
              </button>
            </div>
          </div>
        </header>

        {/* Error banner */}
        {error && (
          <div className="flex-shrink-0 bg-red-50 dark:bg-red-900/20 border-b border-red-200 dark:border-red-800/50 px-4 py-3">
            <div className="flex items-center justify-between max-w-4xl mx-auto">
              <div className="flex items-center space-x-3 text-red-700 dark:text-red-300">
                <div className="w-8 h-8 rounded-lg bg-red-100 dark:bg-red-900/30 flex items-center justify-center">
                  <AlertCircle className="w-4 h-4" />
                </div>
                <span className="font-medium">{error}</span>
              </div>
              <button
                onClick={clearError}
                className="p-1.5 hover:bg-red-100 dark:hover:bg-red-900/30 rounded-lg text-red-500 hover:text-red-700 dark:hover:text-red-300 transition-colors"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
          </div>
        )}

        {/* Messages - scrollable area */}
        <MessageList
          messages={messages}
          isTyping={isTyping}
          streamingMessage={streamingMessage}
          currentTool={currentTool}
          onExampleClick={handleExampleClick}
        />

        {/* Input */}
        <InputBar
          onSend={sendMessage}
          isLoading={isLoading}
          prefillText={prefillText}
          onPrefillUsed={handlePrefillUsed}
        />
      </div>

      {/* Server Manager Modal */}
      <ServerManager
        isOpen={serverManagerOpen}
        onClose={() => setServerManagerOpen(false)}
      />
    </div>
  );
};
