/**
 * Zustand stores for the Japan Tourist Attractions Encyclopedia
 * 
 * This module exports all Zustand stores used throughout the application.
 * 
 * @module stores
 */

// Session store for conversation management
export { useSessionStore, initializeSession } from './sessionStore';

// Settings store for user preferences
export { useSettingsStore, initializeSettings } from './settingsStore';
export type { Theme } from './settingsStore';
