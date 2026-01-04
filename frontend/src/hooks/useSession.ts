import { useCallback, useEffect, useState } from 'react';
import { useChatStore } from '../store/chatStore';
import { api } from '../services/api';
import type { Session } from '../types';

export function useSession() {
  const { sessions, setSessions, addSession, currentSessionId, setCurrentSessionId } =
    useChatStore();
  const [loading, setLoading] = useState(false);

  const fetchSessions = useCallback(async () => {
    try {
      setLoading(true);
      const sessionList = await api.getSessions();
      setSessions(sessionList);
    } catch (err) {
      console.error('Failed to fetch sessions:', err);
    } finally {
      setLoading(false);
    }
  }, [setSessions]);

  const createSession = useCallback(async (): Promise<Session> => {
    const session = await api.createSession();
    addSession(session);
    setCurrentSessionId(session.id);
    return session;
  }, [addSession, setCurrentSessionId]);

  const closeSession = useCallback(
    async (sessionId: string) => {
      try {
        await api.closeSession(sessionId);
        await fetchSessions();
        if (currentSessionId === sessionId) {
          setCurrentSessionId(null);
        }
      } catch (err) {
        console.error('Failed to close session:', err);
      }
    },
    [currentSessionId, fetchSessions, setCurrentSessionId]
  );

  // Initial fetch - only run once on mount
  useEffect(() => {
    fetchSessions();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // Periodic refresh every 30 seconds (reduced frequency)
  useEffect(() => {
    const interval = setInterval(() => {
      fetchSessions();
    }, 30000);
    return () => clearInterval(interval);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  return {
    sessions,
    currentSessionId,
    loading,
    fetchSessions,
    createSession,
    closeSession,
    selectSession: setCurrentSessionId,
  };
}
