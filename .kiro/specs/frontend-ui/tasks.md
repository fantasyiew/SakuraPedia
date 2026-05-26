# Implementation Plan: Frontend UI

## Overview

This implementation plan covers the development of a modern, responsive web application for the Japan Tourist Attractions Encyclopedia system. The frontend provides a chat-based interface for AI interactions, attraction exploration, session management, and multi-language support.

**Technology Stack:** React 18 + TypeScript 5, Vite 5, Tailwind CSS 3, TanStack Query, Zustand, React Router 6, react-i18next, Vitest + Testing Library + fast-check

---

## Tasks

- [-] 1. Project initialization and configuration
  - [x] 1.1 Initialize Vite project with React and TypeScript template
    - Create project using `npm create vite@latest frontend -- --template react-ts`
    - Configure TypeScript strict mode in tsconfig.json
    - Set up path aliases for clean imports
    - _Requirements: 12.1, 12.2_

  - [x] 1.2 Configure Tailwind CSS and design tokens
    - Install Tailwind CSS, PostCSS, and Autoprefixer
    - Create tailwind.config.js with custom colors, fonts, and spacing
    - Set up global styles in src/styles/globals.css
    - _Requirements: 12.1, 12.3, 12.4_

  - [x] 1.3 Set up testing framework
    - Install Vitest, @testing-library/react, @testing-library/jest-dom, jsdom
    - Configure vitest.config.ts with jsdom environment
    - Create test setup file with global mocks
    - Install fast-check for property-based testing
    - _Requirements: 10.1_

  - [x] 1.4 Configure project structure and tooling
    - Create directory structure (components, pages, hooks, services, stores, types, utils, i18n)
    - Set up ESLint and Prettier configuration
    - Configure Vite proxy for API requests
    - _Requirements: 11.1_

- [ ] 2. Core type definitions and interfaces
  - [x] 2.1 Create base type definitions
    - Define MultiLanguageText, Coordinates, Location interfaces in types/attraction.ts
    - Define Message, Citation, AttractionReference interfaces in types/chat.ts
    - Define Session, SessionWithMessages interfaces in types/session.ts
    - Define API request/response types in types/api.ts
    - _Requirements: 1.1, 2.1, 3.1, 4.1_

  - [x] 2.2 Create attraction-related type definitions
    - Define OpeningHours, AdmissionFee, AccessInfo interfaces
    - Define SeasonalInfo, AccessibilityInfo interfaces
    - Define AttractionDocument interface with all fields
    - _Requirements: 2.1, 2.4, 2.5, 2.6, 2.7, 2.8, 2.9, 2.10_

  - [x] 2.3 Create UI state type definitions
    - Define AppState interface for global UI state
    - Define ChatState interface for chat-specific state
    - Define error handling types (ApiError, UserFacingError)
    - _Requirements: 8.1, 8.2, 8.3_

  - [ ]* 2.4 Write property test for API serialization/deserialization
    - **Property 1: API Request-Response Round-Trip**
    - **Validates: Requirements 11.1, 11.6**
    - Test that API client correctly serializes requests and deserializes responses

- [ ] 3. State management setup
  - [-] 3.1 Create Zustand stores
    - Create sessionStore.ts for session management state
    - Create settingsStore.ts for language and theme preferences
    - Implement store persistence with local storage middleware
    - _Requirements: 4.8, 6.3_

  - [ ] 3.2 Implement local storage utilities
    - Create storage.ts with get/set/remove functions
    - Implement session data serialization/deserialization
    - Add error handling for storage quota exceeded
    - _Requirements: 4.8_

  - [ ]* 3.3 Write property test for session state persistence
    - **Property 3: Session State Persistence Round-Trip**
    - **Validates: Requirements 4.8, 6.3**
    - Test that session state is preserved through storage round-trip

- [ ] 4. API client and service layer
  - [ ] 4.1 Create API client with Axios
    - Configure axios instance with base URL and timeout
    - Add request interceptor for session ID header injection
    - Add response interceptor for error handling
    - _Requirements: 11.1, 11.6, 11.7_

  - [ ] 4.2 Implement chat service
    - Create useSendMessage mutation hook
    - Implement query invalidation on message send
    - Add error handling and retry logic
    - _Requirements: 1.2, 1.3, 1.4, 11.1_

  - [ ] 4.3 Implement session service
    - Create useSessionMessages query hook
    - Create useCreateSession mutation hook
    - Implement session listing and deletion hooks
    - _Requirements: 4.1, 4.3, 4.4, 11.2, 11.3_

  - [ ] 4.4 Implement attraction service
    - Create useSearchAttractions query hook
    - Create useAttractionDetail query hook
    - Add debouncing for search queries
    - _Requirements: 5.2, 5.3, 5.7, 11.4, 11.5_

  - [ ] 4.5 Configure React Query provider
    - Set up QueryClient with default options
    - Configure stale time, cache time, and retry settings
    - Add QueryClientProvider to app root
    - _Requirements: 9.2, 9.5_

- [ ] 5. Internationalization setup
  - [ ] 5.1 Configure react-i18next
    - Set up i18n instance with language resources
    - Configure fallback language (English)
    - Add language detection from local storage
    - _Requirements: 6.1, 6.4_

  - [ ] 5.2 Create translation files
    - Create en.json with English translations
    - Create zh.json with Chinese translations
    - Create ja.json with Japanese translations
    - Include translations for chat, session, attraction, search, and error messages
    - _Requirements: 6.2_

  - [ ] 5.3 Implement language fallback utility
    - Create getLocalizedText utility function
    - Implement fallback order: requested → en → zh → ja
    - Handle missing translations gracefully
    - _Requirements: 2.2, 6.5_

  - [ ]* 5.4 Write property test for language fallback consistency
    - **Property 1: Language Fallback Consistency**
    - **Validates: Requirements 2.2, 6.5**
    - Test that getLocalizedText always returns text when at least one language is populated

- [ ] 6. Common UI components
  - [ ] 6.1 Create Header component
    - Display logo/brand identity
    - Include LanguageSelector integration
    - Add responsive layout support
    - _Requirements: 6.6, 12.6_

  - [ ] 6.2 Create LanguageSelector component
    - Provide dropdown for zh/en/ja selection
    - Update i18n on selection change
    - Persist selection to local storage
    - Add keyboard accessibility
    - _Requirements: 6.1, 6.2, 6.6, 10.8_

  - [ ] 6.3 Create LoadingSpinner component
    - Create animated loading indicator
    - Support different sizes
    - Add ARIA labels for accessibility
    - _Requirements: 9.2, 9.3_

  - [ ] 6.4 Create ErrorBoundary component
    - Implement React error boundary
    - Display user-friendly error message
    - Provide retry functionality
    - _Requirements: 8.1, 8.4, 8.5_

  - [ ] 6.5 Create Skeleton component
    - Create skeleton placeholder for loading states
    - Support different shapes (text, card, image)
    - Add pulse animation
    - _Requirements: 9.4_

- [ ] 7. Chat interface components
  - [ ] 7.1 Create ChatInterface container component
    - Orchestrate message display and input
    - Manage loading and error states
    - Coordinate with session store
    - _Requirements: 1.1, 1.3, 1.10_

  - [ ] 7.2 Create MessageList component
    - Display message history with auto-scroll
    - Implement virtual scrolling for performance
    - Handle empty state display
    - _Requirements: 1.2, 1.6_

  - [ ] 7.3 Create MessageBubble component
    - Display user and assistant messages with distinct styles
    - Support markdown rendering
    - Show user/assistant icons
    - Display timestamp
    - _Requirements: 1.4, 1.5, 1.7, 1.8, 12.7_

  - [ ] 7.4 Create MessageInput component
    - Provide text input with placeholder
    - Implement Enter to send, Shift+Enter for newline
    - Disable input while loading
    - Add character count display
    - _Requirements: 1.1, 1.9, 1.10_

  - [ ] 7.5 Create TypingIndicator component
    - Display animated typing dots
    - Show "AI is thinking" text
    - Add ARIA live region for screen readers
    - _Requirements: 1.3, 9.3, 10.7_

  - [ ] 7.6 Implement chat hooks
    - Create useChat hook for message management
    - Implement message submission logic
    - Handle API response and error states
    - _Requirements: 1.2, 1.3, 1.4_

  - [ ]* 7.7 Write property test for message order invariant
    - **Property 4: Message Order Invariant**
    - **Validates: Requirements 1.2, 1.6**
    - Test that messages are always displayed in chronological order

  - [ ]* 7.8 Write unit tests for ChatInterface
    - Test message submission and display
    - Test loading state handling
    - Test error state handling
    - _Requirements: 1.2, 1.3, 1.4, 8.2_

- [ ] 8. Citation display components
  - [ ] 8.1 Create CitationDisplay component
    - List all citations from AI response
    - Display numbered references
    - Show source document names
    - _Requirements: 3.2, 3.5, 3.6_

  - [ ] 8.2 Create CitationTooltip component
    - Show tooltip on citation marker hover
    - Display source document name
    - Handle touch devices
    - _Requirements: 3.3_

  - [ ] 8.3 Implement citation marker rendering
    - Parse response text for citation markers
    - Replace markers with interactive elements
    - Link markers to citation list
    - _Requirements: 3.1, 3.5_

  - [ ]* 8.4 Write property test for citation marker correspondence
    - **Property 2: Citation Marker Correspondence**
    - **Validates: Requirements 3.2, 3.5**
    - Test one-to-one correspondence between markers and citations

- [ ] 9. Attraction card components
  - [ ] 9.1 Create AttractionCard component
    - Display attraction name with language fallback
    - Show location (prefecture, city, address)
    - Display opening hours when available
    - Show admission fees when available
    - _Requirements: 2.1, 2.2, 2.3, 2.4, 2.5_

  - [ ] 9.2 Implement AttractionCard expansion
    - Add expand/collapse functionality
    - Display full details on expansion
    - Show access information
    - Display highlights list
    - _Requirements: 2.6, 2.7, 2.12_

  - [ ] 9.3 Add seasonal and accessibility info
    - Display seasonal highlights
    - Show accessibility information
    - Display cultural context
    - Show "Information not available" for missing fields
    - _Requirements: 2.8, 2.9, 2.10, 2.11_

  - [ ] 9.4 Create AttractionList component
    - Display multiple attraction cards
    - Handle loading and empty states
    - Implement responsive grid layout
    - _Requirements: 5.3, 5.4_

  - [ ]* 9.5 Write property test for attraction card data completeness
    - **Property 9: Attraction Card Data Completeness**
    - **Validates: Requirements 2.1, 2.2, 2.3**
    - Test that all non-null fields are displayed

- [ ] 10. Session management components
  - [ ] 10.1 Create SessionSidebar component
    - Display list of recent sessions
    - Show active session indicator
    - Support responsive collapse on mobile
    - _Requirements: 4.2, 7.2, 7.4_

  - [ ] 10.2 Create SessionItem component
    - Display session preview (first message or date)
    - Show creation/last activity time
    - Add delete button with confirmation
    - _Requirements: 4.5, 4.6_

  - [ ] 10.3 Create SessionList component
    - Render list of SessionItem components
    - Handle empty state
    - Implement scroll for long lists
    - _Requirements: 4.2_

  - [ ] 10.4 Implement session management hooks
    - Create useSession hook for session operations
    - Implement session creation, selection, deletion
    - Handle session persistence
    - _Requirements: 4.1, 4.3, 4.4, 4.6, 4.7_

  - [ ] 10.5 Implement session auto-creation and restoration
    - Auto-create session on app load if none exists
    - Restore most recent session on app load
    - Handle session not found scenarios
    - _Requirements: 4.1, 4.9, 8.6_

- [ ] 11. Search components
  - [ ] 11.1 Create SearchBar component
    - Provide search input with placeholder
    - Implement debounced search
    - Show loading indicator during search
    - _Requirements: 5.1, 5.2, 5.7_

  - [ ] 11.2 Create SearchResults component
    - Display list of matching attractions
    - Show "No results found" message
    - Handle result click to show details
    - _Requirements: 5.3, 5.4, 5.5, 5.6_

  - [ ] 11.3 Implement search hooks
    - Create useSearch hook with debouncing
    - Handle search API integration
    - Manage search state
    - _Requirements: 5.2, 5.8_

  - [ ]* 11.4 Write property test for search query idempotence
    - **Property 10: Search Query Idempotence**
    - **Validates: Requirements 5.2, 5.3**
    - Test that identical queries produce identical results

- [ ] 12. Page components and routing
  - [ ] 12.1 Create ChatPage component
    - Integrate ChatInterface, SessionSidebar
    - Handle responsive layout
    - Manage page-level state
    - _Requirements: 1.1, 4.2, 7.1_

  - [ ] 12.2 Create SearchPage component
    - Integrate SearchBar, SearchResults, AttractionList
    - Handle search state management
    - Implement responsive layout
    - _Requirements: 5.1, 5.3_

  - [ ] 12.3 Configure React Router
    - Set up BrowserRouter
    - Define routes for / and /search
    - Implement navigation between pages
    - _Requirements: 1.1, 5.1_

  - [ ] 12.4 Create App component
    - Set up root component with providers
    - Integrate QueryClientProvider, i18n, Router
    - Add ErrorBoundary at app level
    - _Requirements: 8.1, 8.4_

- [ ] 13. Error handling and user feedback
  - [ ] 13.1 Implement error handling utilities
    - Create handleApiError function
    - Map HTTP errors to user-friendly messages
    - Determine retryability of errors
    - _Requirements: 8.1, 8.2, 8.3, 8.4_

  - [ ] 13.2 Create Toast notification system
    - Implement toast context and provider
    - Create useToast hook
    - Support error, warning, info, success types
    - _Requirements: 8.1, 8.8_

  - [ ] 13.3 Implement network status detection
    - Detect online/offline status
    - Display notification banner on disconnect
    - Auto-retry when connection restored
    - _Requirements: 8.8_

  - [ ] 13.4 Add error display components
    - Create ErrorDisplay component with retry button
    - Create NetworkError component
    - Create SessionError component
    - _Requirements: 8.1, 8.4, 8.5_

  - [ ]* 13.5 Write property test for error message display
    - **Property 7: Error Message Display**
    - **Validates: Requirements 8.1, 8.2, 8.3**
    - Test that all error conditions produce user-visible feedback

- [ ] 14. Responsive design implementation
  - [ ] 14.1 Implement responsive layout
    - Create mobile-first base styles
    - Add tablet breakpoint styles (768px)
    - Add desktop breakpoint styles (1024px)
    - _Requirements: 7.1, 7.2, 7.3, 7.4_

  - [ ] 14.2 Implement responsive chat input
    - Keep input visible on mobile with virtual keyboard
    - Adjust layout for keyboard appearance
    - Ensure input accessibility on all devices
    - _Requirements: 7.5, 7.6_

  - [ ] 14.3 Implement responsive attraction cards
    - Adapt card width to screen size
    - Stack details on mobile
    - Show expanded view on larger screens
    - _Requirements: 7.7_

  - [ ]* 14.4 Write property test for responsive layout correctness
    - **Property 5: Responsive Layout Consistency**
    - **Validates: Requirements 7.1, 7.5, 7.7**
    - Test layout renders correctly at any viewport width

- [ ] 15. Accessibility implementation
  - [ ] 15.1 Add ARIA labels and roles
    - Add aria-label to all interactive elements
    - Implement proper role attributes
    - Add aria-live regions for dynamic content
    - _Requirements: 10.2, 10.5_

  - [ ] 15.2 Implement keyboard navigation
    - Ensure all elements are focusable
    - Implement logical tab order
    - Add visible focus indicators
    - _Requirements: 10.1, 10.3, 10.6_

  - [ ] 15.3 Implement screen reader support
    - Announce new messages
    - Provide status updates
    - Handle focus management
    - _Requirements: 10.5, 10.7_

  - [ ] 15.4 Ensure color contrast compliance
    - Verify 4.5:1 contrast ratio for text
    - Adjust colors as needed
    - Test with accessibility tools
    - _Requirements: 10.4_

  - [ ]* 15.5 Write property test for keyboard navigation completeness
    - **Property 6: Keyboard Navigation Completeness**
    - **Validates: Requirements 10.1**
    - Test that all interactive elements are keyboard accessible

  - [ ]* 15.6 Write accessibility tests
    - Test with jest-axe for WCAG compliance
    - Test keyboard navigation flows
    - Test screen reader announcements
    - _Requirements: 10.1, 10.2, 10.3, 10.4_

- [ ] 16. Checkpoint - Core functionality complete
  - Ensure all tests pass, ask the user if questions arise.

- [ ] 17. Performance optimization
  - [ ] 17.1 Implement code splitting
    - Add route-based code splitting
    - Lazy load heavy components (markdown renderer)
    - Configure chunk splitting in Vite
    - _Requirements: 9.1, 9.5_

  - [ ] 17.2 Implement lazy loading
    - Add lazy loading for images
    - Lazy load session history on sidebar open
    - Implement suspense boundaries
    - _Requirements: 9.5_

  - [ ] 17.3 Add memoization
    - Memoize message list items
    - Memoize attraction cards
    - Optimize re-renders with useMemo/useCallback
    - _Requirements: 9.5, 9.6_

  - [ ] 17.4 Optimize bundle size
    - Analyze bundle with rollup-plugin-visualizer
    - Remove unused dependencies
    - Configure tree shaking
    - _Requirements: 9.1, 9.5_

- [ ] 18. Final integration and polish
  - [ ] 18.1 Integrate all components
    - Wire all components together
    - Test complete user flows
    - Fix integration issues
    - _Requirements: 1.1, 2.1, 3.1, 4.1, 5.1, 6.1_

  - [ ] 18.2 Add final styling and animations
    - Implement smooth transitions
    - Add hover and focus effects
    - Ensure consistent visual design
    - _Requirements: 12.1, 12.3, 12.4, 12.5, 12.8_

  - [ ] 18.3 Write integration tests
    - Test full chat flow
    - Test session management flow
    - Test search flow
    - _Requirements: 1.1, 4.1, 5.1_

- [ ] 19. Final checkpoint - All features complete
  - Ensure all tests pass, ask the user if questions arise.

---

## Notes

- Tasks marked with `*` are optional and can be skipped for faster MVP
- Each task references specific requirements for traceability
- Checkpoints ensure incremental validation
- Property tests validate universal correctness properties
- Unit tests validate specific examples and edge cases
- The design uses TypeScript, so all code examples should use TypeScript syntax
