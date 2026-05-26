/**
 * Document Upload Component
 * 
 * Allows users to upload documents to build the knowledge base.
 * Displays current knowledge base status from backend.
 */

import { useState, useCallback, useRef, useEffect } from 'react';
import type { UploadStatus, UploadResult, KnowledgeDocument } from '../../types';
import { documentApi } from '../../services/api';

interface DocumentUploadProps {
  onUploadSuccess?: (result: UploadResult) => void;
  onUploadError?: (error: string) => void;
}

export function DocumentUpload({ onUploadSuccess, onUploadError }: DocumentUploadProps) {
  const [uploadStatus, setUploadStatus] = useState<UploadStatus>('idle');
  const [uploadProgress, setUploadProgress] = useState(0);
  const [documents, setDocuments] = useState<KnowledgeDocument[]>([]);
  const [documentCount, setDocumentCount] = useState(0);
  const [isLoading, setIsLoading] = useState(true);
  const [dragActive, setDragActive] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);

  // Load knowledge base status on mount
  useEffect(() => {
    loadKnowledgeBaseStatus();
  }, []);

  const loadKnowledgeBaseStatus = useCallback(async () => {
    setIsLoading(true);
    try {
      const response = await documentApi.getCount();
      setDocumentCount(response.count);
    } catch (error) {
      console.error('Failed to load knowledge base status:', error);
    } finally {
      setIsLoading(false);
    }
  }, []);

  const handleDrag = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === 'dragenter' || e.type === 'dragover') {
      setDragActive(true);
    } else if (e.type === 'dragleave') {
      setDragActive(false);
    }
  }, []);

  const processFiles = useCallback(async (files: FileList) => {
    setUploadStatus('uploading');
    setUploadProgress(0);

    try {
      // Simulate upload progress for UX (will be cleared on success/error)
      const progressInterval = setInterval(() => {
        setUploadProgress((prev) => Math.min(prev + 2, 90));
      }, 500);

      // Call real API with timeout handling
      const response = await documentApi.upload(Array.from(files));

      clearInterval(progressInterval);
      setUploadProgress(100);
      setUploadStatus('success');

      // Update document count
      setDocumentCount((prev) => prev + response.total_chunks);

      // Add to local documents list for display
      const newDocs: KnowledgeDocument[] = response.results.map((r) => {
        console.log('Upload result:', r.filename, 'status:', r.status, 'chunks:', r.chunks_count);
        return {
          id: r.document_id,
          filename: r.filename,
          uploadedAt: new Date(),
          chunksCount: r.chunks_count,
          status: r.status === 'success' ? 'ready' : 'error',
        };
      });

      console.log('New docs:', newDocs);
      setDocuments((prev) => [...prev, ...newDocs]);

      // Notify parent
      response.results.forEach((result) => {
        if (result.status === 'success') {
          onUploadSuccess?.({
            filename: result.filename,
            documentId: result.document_id,
            chunksCount: result.chunks_count,
            status: 'success',
          });
        } else {
          onUploadError?.(result.error || 'Upload failed');
        }
      });

      // Refresh count from server
      await loadKnowledgeBaseStatus();

      // Reset after success
      setTimeout(() => {
        setUploadStatus('idle');
        setUploadProgress(0);
      }, 2000);
    } catch (error) {
      console.error('Upload error:', error);
      setUploadStatus('error');
      const errorMessage = error instanceof Error ? error.message : '上传失败，请检查后端服务是否运行';
      onUploadError?.(errorMessage);
    }
  }, [onUploadSuccess, onUploadError, loadKnowledgeBaseStatus]);

  const handleDrop = useCallback(
    (e: React.DragEvent) => {
      e.preventDefault();
      e.stopPropagation();
      setDragActive(false);

      if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
        processFiles(e.dataTransfer.files);
      }
    },
    [processFiles]
  );

  const handleFileSelect = useCallback(
    (e: React.ChangeEvent<HTMLInputElement>) => {
      if (e.target.files && e.target.files.length > 0) {
        processFiles(e.target.files);
      }
    },
    [processFiles]
  );

  const handleButtonClick = useCallback(() => {
    fileInputRef.current?.click();
  }, []);

  return (
    <div className="flex flex-col h-full">
      {/* Header */}
      <div className="p-4 border-b border-secondary-200 dark:border-secondary-700">
        <h2 className="text-lg font-semibold text-secondary-900 dark:text-secondary-100">
          📁 知识库管理
        </h2>
        <p className="text-sm text-secondary-500 mt-1">
          上传文档构建向量数据库
        </p>
      </div>

      {/* Upload Area */}
      <div className="p-4">
        <div
          className={`relative border-2 border-dashed rounded-lg p-8 text-center transition-colors ${
            dragActive
              ? 'border-primary-500 bg-primary-50 dark:bg-primary-900/20'
              : 'border-secondary-300 dark:border-secondary-600 hover:border-primary-400'
          }`}
          onDragEnter={handleDrag}
          onDragLeave={handleDrag}
          onDragOver={handleDrag}
          onDrop={handleDrop}
        >
          <input
            ref={fileInputRef}
            type="file"
            multiple
            accept=".json,.txt,.md,.pdf"
            onChange={handleFileSelect}
            className="hidden"
          />

          {uploadStatus === 'idle' && (
            <>
              <div className="text-4xl mb-3">📄</div>
              <p className="text-secondary-600 dark:text-secondary-400 mb-2">
                拖拽文件到此处，或
              </p>
              <button
                onClick={handleButtonClick}
                className="btn btn-primary"
              >
                选择文件
              </button>
              <p className="text-xs text-secondary-400 mt-3">
                支持 JSON, TXT, MD, PDF 格式
              </p>
            </>
          )}

          {uploadStatus === 'uploading' && (
            <div className="space-y-3">
              <div className="text-4xl animate-pulse">⏳</div>
              <p className="text-secondary-600 dark:text-secondary-400">
                上传中...
              </p>
              <div className="w-full bg-secondary-200 dark:bg-secondary-700 rounded-full h-2">
                <div
                  className="bg-primary-500 h-2 rounded-full transition-all duration-300"
                  style={{ width: `${uploadProgress}%` }}
                />
              </div>
            </div>
          )}

          {uploadStatus === 'processing' && (
            <div className="space-y-3">
              <div className="text-4xl animate-spin">⚙️</div>
              <p className="text-secondary-600 dark:text-secondary-400">
                正在处理文档并构建向量索引...
              </p>
            </div>
          )}

          {uploadStatus === 'success' && (
            <div className="space-y-3">
              <div className="text-4xl">✅</div>
              <p className="text-green-600 dark:text-green-400 font-medium">
                上传成功！
              </p>
            </div>
          )}

          {uploadStatus === 'error' && (
            <div className="space-y-3">
              <div className="text-4xl">❌</div>
              <p className="text-red-600 dark:text-red-400">
                上传失败，请重试
              </p>
              <button
                onClick={() => setUploadStatus('idle')}
                className="btn btn-secondary"
              >
                重新上传
              </button>
            </div>
          )}
        </div>
      </div>

      {/* Document List */}
      <div className="flex-1 overflow-auto p-4">
        {/* Knowledge Base Status */}
        <div className="mb-4 p-4 bg-primary-50 dark:bg-primary-900/20 rounded-lg">
          <div className="flex items-center justify-between">
            <div>
              <h3 className="text-sm font-medium text-primary-900 dark:text-primary-100">
                📚 知识库状态
              </h3>
              <p className="text-xs text-primary-600 dark:text-primary-400 mt-1">
                {isLoading ? '加载中...' : `共 ${documentCount} 个文档块`}
              </p>
            </div>
            {documentCount > 0 && (
              <button
                onClick={async () => {
                  if (confirm('确定要清空知识库吗？此操作不可恢复。')) {
                    try {
                      await fetch('http://localhost:8000/api/documents/clear', {
                        method: 'DELETE',
                      });
                      setDocumentCount(0);
                      setDocuments([]);
                    } catch (error) {
                      console.error('Failed to clear knowledge base:', error);
                    }
                  }
                }}
                className="text-xs text-red-500 hover:text-red-700"
              >
                清空知识库
              </button>
            )}
          </div>
        </div>

        <h3 className="text-sm font-medium text-secondary-700 dark:text-secondary-300 mb-3">
          本次上传记录 ({documents.length})
        </h3>
        {documents.length === 0 ? (
          <p className="text-sm text-secondary-400 text-center py-8">
            暂无上传记录
          </p>
        ) : (
          <div className="space-y-2">
            {documents.map((doc) => (
              <div
                key={doc.id}
                className="flex items-center justify-between p-3 bg-secondary-50 dark:bg-secondary-800 rounded-lg"
              >
                <div className="flex items-center gap-3">
                  <span className="text-xl">{doc.status === 'ready' ? '📄' : '⚠️'}</span>
                  <div>
                    <p className="text-sm font-medium text-secondary-900 dark:text-secondary-100">
                      {doc.filename}
                    </p>
                    <p className="text-xs text-secondary-500">
                      {doc.chunksCount} 个文本块 · {doc.uploadedAt.toLocaleDateString()}
                    </p>
                  </div>
                </div>
                <span className={`text-xs px-2 py-1 rounded ${
                  doc.status === 'ready' 
                    ? 'bg-green-100 text-green-700 dark:bg-green-900/30 dark:text-green-400' 
                    : 'bg-red-100 text-red-700 dark:bg-red-900/30 dark:text-red-400'
                }`}>
                  {doc.status === 'ready' ? '成功' : '失败'}
                </span>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
