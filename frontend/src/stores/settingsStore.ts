/**
 * Settings store for managing user preferences
 * 
 * This store handles language and theme preferences with localStorage persistence.
 * 
 * @requirements 4.8, 6.3
 */

import { create } from 'zustand';
import { persist, createJSONStorage } from 'zustand/middleware';
import type { Language } from '../types';

/**
 * Theme type for the application.
 */
export type Theme = 'light' | 'dark';

/**
 * Settings store state interface.
 */
interface SettingsState {
  /** Current language preference */
  language: Language;
  /** Current theme preference */
  theme: Theme;
  /** Sidebar open state */
  sidebarOpen: boolean;
  /** Set language preference */
  setLanguage: (language: Language) => void;
  /** Set theme preference */
  setTheme: (theme: Theme) => void;
  /** Toggle sidebar open state */
  toggleSidebar: () => void;
  /** Set sidebar open state */
  setSidebarOpen: (open: boolean) => void;
}

/**
 * Settings store with localStorage persistence.
 * 
 * Manages user preferences including language and theme.
 * State is automatically persisted to localStorage.
 */
export const useSettingsStore = create<SettingsState>()(
  persist(
    (set) => ({
      language: 'en',
      theme: 'light',
      sidebarOpen: true,

      setLanguage: (language: Language) => {
        set({ language });
      },

      setTheme: (theme: Theme) => {
        set({ theme });
        // Apply theme to document
        if (theme === 'dark') {
          document.documentElement.classList.add('dark');
        } else {
          document.documentElement.classList.remove('dark');
        }
      },

      toggleSidebar: () => {
        set((state) => ({ sidebarOpen: !state.sidebarOpen }));
      },

      setSidebarOpen: (open: boolean) => {
        set({ sidebarOpen: open });
      },
    }),
    {
      name: 'japan-tourist-settings',
      storage: createJSONStorage(() => localStorage),
      partialize: (state) => ({
        language: state.language,
        theme: state.theme,
      }),
    }
  )
);

/**
 * Initialize settings on app load.
 * Applies the stored theme to the document.
 */
export function initializeSettings(): void {
  const { theme } = useSettingsStore.getState();
  if (theme === 'dark') {
    document.documentElement.classList.add('dark');
  } else {
    document.documentElement.classList.remove('dark');
  }
}
