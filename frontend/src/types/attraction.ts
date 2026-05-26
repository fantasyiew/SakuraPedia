/**
 * Attraction-related type definitions
 * 
 * Corresponds to backend models in src/japan_tourist/models/attraction.py and base.py
 * 
 * @requirements 1.1, 2.1
 */

/**
 * Text in multiple languages with fallback support.
 * Used for names, descriptions, and other translatable content.
 */
export interface MultiLanguageText {
  en?: string;
  zh?: string;
  ja?: string;
}

/**
 * Geographic coordinates (latitude and longitude).
 */
export interface Coordinates {
  lat: number;
  lng: number;
}

/**
 * Geographic location information for an attraction.
 */
export interface Location {
  prefecture: string;
  city: string;
  address?: string;
  coordinates?: Coordinates;
}

/**
 * Seasonal opening hours variation.
 */
export interface SeasonalHours {
  season: 'spring' | 'summer' | 'autumn' | 'winter';
  open: string;
  close: string;
  notes?: MultiLanguageText;
}

/**
 * Opening hours information for an attraction.
 */
export interface OpeningHours {
  open: string;
  close: string;
  notes?: MultiLanguageText;
  seasonal_variations?: SeasonalHours[];
}

/**
 * Admission fee information.
 */
export interface AdmissionFee {
  adult?: number;
  child?: number;
  senior?: number;
  currency: string;
  notes?: MultiLanguageText;
}

/**
 * Access and transportation information.
 */
export interface AccessInfo {
  nearest_station?: string;
  walking_time?: number;
  bus_route?: string;
  parking?: MultiLanguageText;
}

/**
 * Seasonal information and highlights.
 */
export interface SeasonalInfo {
  season: 'spring' | 'summer' | 'autumn' | 'winter';
  highlights: MultiLanguageText;
  best_time?: string;
}

/**
 * Accessibility information for visitors with disabilities.
 */
export interface AccessibilityInfo {
  wheelchair_accessible?: boolean;
  facilities: string[];
  notes?: MultiLanguageText;
}

/**
 * Core document model for tourist attractions.
 * 
 * This model represents a tourist attraction with multi-language support
 * and optional practical information. All optional fields may be undefined
 * if the information is not available in the knowledge base.
 */
export interface AttractionDocument {
  id: string;
  name: MultiLanguageText;
  location: Location;
  description: MultiLanguageText;
  attraction_type: string[];
  opening_hours?: OpeningHours;
  admission_fee?: AdmissionFee;
  access?: AccessInfo;
  highlights: MultiLanguageText[];
  seasonal_info: SeasonalInfo[];
  tips: MultiLanguageText[];
  cultural_context?: MultiLanguageText;
  accessibility?: AccessibilityInfo;
  source: string;
  last_updated: string;
  language?: string;
}
