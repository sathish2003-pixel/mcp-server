import { useCallback, useEffect, useRef, useState } from 'react';
import { useChatStore } from '../store/chatStore';
import { api } from '../services/api';
import { createWebSocketService } from '../services/websocket';
import type { WebSocketService } from '../services/websocket';
import type { Message, Session, WSEvent } from '../types';

export function useChat() {
  const {
    messages,
    currentSessionId,
    isLoading,
    isTyping,
    error,
    addMessage,
    setMessages,
    clearMessages,
    addSession,
    setCurrentSessionId,
    setIsLoading,
    setIsTyping,
    setError,
    updateStreamingMessage,
    setStreamingMessage,
    setCurrentTool,
    selectedModel,
  } = useChatStore();

  const wsRef = useRef<WebSocketService | null>(null);
  const [wsConnected, setWsConnected] = useState(false);

  // Initialize WebSocket connection
  useEffect(() => {
    const wsUrl = api.getWebSocketUrl();
    wsRef.current = createWebSocketService(wsUrl);

    wsRef.current.connect()
      .then(() => setWsConnected(true))
      .catch((err) => {
        console.error('Failed to connect WebSocket:', err);
        setWsConnected(false);
      });

    // Setup event handlers
    const unsubscribers: (() => void)[] = [];

    unsubscribers.push(
      wsRef.current.on('typing_indicator', (event: WSEvent) => {
        setIsTyping(event.active as boolean);
      })
    );

    unsubscribers.push(
      wsRef.current.on('message_received', (event: WSEvent) => {
        setCurrentSessionId(event.session_id as string);
      })
    );

    unsubscribers.push(
      wsRef.current.on('message', (event: WSEvent) => {
        const message = event.message as Message;
        addMessage(message);
        setIsLoading(false);
      })
    );

    unsubscribers.push(
      wsRef.current.on('error', (event: WSEvent) => {
        setError(event.content as string);
        setIsLoading(false);
        setIsTyping(false);
      })
    );

    unsubscribers.push(
      wsRef.current.on('done', () => {
        setIsLoading(false);
        setIsTyping(false);
      })
    );

    unsubscribers.push(
      wsRef.current.on('session_created', (event: WSEvent) => {
        setCurrentSessionId(event.session_id as string);
      })
    );

    return () => {
      unsubscribers.forEach((unsub) => unsub());
      wsRef.current?.disconnect();
    };
  }, [addMessage, setCurrentSessionId, setError, setIsLoading, setIsTyping]);

  // Send message via REST API with streaming
  const sendMessageViaAPI = useCallback(
    async (content: string, sessionId: string | null) => {
      setIsTyping(true);
      setStreamingMessage(null); // Clear previous streaming message

      try {
        let responseSessionId = sessionId;

        for await (const chunk of api.sendMessageStream({
          message: content,
          session_id: sessionId || undefined,
          model: selectedModel,
        })) {
          if (chunk.type === 'message_received') {
            responseSessionId = chunk.session_id || responseSessionId;
            if (responseSessionId) {
              setCurrentSessionId(responseSessionId);
            }
          } else if (chunk.type === 'text') {
            // Update streaming message in real-time
            updateStreamingMessage(chunk.content || '');
          } else if (chunk.type === 'status') {
            // Guided agent status updates (e.g., "🧠 Analyzing your request...")
            updateStreamingMessage(chunk.content || '');
          } else if (chunk.type === 'plan') {
            // Guided agent plan creation (e.g., "📝 Created 9-step plan to: ...")
            updateStreamingMessage(chunk.content || '');
          } else if (chunk.type === 'step_start') {
            // Guided agent step started
            updateStreamingMessage(`\n\n🔄 Step ${chunk.step}/${chunk.total}: ${chunk.action}...`);
          } else if (chunk.type === 'step_complete') {
            // Guided agent step completed
            const status = chunk.success ? '✅ Success' : '❌ Failed';
            updateStreamingMessage(`\n${status}: ${chunk.message || 'Step completed'}`);
          } else if (chunk.type === 'step_retry') {
            // Guided agent step retry
            updateStreamingMessage(`\n⚠️ Retrying step ${chunk.step} (attempt ${chunk.retry})...`);
          } else if (chunk.type === 'task_failed') {
            // Guided agent task failed
            setStreamingMessage(null);
            setCurrentTool(null);
            setError(`Task failed: ${chunk.reason} (${chunk.partial_completion || 'No progress'})`);
          } else if (chunk.type === 'tool_start') {
            // Show tool execution
            setCurrentTool({
              name: chunk.tool_name || '',
              params: chunk.parameters || {},
            });
          } else if (chunk.type === 'tool_result') {
            // Clear tool display after execution
            setCurrentTool(null);
          } else if (chunk.type === 'message' && chunk.message) {
            // Final message - clear streaming and add to messages
            setStreamingMessage(null);
            setCurrentTool(null);
            addMessage(chunk.message as Message);
          } else if (chunk.type === 'error') {
            setStreamingMessage(null);
            setCurrentTool(null);
            setError(chunk.content || 'An error occurred');
          } else if (chunk.type === 'done') {
            // Done processing
            setStreamingMessage(null);
            setCurrentTool(null);
          }
        }
      } catch (err) {
        // Don't fallback if we already received some chunks (guided execution in progress)
        // Only fallback if streaming completely failed to start
        console.error('Streaming error:', err);
        setError(err instanceof Error ? err.message : 'Failed to send message');
      } finally {
        setIsLoading(false);
        setIsTyping(false);
        setStreamingMessage(null);
        setCurrentTool(null);
      }
    },
    [selectedModel, addMessage, setCurrentSessionId, setError, setIsLoading, setIsTyping, updateStreamingMessage, setStreamingMessage, setCurrentTool]
  );

  const sendMessage = useCallback(
    async (content: string) => {
      if (!content.trim() || isLoading) return;

      setIsLoading(true);
      setError(null);

      // Add user message immediately
      const userMessage: Message = {
        id: crypto.randomUUID(),
        role: 'user',
        content,
        timestamp: new Date().toISOString(),
      };
      addMessage(userMessage);

      // Always use REST API for reliability
      await sendMessageViaAPI(content, currentSessionId);
    },
    [currentSessionId, isLoading, addMessage, setError, setIsLoading, sendMessageViaAPI]
  );

  const createNewSession = useCallback(async (): Promise<Session | null> => {
    try {
      const session = await api.createSession();
      addSession(session);
      setCurrentSessionId(session.id);
      clearMessages();
      return session;
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to create session');
      return null;
    }
  }, [addSession, clearMessages, setCurrentSessionId, setError]);

  // Track which session is being loaded to prevent duplicate API calls
  const loadingSessionIdRef = useRef<string | null>(null);

  const loadSession = useCallback(
    async (sessionId: string) => {
      // Prevent duplicate loads for the same session
      if (loadingSessionIdRef.current === sessionId) {
        return;
      }

      try {
        loadingSessionIdRef.current = sessionId;
        setIsLoading(true);
        const history = await api.getChatHistory(sessionId);
        setMessages(history);
        // Don't call setCurrentSessionId here - it's already set by selectSession in ChatInterface
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Failed to load session');
      } finally {
        setIsLoading(false);
        loadingSessionIdRef.current = null;
      }
    },
    [setError, setIsLoading, setMessages]
  );

  const clearHistory = useCallback(async () => {
    if (!currentSessionId) return;

    try {
      await api.clearChatHistory(currentSessionId);
      clearMessages();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to clear history');
    }
  }, [currentSessionId, clearMessages, setError]);

  return {
    messages,
    currentSessionId,
    isLoading,
    isTyping,
    error,
    wsConnected,
    sendMessage,
    createNewSession,
    loadSession,
    clearHistory,
    clearError: () => setError(null),
  };
}
