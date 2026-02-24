import { useEffect, useState } from 'react';
import { settingsAPI } from '../services/api';
import {
  Settings2, Save, RotateCcw, Check, X, Sparkles, MessageSquare, Bot,
} from 'lucide-react';

interface PromptTemplate {
  id: string;
  key: string;
  label: string;
  description: string | null;
  content: string;
  updated_at: string;
}

const ICON_MAP: Record<string, React.ReactNode> = {
  pitch_system: <Bot className="w-5 h-5 text-purple-600" />,
  pitch_user: <Sparkles className="w-5 h-5 text-indigo-600" />,
  classify_system: <MessageSquare className="w-5 h-5 text-green-600" />,
};

export default function Settings() {
  const [prompts, setPrompts] = useState<PromptTemplate[]>([]);
  const [loading, setLoading] = useState(true);
  const [editingKey, setEditingKey] = useState<string | null>(null);
  const [editContent, setEditContent] = useState('');
  const [saving, setSaving] = useState(false);
  const [toast, setToast] = useState<{ type: 'success' | 'error'; msg: string } | null>(null);

  const showToast = (type: 'success' | 'error', msg: string) => {
    setToast({ type, msg });
    setTimeout(() => setToast(null), 3000);
  };

  const fetchPrompts = async () => {
    setLoading(true);
    try {
      const res = await settingsAPI.listPrompts();
      setPrompts(res.data);
    } catch (err) {
      console.error('Failed to load prompts:', err);
      showToast('error', 'Failed to load prompt templates');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { fetchPrompts(); }, []);

  const startEditing = (prompt: PromptTemplate) => {
    setEditingKey(prompt.key);
    setEditContent(prompt.content);
  };

  const cancelEditing = () => {
    setEditingKey(null);
    setEditContent('');
  };

  const handleSave = async (key: string) => {
    setSaving(true);
    try {
      await settingsAPI.updatePrompt(key, editContent);
      setEditingKey(null);
      showToast('success', 'Prompt saved successfully');
      fetchPrompts();
    } catch (err) {
      console.error('Failed to save prompt:', err);
      showToast('error', 'Failed to save prompt');
    } finally {
      setSaving(false);
    }
  };

  const handleReset = async (key: string) => {
    if (!confirm('Reset this prompt to the default? Your changes will be lost.')) return;
    try {
      await settingsAPI.resetPrompt(key);
      setEditingKey(null);
      showToast('success', 'Prompt reset to default');
      fetchPrompts();
    } catch (err) {
      console.error('Failed to reset prompt:', err);
      showToast('error', 'Failed to reset prompt');
    }
  };

  return (
    <div>
      {/* Toast */}
      {toast && (
        <div className={`fixed top-4 right-4 z-50 px-4 py-3 rounded-lg shadow-lg text-sm font-medium flex items-center gap-2 ${
          toast.type === 'success' ? 'bg-green-600 text-white' : 'bg-red-600 text-white'
        }`}>
          {toast.type === 'success' ? <Check className="w-4 h-4" /> : <X className="w-4 h-4" />}
          {toast.msg}
        </div>
      )}

      {/* Header */}
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-gray-900 flex items-center gap-2">
          <Settings2 className="w-6 h-6" /> Settings
        </h1>
        <p className="text-gray-500 mt-1">
          Configure AI prompts used for pitch generation and reply classification.
          Changes take effect immediately.
        </p>
      </div>

      {/* Prompt hint */}
      <div className="bg-indigo-50 border border-indigo-200 rounded-xl p-4 mb-6">
        <h3 className="text-sm font-semibold text-indigo-800 mb-1">💡 How Prompts Work</h3>
        <p className="text-sm text-indigo-700">
          <strong>System prompts</strong> set the AI's behaviour and personality.{' '}
          <strong>User prompt templates</strong> contain <code className="bg-indigo-100 px-1 rounded">{'{placeholders}'}</code> that get filled with real lead and campaign data.
          Available placeholders: <code className="bg-indigo-100 px-1 rounded">{'{name}'}</code>,{' '}
          <code className="bg-indigo-100 px-1 rounded">{'{company}'}</code>,{' '}
          <code className="bg-indigo-100 px-1 rounded">{'{role}'}</code>,{' '}
          <code className="bg-indigo-100 px-1 rounded">{'{location}'}</code>,{' '}
          <code className="bg-indigo-100 px-1 rounded">{'{website}'}</code>,{' '}
          <code className="bg-indigo-100 px-1 rounded">{'{target_industry}'}</code>,{' '}
          <code className="bg-indigo-100 px-1 rounded">{'{target_role}'}</code>,{' '}
          <code className="bg-indigo-100 px-1 rounded">{'{pitch_template}'}</code>.
        </p>
      </div>

      {/* Prompts */}
      {loading ? (
        <div className="flex items-center justify-center h-64">
          <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-indigo-600"></div>
        </div>
      ) : (
        <div className="space-y-4">
          {prompts.map((prompt) => {
            const isEditing = editingKey === prompt.key;
            return (
              <div
                key={prompt.key}
                className={`bg-white rounded-xl border ${
                  isEditing ? 'border-indigo-300 ring-2 ring-indigo-100' : 'border-gray-200'
                } overflow-hidden`}
              >
                {/* Card header */}
                <div className="flex items-center justify-between px-5 py-4 border-b border-gray-100">
                  <div className="flex items-center gap-3">
                    {ICON_MAP[prompt.key] || <Settings2 className="w-5 h-5 text-gray-400" />}
                    <div>
                      <h3 className="text-sm font-semibold text-gray-900">{prompt.label}</h3>
                      {prompt.description && (
                        <p className="text-xs text-gray-500 mt-0.5">{prompt.description}</p>
                      )}
                    </div>
                  </div>
                  <div className="flex gap-2">
                    {!isEditing ? (
                      <>
                        <button
                          onClick={() => startEditing(prompt)}
                          className="px-3 py-1.5 text-xs font-medium text-indigo-600 bg-indigo-50 hover:bg-indigo-100 rounded-lg transition-colors"
                        >
                          Edit
                        </button>
                        <button
                          onClick={() => handleReset(prompt.key)}
                          className="p-1.5 text-gray-400 hover:text-orange-600 hover:bg-orange-50 rounded-lg transition-colors"
                          title="Reset to default"
                        >
                          <RotateCcw className="w-4 h-4" />
                        </button>
                      </>
                    ) : (
                      <>
                        <button
                          onClick={() => handleSave(prompt.key)}
                          disabled={saving}
                          className="px-3 py-1.5 text-xs font-medium text-white bg-indigo-600 hover:bg-indigo-700 rounded-lg transition-colors disabled:opacity-50 flex items-center gap-1"
                        >
                          <Save className="w-3.5 h-3.5" /> Save
                        </button>
                        <button
                          onClick={cancelEditing}
                          className="px-3 py-1.5 text-xs font-medium text-gray-600 bg-gray-100 hover:bg-gray-200 rounded-lg transition-colors"
                        >
                          Cancel
                        </button>
                      </>
                    )}
                  </div>
                </div>

                {/* Content */}
                <div className="p-5">
                  {isEditing ? (
                    <textarea
                      value={editContent}
                      onChange={(e) => setEditContent(e.target.value)}
                      className="w-full min-h-[200px] p-3 text-sm font-mono bg-gray-50 border border-gray-200 rounded-lg resize-y focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500"
                      spellCheck={false}
                    />
                  ) : (
                    <pre className="text-sm text-gray-700 bg-gray-50 rounded-lg p-3 whitespace-pre-wrap font-mono overflow-auto max-h-48">
                      {prompt.content}
                    </pre>
                  )}
                  <p className="text-xs text-gray-400 mt-2">
                    Last updated: {new Date(prompt.updated_at).toLocaleString()}
                  </p>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
