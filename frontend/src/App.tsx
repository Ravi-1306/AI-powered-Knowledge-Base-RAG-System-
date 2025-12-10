import React, { useState } from 'react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import FileUpload from './components/FileUpload';
import ChatInterface from './components/ChatInterface';
import DocumentList from './components/DocumentList';

const queryClient = new QueryClient();

function App() {
  const [activeTab, setActiveTab] = useState<'chat' | 'documents'>('chat');
  const [refreshKey, setRefreshKey] = useState(0);

  const handleUploadSuccess = () => {
    setRefreshKey(prev => prev + 1);
  };

  return (
    <QueryClientProvider client={queryClient}>
      <div className="min-h-screen bg-gradient-to-br from-blue-50 to-indigo-100">
        <header className="bg-white shadow-sm">
          <div className="max-w-7xl mx-auto px-4 py-6">
            <h1 className="text-3xl font-bold text-gray-900">
              🤖 AI Knowledge Base
            </h1>
            <p className="text-gray-600 mt-2">
              Upload documents and chat with your data using RAG
            </p>
          </div>
        </header>

        <main className="max-w-7xl mx-auto px-4 py-8">
          <div className="flex gap-4 mb-6">
            <button
              onClick={() => setActiveTab('chat')}
              className={`px-6 py-2 rounded-lg font-medium transition ${
                activeTab === 'chat'
                  ? 'bg-blue-600 text-white'
                  : 'bg-white text-gray-700 hover:bg-gray-50'
              }`}
            >
              💬 Chat
            </button>
            <button
              onClick={() => setActiveTab('documents')}
              className={`px-6 py-2 rounded-lg font-medium transition ${
                activeTab === 'documents'
                  ? 'bg-blue-600 text-white'
                  : 'bg-white text-gray-700 hover:bg-gray-50'
              }`}
            >
              📄 Documents
            </button>
          </div>

          {activeTab === 'chat' ? (
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
              <div className="lg:col-span-2">
                <ChatInterface key={refreshKey} />
              </div>
              <div>
                <FileUpload onUploadSuccess={handleUploadSuccess} />
              </div>
            </div>
          ) : (
            <DocumentList />
          )}
        </main>

        <footer className="mt-16 py-6 bg-white border-t">
          <div className="max-w-7xl mx-auto px-4 text-center text-gray-600">
            <p>Built with FastAPI, React, LangChain & {'{LLM Provider}'}</p>
            <p className="text-sm mt-1">RAG (Retrieval-Augmented Generation) Application</p>
          </div>
        </footer>
      </div>
    </QueryClientProvider>
  );
}

export default App;
