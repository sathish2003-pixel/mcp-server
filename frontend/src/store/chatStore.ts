import { create } from 'zustand';
import type { Message, Session } from '../types';

// Get initial dark mode from localStorage or system preference
const getInitialDarkMode = (): boolean => {
  const stored = localStorage.getItem('darkMode');
  if (stored !== null) {
    return stored === 'true';
  }
  return window.matchMedia('(prefers-color-scheme: dark)').matches;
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
}));
