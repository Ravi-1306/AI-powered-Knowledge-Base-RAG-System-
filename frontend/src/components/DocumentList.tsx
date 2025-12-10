import React, { useEffect, useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import axios from 'axios';

const API_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000';

interface Document {
  id: number;
  filename: string;
  status: string;
  chunk_count: number;
  uploaded_at: string;
  processed_at: string | null;
  error_message: string | null;
}

export default function DocumentList() {
  const [selectedDoc, setSelectedDoc] = useState<Document | null>(null);

  const { data: documents, isLoading, error, refetch } = useQuery<Document[]>({
    queryKey: ['documents'],
    queryFn: async () => {
      const response = await axios.get(`${API_URL}/api/documents`);
      return response.data;
    },
    refetchInterval: 5000, // Refetch every 5 seconds to check processing status
  });

  const getStatusBadge = (status: string) => {
    switch (status) {
      case 'completed':
        return <span className="px-2 py-1 bg-green-100 text-green-800 text-xs rounded-full">✅ Completed</span>;
      case 'processing':
        return <span className="px-2 py-1 bg-yellow-100 text-yellow-800 text-xs rounded-full">⏳ Processing</span>;
      case 'failed':
        return <span className="px-2 py-1 bg-red-100 text-red-800 text-xs rounded-full">❌ Failed</span>;
      default:
        return <span className="px-2 py-1 bg-gray-100 text-gray-800 text-xs rounded-full">{status}</span>;
    }
  };

  const formatDate = (dateString: string) => {
    const date = new Date(dateString);
    return date.toLocaleString();
  };

  const handleDelete = async (id: number) => {
    if (!window.confirm('Are you sure you want to delete this document?')) {
      return;
    }

    try {
      await axios.delete(`${API_URL}/api/documents/${id}`);
      refetch();
    } catch (error) {
      console.error('Delete error:', error);
      alert('Failed to delete document');
    }
  };

  if (isLoading) {
    return (
      <div className="bg-white rounded-xl shadow-lg p-8 text-center">
        <div className="animate-spin w-12 h-12 border-4 border-blue-600 border-t-transparent rounded-full mx-auto mb-4" />
        <p className="text-gray-600">Loading documents...</p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="bg-white rounded-xl shadow-lg p-8 text-center">
        <div className="text-6xl mb-4">❌</div>
        <p className="text-red-600">Error loading documents</p>
        <button
          onClick={() => refetch()}
          className="mt-4 px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700"
        >
          Retry
        </button>
      </div>
    );
  }

  if (!documents || documents.length === 0) {
    return (
      <div className="bg-white rounded-xl shadow-lg p-8 text-center">
        <div className="text-6xl mb-4">📁</div>
        <h3 className="text-xl font-bold text-gray-900 mb-2">No Documents Yet</h3>
        <p className="text-gray-600 mb-4">Upload your first document to get started!</p>
        <p className="text-sm text-gray-500">Switch to the Chat tab to upload documents</p>
      </div>
    );
  }

  return (
    <div className="bg-white rounded-xl shadow-lg">
      <div className="p-6 border-b">
        <div className="flex justify-between items-center">
          <h2 className="text-xl font-bold text-gray-900">
            Documents ({documents.length})
          </h2>
          <button
            onClick={() => refetch()}
            className="text-sm text-blue-600 hover:text-blue-700"
          >
            🔄 Refresh
          </button>
        </div>
      </div>

      <div className="divide-y">
        {documents.map((doc) => (
          <div
            key={doc.id}
            className="p-6 hover:bg-gray-50 transition cursor-pointer"
            onClick={() => setSelectedDoc(doc)}
          >
            <div className="flex items-start justify-between">
              <div className="flex-1">
                <div className="flex items-center gap-3 mb-2">
                  <h3 className="font-semibold text-gray-900">{doc.filename}</h3>
                  {getStatusBadge(doc.status)}
                </div>
                
                <div className="text-sm text-gray-600 space-y-1">
                  <p>📝 Chunks: {doc.chunk_count || 0}</p>
                  <p>📅 Uploaded: {formatDate(doc.uploaded_at)}</p>
                  {doc.processed_at && (
                    <p>✅ Processed: {formatDate(doc.processed_at)}</p>
                  )}
                  {doc.error_message && (
                    <p className="text-red-600">⚠️ Error: {doc.error_message}</p>
                  )}
                </div>
              </div>

              <button
                onClick={(e) => {
                  e.stopPropagation();
                  handleDelete(doc.id);
                }}
                className="ml-4 text-red-600 hover:text-red-700 text-sm"
              >
                🗑️ Delete
              </button>
            </div>
          </div>
        ))}
      </div>

      {/* Document Details Modal */}
      {selectedDoc && (
        <div
          className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center p-4 z-50"
          onClick={() => setSelectedDoc(null)}
        >
          <div
            className="bg-white rounded-xl shadow-2xl max-w-2xl w-full p-6"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex justify-between items-start mb-4">
              <h3 className="text-xl font-bold text-gray-900">Document Details</h3>
              <button
                onClick={() => setSelectedDoc(null)}
                className="text-gray-500 hover:text-gray-700 text-2xl"
              >
                ×
              </button>
            </div>

            <div className="space-y-3">
              <div>
                <p className="text-sm text-gray-600">Filename</p>
                <p className="font-medium">{selectedDoc.filename}</p>
              </div>
              <div>
                <p className="text-sm text-gray-600">Status</p>
                <div className="mt-1">{getStatusBadge(selectedDoc.status)}</div>
              </div>
              <div>
                <p className="text-sm text-gray-600">Document ID</p>
                <p className="font-medium">#{selectedDoc.id}</p>
              </div>
              <div>
                <p className="text-sm text-gray-600">Chunks Created</p>
                <p className="font-medium">{selectedDoc.chunk_count || 0}</p>
              </div>
              <div>
                <p className="text-sm text-gray-600">Uploaded At</p>
                <p className="font-medium">{formatDate(selectedDoc.uploaded_at)}</p>
              </div>
              {selectedDoc.processed_at && (
                <div>
                  <p className="text-sm text-gray-600">Processed At</p>
                  <p className="font-medium">{formatDate(selectedDoc.processed_at)}</p>
                </div>
              )}
              {selectedDoc.error_message && (
                <div>
                  <p className="text-sm text-gray-600">Error Message</p>
                  <p className="font-medium text-red-600">{selectedDoc.error_message}</p>
                </div>
              )}
            </div>

            <div className="mt-6 flex gap-3">
              <button
                onClick={() => setSelectedDoc(null)}
                className="flex-1 px-4 py-2 bg-gray-200 text-gray-800 rounded-lg hover:bg-gray-300"
              >
                Close
              </button>
              <button
                onClick={() => {
                  handleDelete(selectedDoc.id);
                  setSelectedDoc(null);
                }}
                className="flex-1 px-4 py-2 bg-red-600 text-white rounded-lg hover:bg-red-700"
              >
                Delete Document
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
