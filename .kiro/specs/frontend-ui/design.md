# Design Document: Frontend UI

## Overview

The Frontend UI is a modern, responsive web application for the Japan Tourist Attractions Encyclopedia system. It provides an intuitive chat-based interface for users to interact with the AI assistant, explore tourist attractions, manage conversation sessions, and view detailed information with proper source citations.

### Design Goals

1. **User-Centric Experience**: Intuitive, clean, and modern interface that prioritizes ease of use
2. **Responsive Design**: Seamless experience across desktop, tablet, and mobile devices
3. **Accessibility**: WCAG 2.1 AA compliant for users with assistive technologies
4. **Performance**: Fast initial load and smooth interactions
5. **Internationalization**: Full support for Chinese, English, and Japanese

### Key Design Decisions

| Decision | Rationale |
|----------|-----------|
| React with TypeScript | Type safety, large ecosystem, excellent tooling |
| Tailwind CSS | Rapid styling, consistent design system, small bundle size |
| React Query | Powerful data fetching, caching, and state management |
| Vite | Fast development server, optimized production builds |
| Local Storage | Session persistence without backend dependencies |

---

## Architecture

### High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        Frontend Application                      │
├─────────────────────────────────────────────────────────────────┤
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────────┐  │
│  │   Pages     │  │  Components │  │     State Management    │  │
│  │             │  │             │  │                         │  │
│  │ - ChatPage  │  │ - Chat      │  │ - React Query (Server)  │  │
│  │ - SearchPage│  │ - Attraction│  │ - Zustand (Client)      │  │
│  │             │  │ - Session   │  │ - Local Storage         │  │
│  └─────────────┘  └─────────────┘  └─────────────────────────┘  │
│                                                                  │
│  ┌─────────────────────────────────────────────────────────────┐│
│  │                     API Client Layer                        ││
│  │  - HTTP Request/Response Handling                           ││
│  │  - Error Handling & Retry Logic                             ││
│  │  - Request Caching                                          ││
│  └─────────────────────────────────────────────────────────────┘│
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                        Backend API                               │
│  /api/v1/query          - Natural language queries              │
│  /api/v1/sessions       - Session management                    │
│  /api/v1/attractions    - Attraction data                       │
│  /api/v1/evaluation     - RAG evaluation                        │
└─────────────────────────────────────────────────────────────────┘
```

### Technology Stack

| Layer | Technology | Version | Purpose |
|-------|------------|---------|---------|
| Framework | React | 18.x | UI component library |
| Language | TypeScript | 5.x | Type safety |
| Build Tool | Vite | 5.x | Development & bundling |
| Styling | Tailwind CSS | 3.x | Utility-first CSS |
| State (Server) | TanStack Query | 5.x | Server state management |
| State (Client) | Zustand | 4.x | Client state management |
| Routing | React Router | 6.x | Client-side routing |
| HTTP Client | Axios | 1.x | API requests |
| Markdown | react-markdown | 9.x | Markdown rendering |
| Icons | Lucide React | Latest | Icon library |
| i18n | react-i18next | 14.x | Internationalization |
| Testing | Vitest + Testing Library | Latest | Unit & integration tests |

### Project Structure

```
frontend/
├── public/
│   ├── favicon.ico
│   └── locales/
│       ├── en.json
│       ├── zh.json
│       └── ja.json
├── src/
│   ├── components/
│   │   ├── chat/
│   │   │   ├── ChatInterface.tsx
│   │   │   ├── MessageList.tsx
│   │   │   ├── MessageInput.tsx
│   │   │   ├── MessageBubble.tsx
│   │   │   └── TypingIndicator.tsx
│   │   ├── attraction/
│   │   │   ├── AttractionCard.tsx
│   │   │   ├── AttractionDetail.tsx
│   │   │   └── AttractionList.tsx
│   │   ├── session/
│   │   │   ├── SessionList.tsx
│   │   │   ├── SessionItem.tsx
│   │   │   └── SessionSidebar.tsx
│   │   ├── search/
│   │   │   ├── SearchBar.tsx
│   │   │   └── SearchResults.tsx
│   │   ├── citation/
│   │   │   ├── CitationDisplay.tsx
│   │   │   └── CitationTooltip.tsx
│   │   └── common/
│   │       ├── Header.tsx
│   │       ├── LanguageSelector.tsx
│   │       ├── LoadingSpinner.tsx
│   │       ├── ErrorBoundary.tsx
│   │       └── Skeleton.tsx
│   ├── pages/
│   │   ├── ChatPage.tsx
│   │   └── SearchPage.tsx
│   ├── hooks/
│   │   ├── useChat.ts
│   │   ├── useSession.ts
│   │   ├── useSearch.ts
│   │   └── useLocalStorage.ts
│   ├── services/
│   │   ├── apiClient.ts
│   │   ├── chatService.ts
│   │   ├── sessionService.ts
│   │   └── attractionService.ts
│   ├── stores/
│   │   ├── sessionStore.ts
│   │   └── settingsStore.ts
│   ├── types/
│   │   ├── attraction.ts
│   │   ├── chat.ts
│   │   ├── session.ts
│   │   └── api.ts
│   ├── utils/
│   │   ├── formatters.ts
│   │   ├── validators.ts
│   │   └── storage.ts
│   ├── i18n/
│   │   └── config.ts
│   ├── styles/
│   │   └── globals.css
│   ├── App.tsx
│   └── main.tsx
├── index.html
├── tailwind.config.js
├── vite.config.ts
├── tsconfig.json
└── package.json
```

---

## Components and Interfaces

### Core Components

#### 1. ChatInterface

The main chat container component that orchestrates the conversation UI.

```typescript
interface ChatInterfaceProps {
  sessionId: string;
  onSessionChange?: (sessionId: string) => void;
}

interface ChatInterfaceState {
  messages: Message[];
  isLoading: boolean;
  error: Error | null;
}
```

**Responsibilities:**
- Display message history
- Handle message submission
- Manage loading states
- Coordinate with session store

#### 2. MessageBubble

Individual message display component with support for markdown and citations.

```typescript
interface MessageBubbleProps {
  message: Message;
  language: 'zh' | 'en' | 'ja';
  onAttractionClick?: (attractionId: string) => void;
}

interface Message {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  timestamp: Date;
  citations?: Citation[];
  attractions?: AttractionReference[];
}
```

#### 3. AttractionCard

Card component for displaying attraction information.

```typescript
interface AttractionCardProps {
  attraction: AttractionDocument;
  language: 'zh' | 'en' | 'ja';
  expanded?: boolean;
  onExpand?: () => void;
  onCollapse?: () => void;
}

interface AttractionDocument {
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
  accessibility?: AccessibilityInfo;
  cultural_context?: MultiLanguageText;
}
```

#### 4. SessionSidebar

Sidebar component for session management.

```typescript
interface SessionSidebarProps {
  sessions: SessionSummary[];
  activeSessionId: string | null;
  onSessionSelect: (sessionId: string) => void;
  onSessionCreate: () => void;
  onSessionDelete: (sessionId: string) => void;
}

interface SessionSummary {
  id: string;
  createdAt: Date;
  lastActivity: Date;
  messageCount: number;
  preview?: string;
}
```

#### 5. SearchBar

Search input component with autocomplete suggestions.

```typescript
interface SearchBarProps {
  placeholder?: string;
  onSearch: (query: string) => void;
  onClear?: () => void;
  isLoading?: boolean;
}

interface SearchResults {
  attractions: AttractionDocument[];
  total: number;
  query: string;
}
```

#### 6. CitationDisplay

Component for displaying source citations.

```typescript
interface CitationDisplayProps {
  citations: Citation[];
  onCitationHover?: (citation: Citation) => void;
}

interface Citation {
  id: string;
  documentName: string;
  sourceUrl?: string;
}
```

#### 7. LanguageSelector

Language switching component.

```typescript
interface LanguageSelectorProps {
  currentLanguage: 'zh' | 'en' | 'ja';
  onLanguageChange: (language: 'zh' | 'en' | 'ja') => void;
}
```

### Component Hierarchy

```
App
├── Header
│   ├── Logo
│   ├── LanguageSelector
│   └── SearchBar
├── SessionSidebar
│   ├── NewSessionButton
│   └── SessionList
│       └── SessionItem[]
└── ChatPage
    ├── ChatInterface
    │   ├── MessageList
    │   │   └── MessageBubble[]
    │   │       ├── MarkdownContent
    │   │       ├── AttractionCard[]
    │   │       └── CitationDisplay
    │   ├── TypingIndicator
    │   └── MessageInput
    └── ErrorBoundary
```

---

## Data Models

### TypeScript Interfaces

```typescript
// ============ Base Types ============

interface MultiLanguageText {
  en?: string;
  zh?: string;
  ja?: string;
}

interface Coordinates {
  lat: number;
  lng: number;
}

interface Location {
  prefecture: string;
  city: string;
  address?: string;
  coordinates?: Coordinates;
}

// ============ Attraction Types ============

interface OpeningHours {
  open: string;
  close: string;
  notes?: MultiLanguageText;
  seasonal_variations?: SeasonalHours[];
}

interface AdmissionFee {
  adult?: number;
  child?: number;
  senior?: number;
  currency: string;
  notes?: MultiLanguageText;
}

interface AccessInfo {
  nearest_station?: string;
  walking_time?: number;
  bus_route?: string;
  parking?: MultiLanguageText;
}

interface SeasonalInfo {
  season: 'spring' | 'summer' | 'autumn' | 'winter';
  highlights: MultiLanguageText;
  best_time?: string;
}

interface AccessibilityInfo {
  wheelchair_accessible?: boolean;
  facilities: string[];
  notes?: MultiLanguageText;
}

interface AttractionDocument {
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
}

// ============ Chat Types ============

interface Message {
  id: string;
  sessionId: string;
  role: 'user' | 'assistant';
  content: string;
  timestamp: Date;
  citations?: Citation[];
  attractions?: AttractionReference[];
  metadata?: Record<string, unknown>;
}

interface Citation {
  id: string;
  documentName: string;
  sourceUrl?: string;
}

interface AttractionReference {
  id: string;
  name: MultiLanguageText;
  location: Location;
}

// ============ Session Types ============

interface Session {
  id: string;
  createdAt: Date;
  lastActivity: Date;
  messageCount: number;
  languagePreference?: 'zh' | 'en' | 'ja';
}

interface SessionWithMessages extends Session {
  messages: Message[];
}

// ============ API Types ============

interface QueryRequest {
  query: string;
  session_id: string;
  language?: 'zh' | 'en' | 'ja';
}

interface QueryResponse {
  response: string;
  citations: Citation[];
  attractions: AttractionReference[];
  session_id: string;
}

interface SearchRequest {
  query: string;
  filters?: {
    location?: string[];
    type?: string[];
  };
  limit?: number;
}

interface SearchResponse {
  results: AttractionDocument[];
  total: number;
}

// ============ UI State Types ============

interface AppState {
  currentSessionId: string | null;
  language: 'zh' | 'en' | 'ja';
  sidebarOpen: boolean;
  theme: 'light' | 'dark';
}

interface ChatState {
  messages: Message[];
  isLoading: boolean;
  error: string | null;
}
```

### State Management Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    State Management Layers                   │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  ┌─────────────────────────────────────────────────────┐    │
│  │              Server State (React Query)              │    │
│  │                                                      │    │
│  │  - API responses                                     │    │
│  │  - Cached data                                       │    │
│  │  - Background refetching                             │    │
│  │  - Optimistic updates                                │    │
│  └─────────────────────────────────────────────────────┘    │
│                           │                                  │
│                           ▼                                  │
│  ┌─────────────────────────────────────────────────────┐    │
│  │              Client State (Zustand)                  │    │
│  │                                                      │    │
│  │  - Current session ID                                │    │
│  │  - UI preferences (language, theme)                  │    │
│  │  - Sidebar state                                     │    │
│  │  - Temporary form data                               │    │
│  └─────────────────────────────────────────────────────┘    │
│                           │                                  │
│                           ▼                                  │
│  ┌─────────────────────────────────────────────────────┐    │
│  │              Persistent State (Local Storage)        │    │
│  │                                                      │    │
│  │  - Session history                                   │    │
│  │  - Language preference                               │    │
│  │  - Theme preference                                  │    │
│  │  - Recent sessions list                              │    │
│  └─────────────────────────────────────────────────────┘    │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

---

## Error Handling

### Error Categories

| Category | Examples | User Feedback | Recovery Action |
|----------|----------|---------------|-----------------|
| Network | Connection timeout, API unavailable | "Unable to connect. Please check your connection." | Retry button |
| API Error | 500, 400 responses | "Something went wrong. Please try again." | Retry button |
| Validation | Empty message, invalid search | Inline validation message | Fix input |
| Session | Session expired, not found | "Session not found. Starting new session." | Auto-create new session |
| Rendering | Markdown parse error | Display raw content | Fallback rendering |

### Error Handling Strategy

```typescript
// API Error Handler
interface ApiError {
  code: string;
  message: string;
  status: number;
  details?: unknown;
}

function handleApiError(error: unknown): UserFacingError {
  if (axios.isAxiosError(error)) {
    const status = error.response?.status;
    
    switch (status) {
      case 401:
        return { message: 'Authentication required', retryable: false };
      case 429:
        return { message: 'Too many requests. Please wait.', retryable: true };
      case 500:
        return { message: 'Server error. Please try again.', retryable: true };
      default:
        return { message: 'Request failed. Please try again.', retryable: true };
    }
  }
  
  if (error instanceof TypeError && error.message.includes('network')) {
    return { message: 'Network error. Check your connection.', retryable: true };
  }
  
  return { message: 'An unexpected error occurred.', retryable: true };
}

// Error Boundary Component
interface ErrorBoundaryState {
  hasError: boolean;
  error: Error | null;
}

class ChatErrorBoundary extends React.Component<Props, ErrorBoundaryState> {
  state = { hasError: false, error: null };
  
  static getDerivedStateFromError(error: Error) {
    return { hasError: true, error };
  }
  
  componentDidCatch(error: Error, info: React.ErrorInfo) {
    console.error('Chat Error:', error, info);
  }
  
  render() {
    if (this.state.hasError) {
      return <ErrorFallback onRetry={() => this.setState({ hasError: false })} />;
    }
    return this.props.children;
  }
}
```

### User Feedback Components

```typescript
// Toast Notification System
interface Toast {
  id: string;
  type: 'error' | 'warning' | 'info' | 'success';
  message: string;
  duration?: number;
  action?: {
    label: string;
    onClick: () => void;
  };
}

// Error Display Component
interface ErrorDisplayProps {
  message: string;
  retryable?: boolean;
  onRetry?: () => void;
}
```

---

## Testing Strategy

### Testing Approach

This frontend UI feature involves significant UI rendering and user interaction components. While some logic can be tested with property-based tests, the majority of testing will use example-based unit tests, integration tests, and component tests.

**PBT Applicability Assessment:**
- **Suitable for PBT**: API client serialization/deserialization, language fallback logic, session state persistence
- **Not suitable for PBT**: UI rendering, layout, visual design, accessibility compliance

### Test Categories

| Category | Tool | Coverage Target | Focus Areas |
|----------|------|-----------------|-------------|
| Unit Tests | Vitest | 80% | Utility functions, hooks, state logic |
| Component Tests | Testing Library | 70% | Component behavior, user interactions |
| Integration Tests | Vitest + MSW | Key flows | API integration, session management |
| Property Tests | fast-check | Core logic | Language fallback, persistence, layout |
| E2E Tests | Playwright | Critical paths | Full user journeys |
| Accessibility Tests | jest-axe | All components | WCAG compliance |
| Visual Tests | Storybook | All components | UI consistency |

### Property-Based Testing

For the correctness properties identified above, we use **fast-check** as the property-based testing library.

**Configuration:**
- Minimum 100 iterations per property test
- Each test tagged with design document property reference
- Tag format: `@Feature: frontend-ui, Property {number}: {property_name}`

**Test Implementation:**

```typescript
// tests/properties/languageFallback.spec.ts
import * as fc from 'fast-check';

describe('Language Fallback Consistency', () => {
  // @Feature: frontend-ui, Property 1: Language Fallback Consistency
  it('should always return text when at least one language is populated', () => {
    fc.assert(
      fc.property(
        fc.record({
          en: fc.option(fc.string({ minLength: 1 }), { nil: undefined }),
          zh: fc.option(fc.string({ minLength: 1 }), { nil: undefined }),
          ja: fc.option(fc.string({ minLength: 1 }), { nil: undefined }),
        }),
        fc.constantFrom('en', 'zh', 'ja'),
        (text, language) => {
          // Skip if no languages populated
          if (!text.en && !text.zh && !text.ja) return true;
          
          const result = getLocalizedText(text, language);
          return result !== null && result.length > 0;
        }
      ),
      { numRuns: 100 }
    );
  });
});

// tests/properties/citationCorrespondence.spec.ts
import * as fc from 'fast-check';

describe('Citation Marker Correspondence', () => {
  // @Feature: frontend-ui, Property 2: Citation Marker Correspondence
  it('should have one-to-one correspondence between markers and citations', () => {
    fc.assert(
      fc.property(
        fc.array(
          fc.record({
            id: fc.string({ minLength: 1, maxLength: 10 }),
            documentName: fc.string({ minLength: 1 }),
            sourceUrl: fc.option(fc.webUrl()),
          }),
          { minLength: 1, maxLength: 20 }
        ),
        (citations) => {
          const response = generateMockResponse(citations);
          const markers = extractCitationMarkers(response.content);
          
          // Each marker should have a corresponding citation
          const citationIds = new Set(citations.map(c => c.id));
          const allMarkersValid = markers.every(m => citationIds.has(m));
          
          // All citations should have a marker
          const markerSet = new Set(markers);
          const allCitationsReferenced = citations.every(c => markerSet.has(c.id));
          
          return allMarkersValid && allCitationsReferenced;
        }
      ),
      { numRuns: 100 }
    );
  });
});

// tests/properties/sessionPersistence.spec.ts
import * as fc from 'fast-check';

describe('Session State Persistence', () => {
  // @Feature: frontend-ui, Property 3: Session State Persistence Round-Trip
  it('should preserve session state through storage round-trip', () => {
    fc.assert(
      fc.property(
        fc.record({
          id: fc.uuid(),
          createdAt: fc.date(),
          lastActivity: fc.date(),
          messageCount: fc.nat(),
          languagePreference: fc.option(fc.constantFrom('zh', 'en', 'ja')),
          messages: fc.array(
            fc.record({
              id: fc.uuid(),
              role: fc.constantFrom('user', 'assistant'),
              content: fc.string({ minLength: 1 }),
              timestamp: fc.date(),
            })
          ),
        }),
        (session) => {
          // Store
          saveSessionToLocalStorage(session);
          
          // Load
          const loaded = loadSessionFromLocalStorage(session.id);
          
          // Verify
          return (
            loaded.id === session.id &&
            loaded.messageCount === session.messageCount &&
            loaded.messages.length === session.messages.length
          );
        }
      ),
      { numRuns: 100 }
    );
  });
});

// tests/properties/responsiveLayout.spec.ts
import * as fc from 'fast-check';

describe('Responsive Layout Correctness', () => {
  // @Feature: frontend-ui, Property 4: Responsive Layout Correctness
  it('should render correctly at any viewport width', () => {
    fc.assert(
      fc.property(
        fc.integer({ min: 320, max: 2560 }),
        (width) => {
          // Set viewport
          Object.defineProperty(window, 'innerWidth', {
            writable: true,
            configurable: true,
            value: width,
          });
          
          // Render app
          const { container } = render(<App />);
          
          // Check for overflow
          const appElement = container.firstChild as HTMLElement;
          const hasOverflow = appElement.scrollWidth > appElement.clientWidth;
          
          // Check input visibility
          const input = container.querySelector('input[type="text"]');
          const inputVisible = input && isElementVisible(input);
          
          // Check attraction card fits
          const cards = container.querySelectorAll('.attraction-card');
          const cardsFit = Array.from(cards).every(
            card => (card as HTMLElement).offsetWidth <= width
          );
          
          return !hasOverflow && inputVisible && cardsFit;
        }
      ),
      { numRuns: 100 }
    );
  });
});

// tests/properties/keyboardNavigation.spec.ts
import * as fc from 'fast-check';

describe('Keyboard Navigation Completeness', () => {
  // @Feature: frontend-ui, Property 5: Keyboard Navigation Completeness
  it('should make all interactive elements keyboard accessible', () => {
    fc.assert(
      fc.property(
        fc.array(fc.constantFrom('Tab', 'Enter', 'Space', 'ArrowUp', 'ArrowDown'), { maxLength: 50 }),
        (keySequence) => {
          const { container } = render(<App />);
          
          const interactiveElements = container.querySelectorAll(
            'button, [href], input, select, textarea, [tabindex]:not([tabindex="-1"])'
          );
          
          if (interactiveElements.length === 0) return true;
          
          // Simulate keyboard navigation
          let currentFocus = 0;
          for (const key of keySequence) {
            if (key === 'Tab') {
              currentFocus = (currentFocus + 1) % interactiveElements.length;
            }
          }
          
          // Verify all elements are reachable
          const allReachable = Array.from(interactiveElements).every(
            el => el.getAttribute('tabindex') !== '-1'
          );
          
          // Verify all elements are operable
          const allOperable = Array.from(interactiveElements).every(
            el => {
              const tag = el.tagName.toLowerCase();
              return ['button', 'input', 'select', 'textarea', 'a'].includes(tag) ||
                     el.hasAttribute('onclick') ||
                     el.getAttribute('role') === 'button';
            }
          );
          
          return allReachable && allOperable;
        }
      ),
      { numRuns: 100 }
    );
  });
});
```

### Unit Tests

```typescript
// Example: Language Fallback Utility
describe('getLocalizedText', () => {
  it('returns text in requested language when available', () => {
    const text: MultiLanguageText = { en: 'Hello', zh: '你好' };
    expect(getLocalizedText(text, 'zh')).toBe('你好');
  });
  
  it('falls back to English when requested language unavailable', () => {
    const text: MultiLanguageText = { en: 'Hello', ja: 'こんにちは' };
    expect(getLocalizedText(text, 'zh')).toBe('Hello');
  });
  
  it('returns undefined when no text available', () => {
    const text: MultiLanguageText = {};
    expect(getLocalizedText(text, 'zh')).toBeUndefined();
  });
});

// Example: Session Store
describe('sessionStore', () => {
  it('creates new session with unique ID', () => {
    const store = useSessionStore.getState();
    const initialCount = store.sessions.length;
    
    store.createSession();
    
    expect(store.sessions.length).toBe(initialCount + 1);
    expect(store.currentSessionId).toBeDefined();
  });
  
  it('persists to local storage', () => {
    const store = useSessionStore.getState();
    store.setLanguage('ja');
    
    const stored = localStorage.getItem('language');
    expect(stored).toBe('ja');
  });
});
```

### Component Tests

```typescript
// Example: ChatInterface Component
describe('ChatInterface', () => {
  it('displays user message after submission', async () => {
    render(<ChatInterface sessionId="test-session" />);
    
    const input = screen.getByPlaceholderText(/type your message/i);
    await userEvent.type(input, 'Tell me about Kyoto temples');
    await userEvent.click(screen.getByRole('button', { name: /send/i }));
    
    expect(screen.getByText('Tell me about Kyoto temples')).toBeInTheDocument();
  });
  
  it('shows loading indicator while waiting for response', async () => {
    const mockQuery = vi.fn().mockImplementation(() => new Promise(() => {}));
    render(<ChatInterface sessionId="test-session" />);
    
    await submitMessage('Test query');
    
    expect(screen.getByTestId('typing-indicator')).toBeInTheDocument();
  });
  
  it('displays error message on API failure', async () => {
    server.use(
      rest.post('/api/v1/query', (req, res, ctx) => {
        return res(ctx.status(500));
      })
    );
    
    render(<ChatInterface sessionId="test-session" />);
    await submitMessage('Test query');
    
    expect(screen.getByText(/error/i)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /retry/i })).toBeInTheDocument();
  });
});

// Example: AttractionCard Component
describe('AttractionCard', () => {
  const mockAttraction: AttractionDocument = {
    id: 'kinkaku-ji',
    name: { en: 'Kinkaku-ji', zh: '金阁寺' },
    location: { prefecture: 'Kyoto', city: 'Kyoto' },
    description: { en: 'A Zen Buddhist temple' },
    attraction_type: ['temple'],
    highlights: [],
    seasonal_info: [],
    tips: [],
    source: 'test',
    last_updated: '2024-01-01',
  };
  
  it('displays attraction name in selected language', () => {
    render(<AttractionCard attraction={mockAttraction} language="zh" />);
    
    expect(screen.getByText('金阁寺')).toBeInTheDocument();
  });
  
  it('shows "Information not available" for missing fields', () => {
    render(<AttractionCard attraction={mockAttraction} language="en" />);
    
    expect(screen.getByText(/not available/i)).toBeInTheDocument();
  });
  
  it('expands to show full details on click', async () => {
    render(<AttractionCard attraction={mockAttraction} language="en" />);
    
    await userEvent.click(screen.getByRole('button'));
    
    expect(screen.getByText(mockAttraction.description.en!)).toBeInTheDocument();
  });
});
```

### Integration Tests

```typescript
// Example: Full Chat Flow
describe('Chat Flow Integration', () => {
  it('completes full query-response cycle', async () => {
    const mockResponse: QueryResponse = {
      response: 'Kinkaku-ji is a beautiful temple in Kyoto.',
      citations: [{ id: '1', documentName: 'Kyoto Guide' }],
      attractions: [{ id: 'kinkaku-ji', name: { en: 'Kinkaku-ji' }, location: { prefecture: 'Kyoto', city: 'Kyoto' } }],
      session_id: 'test-session',
    };
    
    server.use(
      rest.post('/api/v1/query', (req, res, ctx) => {
        return res(ctx.json(mockResponse));
      })
    );
    
    render(<App />);
    
    await userEvent.type(screen.getByPlaceholderText(/type/i), 'Tell me about Kinkaku-ji');
    await userEvent.click(screen.getByRole('button', { name: /send/i }));
    
    await waitFor(() => {
      expect(screen.getByText(/Kinkaku-ji is a beautiful temple/)).toBeInTheDocument();
      expect(screen.getByText('Kyoto Guide')).toBeInTheDocument();
    });
  });
});

// Example: Session Management
describe('Session Management Integration', () => {
  it('persists session across page reload', async () => {
    const { unmount } = render(<App />);
    
    // Create session and add message
    await createSessionAndAddMessage('Test message');
    
    // Simulate page reload
    unmount();
    render(<App />);
    
    expect(screen.getByText('Test message')).toBeInTheDocument();
  });
});
```

### Accessibility Tests

```typescript
// Example: Accessibility Testing
describe('Accessibility', () => {
  it('ChatInterface has no accessibility violations', async () => {
    const { container } = render(<ChatInterface sessionId="test" />);
    const results = await axe(container);
    expect(results).toHaveNoViolations();
  });
  
  it('supports keyboard navigation', async () => {
    render(<ChatInterface sessionId="test" />);
    
    // Tab to input
    await userEvent.tab();
    expect(screen.getByPlaceholderText(/type/i)).toHaveFocus();
    
    // Tab to send button
    await userEvent.tab();
    expect(screen.getByRole('button', { name: /send/i })).toHaveFocus();
  });
  
  it('announces new messages to screen readers', async () => {
    render(<ChatInterface sessionId="test" />);
    
    await submitMessage('Test message');
    
    const announcement = screen.getByRole('status', { hidden: true });
    expect(announcement).toHaveTextContent('New message received');
  });
});
```

### Test Configuration

```typescript
// vitest.config.ts
export default defineConfig({
  test: {
    environment: 'jsdom',
    setupFiles: ['./src/test/setup.ts'],
    coverage: {
      provider: 'v8',
      reporter: ['text', 'html'],
      exclude: ['node_modules/', 'src/test/'],
    },
  },
});

// src/test/setup.ts
import '@testing-library/jest-dom';
import { server } from './mocks/server';

beforeAll(() => server.listen());
afterEach(() => server.resetHandlers());
afterAll(() => server.close());
```

---

## Styling System

### Design Tokens

```css
/* tailwind.config.js */
module.exports = {
  theme: {
    extend: {
      colors: {
        primary: {
          50: '#f0f9ff',
          100: '#e0f2fe',
          500: '#0ea5e9',
          600: '#0284c7',
          700: '#0369a1',
        },
        secondary: {
          50: '#f8fafc',
          100: '#f1f5f9',
          500: '#64748b',
          600: '#475569',
        },
        accent: {
          500: '#f59e0b',
          600: '#d97706',
        },
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', 'sans-serif'],
        japanese: ['Noto Sans JP', 'sans-serif'],
        chinese: ['Noto Sans SC', 'sans-serif'],
      },
      spacing: {
        'chat-input': '80px',
        'sidebar': '280px',
      },
      animation: {
        'fade-in': 'fadeIn 0.2s ease-in-out',
        'slide-up': 'slideUp 0.3s ease-out',
        'pulse-slow': 'pulse 2s infinite',
      },
    },
  },
};
```

### Component Styles

```css
/* Chat Message Styles */
.message-bubble {
  @apply rounded-lg p-4 max-w-[80%];
}

.message-bubble-user {
  @apply bg-primary-500 text-white ml-auto;
}

.message-bubble-assistant {
  @apply bg-gray-100 text-gray-900;
}

/* Attraction Card Styles */
.attraction-card {
  @apply bg-white rounded-lg shadow-md p-4 
         hover:shadow-lg transition-shadow duration-200
         border border-gray-200;
}

.attraction-card-expanded {
  @apply ring-2 ring-primary-500;
}

/* Loading States */
.skeleton {
  @apply animate-pulse bg-gray-200 rounded;
}

.typing-indicator {
  @apply flex gap-1 items-center;
}

.typing-dot {
  @apply w-2 h-2 bg-gray-400 rounded-full 
         animate-bounce;
}
```

### Responsive Breakpoints

```css
/* Mobile First Approach */
/* Base: < 768px (mobile) */
/* md: >= 768px (tablet) */
/* lg: >= 1024px (desktop) */
/* xl: >= 1280px (large desktop) */
/* 2xl: >= 1536px (extra large) */

.layout-container {
  @apply flex flex-col h-screen;
}

@screen md {
  .layout-container {
    @apply flex-row;
  }
}

.chat-input-container {
  @apply fixed bottom-0 left-0 right-0 
         bg-white border-t p-4;
}

@screen md {
  .chat-input-container {
    @apply sticky ml-[280px];
  }
}
```

---

## API Integration

### API Client Configuration

```typescript
// services/apiClient.ts
import axios from 'axios';

const apiClient = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || '/api/v1',
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Request interceptor
apiClient.interceptors.request.use(
  (config) => {
    const sessionId = useSessionStore.getState().currentSessionId;
    if (sessionId) {
      config.headers['X-Session-ID'] = sessionId;
    }
    return config;
  },
  (error) => Promise.reject(error)
);

// Response interceptor
apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      // Handle unauthorized
    }
    if (error.response?.status === 429) {
      // Handle rate limiting
    }
    return Promise.reject(error);
  }
);

export default apiClient;
```

### Service Layer

```typescript
// services/chatService.ts
import { useMutation, useQueryClient } from '@tanstack/react-query';
import apiClient from './apiClient';

export const useSendMessage = () => {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: async (params: { query: string; sessionId: string }) => {
      const { data } = await apiClient.post('/query', {
        query: params.query,
        session_id: params.sessionId,
      });
      return data;
    },
    onSuccess: (_, variables) => {
      queryClient.invalidateQueries({ 
        queryKey: ['messages', variables.sessionId] 
      });
    },
  });
};

// services/sessionService.ts
export const useSessionMessages = (sessionId: string) => {
  return useQuery({
    queryKey: ['messages', sessionId],
    queryFn: async () => {
      const { data } = await apiClient.get(`/sessions/${sessionId}/messages`);
      return data;
    },
    enabled: !!sessionId,
  });
};

export const useCreateSession = () => {
  return useMutation({
    mutationFn: async () => {
      const { data } = await apiClient.post('/sessions');
      return data;
    },
  });
};

// services/attractionService.ts
export const useSearchAttractions = (query: string) => {
  return useQuery({
    queryKey: ['attractions', 'search', query],
    queryFn: async () => {
      const { data } = await apiClient.post('/attractions/search', { query });
      return data;
    },
    enabled: query.length > 2,
  });
};

export const useAttractionDetail = (id: string) => {
  return useQuery({
    queryKey: ['attractions', id],
    queryFn: async () => {
      const { data } = await apiClient.get(`/attractions/${id}`);
      return data;
    },
    enabled: !!id,
  });
};
```

### React Query Configuration

```typescript
// App.tsx
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 5 * 60 * 1000, // 5 minutes
      cacheTime: 10 * 60 * 1000, // 10 minutes
      retry: 2,
      refetchOnWindowFocus: false,
    },
  },
});

function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <Application />
    </QueryClientProvider>
  );
}
```

---

## Internationalization

### i18n Configuration

```typescript
// i18n/config.ts
import i18n from 'i18next';
import { initReactI18next } from 'react-i18next';

import en from '../public/locales/en.json';
import zh from '../public/locales/zh.json';
import ja from '../public/locales/ja.json';

i18n.use(initReactI18next).init({
  resources: { en, zh, ja },
  fallbackLng: 'en',
  interpolation: {
    escapeValue: false,
  },
});

export default i18n;
```

### Translation Files

```json
// public/locales/en.json
{
  "chat": {
    "placeholder": "Ask about Japanese tourist attractions...",
    "send": "Send",
    "typing": "AI is thinking...",
    "error": "Something went wrong. Please try again.",
    "retry": "Retry"
  },
  "session": {
    "new": "New Chat",
    "delete": "Delete",
    "empty": "No conversations yet"
  },
  "attraction": {
    "openingHours": "Opening Hours",
    "admission": "Admission",
    "access": "Access",
    "notAvailable": "Information not available"
  },
  "search": {
    "placeholder": "Search attractions...",
    "noResults": "No results found",
    "results": "{{count}} results found"
  }
}
```

### Language-Aware Components

```typescript
// components/common/LanguageSelector.tsx
import { useTranslation } from 'react-i18next';

export function LanguageSelector() {
  const { i18n } = useTranslation();
  
  const languages = [
    { code: 'zh', label: '中文' },
    { code: 'en', label: 'English' },
    { code: 'ja', label: '日本語' },
  ];
  
  return (
    <select
      value={i18n.language}
      onChange={(e) => i18n.changeLanguage(e.target.value)}
      className="px-3 py-1 rounded border"
      aria-label="Select language"
    >
      {languages.map((lang) => (
        <option key={lang.code} value={lang.code}>
          {lang.label}
        </option>
      ))}
    </select>
  );
}

// Utility for multi-language text display
function getLocalizedText(
  text: MultiLanguageText | undefined,
  language: string
): string {
  if (!text) return '';
  
  // Try requested language
  if (text[language as keyof MultiLanguageText]) {
    return text[language as keyof MultiLanguageText]!;
  }
  
  // Fallback order: en -> zh -> ja
  return text.en || text.zh || text.ja || '';
}
```

---

## Performance Considerations

### Optimization Strategies

1. **Code Splitting**
   - Route-based splitting for pages
   - Component-level splitting for heavy components (markdown renderer)

2. **Lazy Loading**
   - Images loaded with `loading="lazy"`
   - Session history loaded on sidebar open

3. **Memoization**
   - Message list virtualization for long conversations
   - Memoized attraction cards

4. **Bundle Optimization**
   - Tree shaking for unused code
   - Compression for production builds

### Performance Targets

| Metric | Target | Measurement |
|--------|--------|-------------|
| First Contentful Paint | < 1.5s | Lighthouse |
| Time to Interactive | < 3s | Lighthouse |
| Largest Contentful Paint | < 2.5s | Lighthouse |
| Cumulative Layout Shift | < 0.1 | Lighthouse |
| First Input Delay | < 100ms | Lighthouse |

---

## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system—essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

### Property 1: Language Fallback Consistency

*For any* `MultiLanguageText` object with at least one populated language field, the `getLocalizedText` function SHALL return non-empty text for any requested language, falling back through the priority order: requested language → English → Chinese → Japanese.

**Validates: Requirements 2.2, 6.5**

### Property 2: Citation Marker Correspondence

*For any* AI assistant response containing citations, each citation marker in the response text SHALL correspond to exactly one entry in the citation list, and all entries in the citation list SHALL have exactly one corresponding marker in the text.

**Validates: Requirements 3.2, 3.5**

### Property 3: Session State Persistence Round-Trip

*For any* valid session state S stored in local storage, loading the application SHALL restore S exactly as it was stored, including session ID, messages, and metadata.

**Validates: Requirements 4.8, 6.3**

### Property 4: Responsive Layout Correctness

*For any* viewport width W in the range [320, 2560] pixels, the layout SHALL render without horizontal overflow, content clipping, or elements extending beyond the viewport bounds.

**Validates: Requirements 7.1, 7.5, 7.7**

### Property 5: Keyboard Navigation Completeness

*For any* interactive element E in the Frontend_Application, E SHALL be reachable via Tab key navigation and operable using keyboard input alone.

**Validates: Requirements 10.1**

---

## Security Considerations

1. **Input Sanitization**
   - Sanitize user input before display
   - Escape HTML in markdown rendering

2. **XSS Prevention**
   - Use `dangerouslySetInnerHTML` sparingly
   - Configure Content Security Policy

3. **API Security**
   - Validate all API{}
{} responses
   - Handle authentication errors gracefully

4. **Local Storage**
   - Encrypt sensitive data before storage
   - Clear on logout

---

## Deployment

### Build Configuration

```typescript
// vite.config.ts
import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

export default defineConfig({
  plugins: [react()],
  build: {
    outDir: 'dist',
    sourcemap: true,
    rollupOptions: {
      output: {
        manualChunks: {
          vendor: ['react', 'react-dom', 'react-router-dom'],
          ui: ['@tanstack/react-query', 'zustand'],
        },
      },
    },
  },
  server: {
    proxy: {
      '/api': {
        target: 'http://localhost:8000',
        changeOrigin: true,
      },
    },
  },
});
```

### Environment Variables

```bash
# .env.production
VITE_API_BASE_URL=/api/v1
VITE_ENABLE_ANALYTICS=true

# .env.development
VITE_API_BASE_URL=http://localhost:8000/api/v1
VITE_ENABLE_ANALYTICS=false
```

---

## Summary

This design document outlines a modern, responsive frontend UI for the Japan Tourist Attractions Encyclopedia. Key aspects include:

- **React + TypeScript + Tailwind CSS** for a type-safe, maintainable codebase
- **Component-based architecture** with clear separation of concerns
- **Dual state management** with React Query for server state and Zustand for client state
- **Comprehensive error handling** with user-friendly feedback
- **Full internationalization support** for Chinese, English, and Japanese
- **Accessibility-first design** meeting WCAG 2.1 AA standards
- **Testing strategy** combining unit, component, integration, and accessibility tests

The design addresses all 12 requirements from the requirements document and provides a solid foundation for implementation.
