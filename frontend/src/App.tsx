/**
 * Main Application Component
 * 
 * Japan Tourist Attractions Encyclopedia - RAG System Frontend
 * 
 * Features:
 * 1. Document Upload - Build knowledge base
 * 2. AI Chat - Interactive Q&A with streaming output
 * 3. RAG Evaluation - Compare retrieval strategies
 */

import { useState } from 'react';
import { DocumentUpload } from './components/upload';
import { ChatPanel } from './components/chat';
import { RAGEvaluationPanel } from './components/rag';
import type { RetrievalStrategy } from './types';
import './App.css';

type TabId = 'upload' | 'chat' | 'evaluation';

interface Tab {
  id: TabId;
  label: string;
  icon: string;
}

const TABS: Tab[] = [
  { id: 'upload', label: '知识库管理', icon: '📁' },
  { id: 'chat', label: 'AI 问答', icon: '💬' },
  { id: 'evaluation', label: 'RAG 评估', icon: '📊' },
];

function App() {
  const [activeTab, setActiveTab] = useState<TabId>('chat');
  const [currentStrategy, setCurrentStrategy] = useState<RetrievalStrategy>('hybrid');
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);

  const handleStrategyChange = (strategy: RetrievalStrategy) => {
    setCurrentStrategy(strategy);
  };

  return (
    <div className="flex h-screen bg-white dark:bg-secondary-900">
      {/* Sidebar */}
      <aside
        className={`flex flex-col border-r border-secondary-200 dark:border-secondary-700 transition-all duration-300 ${
          sidebarCollapsed ? 'w-16' : 'w-64'
        }`}
      >
        {/* Logo */}
        <div className="p-4 border-b border-secondary-200 dark:border-secondary-700">
          <div className="flex items-center gap-3">
            <span className="text-2xl">🌸</span>
            {!sidebarCollapsed && (
              <div>
                <h1 className="font-bold text-secondary-900 dark:text-secondary-100">
                  SakuraPedia
                </h1>
                <p className="text-xs text-secondary-500">日本景点智能问答系统</p>
              </div>
            )}
          </div>
        </div>

        {/* Navigation */}
        <nav className="flex-1 p-2">
          {TABS.map((tab) => (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`w-full flex items-center gap-3 px-3 py-3 rounded-lg transition-colors ${
                activeTab === tab.id
                  ? 'bg-primary-50 dark:bg-primary-900/20 text-primary-600 dark:text-primary-400'
                  : 'text-secondary-600 dark:text-secondary-400 hover:bg-secondary-50 dark:hover:bg-secondary-800'
              }`}
            >
              <span className="text-xl">{tab.icon}</span>
              {!sidebarCollapsed && <span className="font-medium">{tab.label}</span>}
            </button>
          ))}
        </nav>

        {/* Strategy Indicator */}
        {!sidebarCollapsed && (
          <div className="p-4 border-t border-secondary-200 dark:border-secondary-700">
            <p className="text-xs text-secondary-500 mb-1">当前检索策略</p>
            <p className="text-sm font-medium text-secondary-900 dark:text-secondary-100">
              {currentStrategy === 'hybrid' && '🔀 混合检索'}
              {currentStrategy === 'vector_only' && '🎯 纯向量检索'}
              {currentStrategy === 'keyword_only' && '🔤 关键词检索'}
              {currentStrategy === 'semantic_chunk' && '🧩 语义分块检索'}
              {currentStrategy === 'metadata_filtered' && '🏷️ 元数据过滤检索'}
            </p>
          </div>
        )}

        {/* Collapse Button */}
        <button
          onClick={() => setSidebarCollapsed(!sidebarCollapsed)}
          className="p-4 border-t border-secondary-200 dark:border-secondary-700 text-secondary-400 hover:text-secondary-600 dark:hover:text-secondary-200 transition-colors"
        >
          {sidebarCollapsed ? '→' : '←'}
        </button>
      </aside>

      {/* Main Content */}
      <main className="flex-1 overflow-hidden">
        {activeTab === 'upload' && <DocumentUpload />}
        {activeTab === 'chat' && <ChatPanel strategy={currentStrategy} />}
        {activeTab === 'evaluation' && (
          <RAGEvaluationPanel onStrategyChange={handleStrategyChange} />
        )}
      </main>
    </div>
  );
}

export default App;
