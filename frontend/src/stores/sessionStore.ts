/**
 * Session store for managing conversation sessions
 * 
 * This store handles session state including the current session,
 * session list, and session operations with localStorage persistence.
 * 
 * @requirements 4.8, 6.3
 */

import { create } from 'zustand';
import { persist, createJSONStorage } from 'zustand/middleware';
import type { Session, SessionSummary } from '../types';

/**
 * Generate a unique session ID.
 */
function generateSessionId(): string {
  return `session-${Date.now()}-${Math.random().toString(36).substring(2, 9)}`;
}

/**
 * Session store state interface.
 */
interface SessionState {
  /** Current active session ID */
  currentSessionId: string | null;
  /** List of all sessions */
  sessions: Session[];
  /** Create a new session */
  createSession: () => string;
  /** Delete a session by ID */
  deleteSession: (sessionId: string) => void;
  /** Select a session as the current session */
  selectSession: (sessionId: string) => void;
  /** Update session last activity timestamp */
  updateSessionActivity: (sessionId: string) => void;
  /** Get session summaries for display */
  getSessionSummaries: () => SessionSummary[];
  /** Get current session */
  getCurrentSession: () => Session | null;
}

/**
 * Session store with localStorage persistence.
 * 
 * Manages conversation sessions including creation, deletion, and selection.
 * State is automatically persisted to localStorage.
 */
export const useSessionStore = create<SessionState>()(
  persist(
    (set, get) => ({
      currentSessionId: null,
      sessions: [],

      createSession: () => {
        const newSession: Session = {
          id: generateSessionId(),
          createdAt: new Date(),
          lastActivity: new Date(),
          messageCount: 0,
        };

        set((state) => ({
          sessions: [newSession, ...state.sessions],
          currentSessionId: newSession.id,
        }));

        return newSession.id;
      },

      deleteSession: (sessionId: string) => {
        set((state) => {
          const newSessions = state.sessions.filter((s) => s.id !== sessionId);
          const newCurrentSessionId =
            state.currentSessionId === sessionId
              ? newSessions.length > 0
                ? (newSessions[0]?.id ?? null)
                : null
              : state.currentSessionId;

          return {
            sessions: newSessions,
            currentSessionId: newCurrentSessionId,
          };
        });
      },

      selectSession: (sessionId: string) => {
        const session = get().sessions.find((s) => s.id === sessionId);
        if (session) {
          set({ currentSessionId: sessionId });
        }
      },

      updateSessionActivity: (sessionId: string) => {
        set((state) => ({
          sessions: state.sessions.map((s) =>
            s.id === sessionId
              ? { ...s, lastActivity: new Date() }
              : s
          ),
        }));
      },

      getSessionSummaries: () => {
        const { sessions } = get();
        return sessions.map((session) => ({
          id: session.id,
          createdAt: session.createdAt,
          lastActivity: session.lastActivity,
          messageCount: session.messageCount,
          preview: '', // Preview will be populated from messages
        }));
      },

      getCurrentSession: () => {
        const { currentSessionId, sessions } = get();
        if (!currentSessionId) return null;
        return sessions.find((s) => s.id === currentSessionId) || null;
      },
    }),
    {
      name: 'japan-tourist-sessions',
      storage: createJSONStorage(() => localStorage),
      partialize: (state) => ({
        currentSessionId: state.currentSessionId,
        sessions: state.sessions,
      }),
    }
  )
);

/**
 * Initialize session on app load.
 * Creates a new session if none exists.
 */
export function initializeSession(): void {
  const state = useSessionStore.getState();
  if (!state.currentSessionId && state.sessions.length === 0) {
    state.createSession();
  } else if (!state.currentSessionId && state.sessions.length > 0) {
    // Restore the most recent session
    const firstSessionId = state.sessions[0]?.id;
    if (firstSessionId) {
      useSessionStore.setState({ currentSessionId: firstSessionId });
    }
  }
}
