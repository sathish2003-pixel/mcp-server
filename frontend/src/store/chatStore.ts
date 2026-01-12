import { create } from 'zustand';
import type { Message, Session } from '../types';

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

// Get initial dark mode from localStorage or system preference
const getInitialDarkMode = (): boolean => {
  const stored = localStorage.getItem('darkMode');
  if (stored !== null) {
    return stored === 'true';
  }
  return window.matchMedia('(prefers-color-scheme: dark)').matches;
};

// Get initial model from localStorage or default to Sonnet 4
const getInitialModel = (): AIModel => {
  const stored = localStorage.getItem('aiModel');
  const validModels = [
    'claude-sonnet-4-20250514', 'claude-opus-4-20250514',
    'gpt-4o', 'gpt-4o-mini', 'gpt-4-turbo', 'gpt-3.5-turbo',
    'gemini-2.0-flash-exp', 'gemini-1.5-pro', 'gemini-1.5-flash'
  ];
  if (stored && validModels.includes(stored)) {
    return stored as AIModel;
  }
  return 'claude-sonnet-4-20250514';
};

// Apply dark mode class immediately on load
const initialDarkMode = getInitialDarkMode();
if (initialDarkMode) {
  document.documentElement.classList.add('dark');
} else {
  document.documentElement.classList.remove('dark');
}

interface ChatState {
  messages: Message[];
  sessions: Session[];
  currentSessionId: string | null;
  isLoading: boolean;
  isTyping: boolean;
  error: string | null;
  darkMode: boolean;
  sidebarOpen: boolean;
  streamingMessage: Message | null;
  currentTool: { name: string; params: Record<string, any> } | null;
  selectedModel: AIModel;

  // Actions
  addMessage: (message: Message) => void;
  setMessages: (messages: Message[]) => void;
  clearMessages: () => void;
  setSessions: (sessions: Session[]) => void;
  addSession: (session: Session) => void;
  setCurrentSessionId: (id: string | null) => void;
  setIsLoading: (loading: boolean) => void;
  setIsTyping: (typing: boolean) => void;
  setError: (error: string | null) => void;
  toggleDarkMode: () => void;
  toggleSidebar: () => void;
  setStreamingMessage: (message: Message | null) => void;
  updateStreamingMessage: (content: string) => void;
  setCurrentTool: (tool: { name: string; params: Record<string, any> } | null) => void;
  setSelectedModel: (model: AIModel) => void;
}

export const useChatStore = create<ChatState>((set) => ({
  messages: [],
  sessions: [],
  currentSessionId: null,
  isLoading: false,
  isTyping: false,
  error: null,
  darkMode: initialDarkMode,
  sidebarOpen: true,
  streamingMessage: null,
  currentTool: null,
  selectedModel: getInitialModel(),

  addMessage: (message) =>
    set((state) => ({ messages: [...state.messages, message] })),

  setMessages: (messages) => set({ messages }),

  clearMessages: () => set({ messages: [] }),

  setSessions: (sessions) => set({ sessions }),

  addSession: (session) =>
    set((state) => ({ sessions: [session, ...state.sessions] })),

  setCurrentSessionId: (id) => set({ currentSessionId: id }),

  setIsLoading: (isLoading) => set({ isLoading }),

  setIsTyping: (isTyping) => set({ isTyping }),

  setError: (error) => set({ error }),

  setStreamingMessage: (message) => set({ streamingMessage: message }),

  updateStreamingMessage: (content) =>
    set((state) => {
      if (!state.streamingMessage) {
        const newMessage: Message = {
          id: 'streaming-' + Date.now(),
          role: 'assistant',
          content,
          timestamp: new Date().toISOString(),
        };
        return { streamingMessage: newMessage };
      }
      return {
        streamingMessage: {
          ...state.streamingMessage,
          content: state.streamingMessage.content + content,
        },
      };
    }),

  setCurrentTool: (tool) => set({ currentTool: tool }),

  toggleDarkMode: () =>
    set((state) => {
      const newDarkMode = !state.darkMode;
      // Persist to localStorage
      localStorage.setItem('darkMode', String(newDarkMode));
      // Apply class to document
      if (newDarkMode) {
        document.documentElement.classList.add('dark');
      } else {
        document.documentElement.classList.remove('dark');
      }
      return { darkMode: newDarkMode };
    }),

  toggleSidebar: () => set((state) => ({ sidebarOpen: !state.sidebarOpen })),

  setSelectedModel: (model) => {
    // Persist to localStorage
    localStorage.setItem('aiModel', model);
    set({ selectedModel: model });
  },
}));
