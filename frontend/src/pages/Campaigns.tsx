import { useEffect, useState } from 'react';
import { campaignsAPI, outreachAPI, leadsAPI } from '../services/api';
import {
  Plus, Play, Pause, Eye, Trash2, Sparkles, Send, ArrowLeft,
} from 'lucide-react';

interface Campaign {
  id: string;
  name: string;
  target_industry: string | null;
  target_role: string | null;
  target_location: string | null;
  pitch_template: string | null;
  status: string;
  total_messages: number;
  sent_count: number;
  replied_count: number;
  interested_count: number;
  created_at: string;
}

interface Message {
  id: string;
  lead_id: string;
  channel: string;
  content: string;
  reply: string | null;
  reply_status: string | null;
  sent_at: string;
  replied_at: string | null;
}

interface Lead {
  id: string;
  name: string;
  email: string | null;
  company: string | null;
}

const STATUS_STYLES: Record<string, string> = {
  draft: 'bg-gray-100 text-gray-700',
  active: 'bg-green-100 text-green-700',
  paused: 'bg-yellow-100 text-yellow-700',
  completed: 'bg-blue-100 text-blue-700',
};

export default function Campaigns() {
  const [campaigns, setCampaigns] = useState<Campaign[]>([]);
  const [loading, setLoading] = useState(true);
  const [showCreate, setShowCreate] = useState(false);
  const [selectedCampaign, setSelectedCampaign] = useState<Campaign | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [leads, setLeads] = useState<Lead[]>([]);
  const [generatedPitch, setGeneratedPitch] = useState('');
  const [generating, setGenerating] = useState(false);

  // Create form
  const [form, setForm] = useState({
    name: '', target_industry: '', target_role: '', target_location: '', pitch_template: '',
  });

  const fetchCampaigns = async () => {
    setLoading(true);
    try {
      const res = await campaignsAPI.list();
      setCampaigns(res.data);
    } catch (err) {
      console.error('Failed to fetch campaigns:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { fetchCampaigns(); }, []);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await campaignsAPI.create(form);
      setForm({ name: '', target_industry: '', target_role: '', target_location: '', pitch_template: '' });
      setShowCreate(false);
      fetchCampaigns();
    } catch (err) {
      console.error('Failed to create campaign:', err);
    }
  };

  const handleViewCampaign = async (campaign: Campaign) => {
    setSelectedCampaign(campaign);
    try {
      const [msgRes, leadRes] = await Promise.all([
        outreachAPI.messages(campaign.id),
        leadsAPI.list({ per_page: 100 }),
      ]);
      setMessages(msgRes.data);
      setLeads(leadRes.data.leads);
    } catch (err) {
      console.error('Failed to load campaign details:', err);
    }
  };

  const handleLaunch = async (campaignId: string) => {
    try {
      await outreachAPI.launch(campaignId);
      fetchCampaigns();
    } catch (err) {
      console.error('Failed to launch campaign:', err);
    }
  };

  const handlePause = async (campaignId: string) => {
    try {
      await campaignsAPI.update(campaignId, { status: 'paused' });
      fetchCampaigns();
    } catch (err) {
      console.error('Failed to pause campaign:', err);
    }
  };

  const handleDelete = async (campaignId: string) => {
    if (!confirm('Delete this campaign?')) return;
    try {
      await campaignsAPI.delete(campaignId);
      fetchCampaigns();
    } catch (err) {
      console.error('Failed to delete campaign:', err);
    }
  };

  const handleGeneratePitch = async (leadId: string) => {
    if (!selectedCampaign) return;
    setGenerating(true);
    try {
      const res = await campaignsAPI.generatePitch({
        lead_id: leadId,
        campaign_id: selectedCampaign.id,
        provider: 'openai',
      });
      setGeneratedPitch(res.data.pitch);
    } catch (err) {
      console.error('Failed to generate pitch:', err);
      setGeneratedPitch('Error: Could not generate pitch. Check your API keys.');
    } finally {
      setGenerating(false);
    }
  };

  const handleSendMessage = async (leadId: string, content: string) => {
    if (!selectedCampaign) return;
    try {
      await outreachAPI.send({
        campaign_id: selectedCampaign.id,
        lead_id: leadId,
        channel: 'email',
        content,
      });
      handleViewCampaign(selectedCampaign);
    } catch (err) {
      console.error('Failed to send message:', err);
    }
  };

  // Campaign Detail View
  if (selectedCampaign) {
    return (
      <div>
        <button onClick={() => setSelectedCampaign(null)} className="flex items-center gap-1 text-sm text-gray-500 hover:text-gray-700 mb-4">
          <ArrowLeft className="w-4 h-4" /> Back to campaigns
        </button>

        <div className="flex items-center justify-between mb-6">
          <div>
            <h1 className="text-2xl font-bold text-gray-900">{selectedCampaign.name}</h1>
            <div className="flex items-center gap-3 mt-1 text-sm text-gray-500">
              <span className={`px-2 py-0.5 rounded text-xs font-medium ${STATUS_STYLES[selectedCampaign.status]}`}>
                {selectedCampaign.status}
              </span>
              {selectedCampaign.target_industry && <span>Industry: {selectedCampaign.target_industry}</span>}
              {selectedCampaign.target_role && <span>Role: {selectedCampaign.target_role}</span>}
            </div>
          </div>
          <div className="flex gap-2">
            {selectedCampaign.status === 'draft' && (
              <button onClick={() => handleLaunch(selectedCampaign.id)} className="px-4 py-2 bg-green-600 text-white rounded-lg text-sm hover:bg-green-700 flex items-center gap-2">
                <Play className="w-4 h-4" /> Launch
              </button>
            )}
          </div>
        </div>

        {/* Stats */}
        <div className="grid grid-cols-4 gap-4 mb-6">
          <div className="bg-white rounded-xl border border-gray-200 p-4 text-center">
            <p className="text-2xl font-bold text-gray-900">{selectedCampaign.sent_count}</p>
            <p className="text-sm text-gray-500">Sent</p>
          </div>
          <div className="bg-white rounded-xl border border-gray-200 p-4 text-center">
            <p className="text-2xl font-bold text-gray-900">{selectedCampaign.replied_count}</p>
            <p className="text-sm text-gray-500">Replied</p>
          </div>
          <div className="bg-white rounded-xl border border-gray-200 p-4 text-center">
            <p className="text-2xl font-bold text-gray-900">{selectedCampaign.interested_count}</p>
            <p className="text-sm text-gray-500">Interested</p>
          </div>
          <div className="bg-white rounded-xl border border-gray-200 p-4 text-center">
            <p className="text-2xl font-bold text-gray-900">
              {selectedCampaign.sent_count > 0
                ? `${((selectedCampaign.replied_count / selectedCampaign.sent_count) * 100).toFixed(1)}%`
                : '0%'}
            </p>
            <p className="text-sm text-gray-500">Reply Rate</p>
          </div>
        </div>

        {/* Messages + Lead list side-by-side */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* Messages */}
          <div className="bg-white rounded-xl border border-gray-200 p-6">
            <h3 className="text-lg font-semibold mb-4">Messages ({messages.length})</h3>
            {messages.length === 0 ? (
              <p className="text-gray-400 text-sm">No messages sent yet.</p>
            ) : (
              <div className="space-y-3 max-h-96 overflow-auto">
                {messages.map((msg) => (
                  <div key={msg.id} className="border border-gray-100 rounded-lg p-3">
                    <div className="flex justify-between text-xs text-gray-400 mb-1">
                      <span>{msg.channel}</span>
                      <span>{new Date(msg.sent_at).toLocaleString()}</span>
                    </div>
                    <p className="text-sm text-gray-700 line-clamp-3">{msg.content}</p>
                    {msg.reply && (
                      <div className="mt-2 p-2 bg-green-50 rounded text-sm">
                        <span className="text-xs font-medium text-green-600">Reply ({msg.reply_status}):</span>
                        <p className="text-gray-700">{msg.reply}</p>
                      </div>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* Send to Leads */}
          <div className="bg-white rounded-xl border border-gray-200 p-6">
            <h3 className="text-lg font-semibold mb-4">Send to Leads</h3>
            {generatedPitch && (
              <div className="mb-4 p-3 bg-indigo-50 border border-indigo-200 rounded-lg">
                <p className="text-xs font-medium text-indigo-600 mb-1">Generated Pitch:</p>
                <p className="text-sm text-gray-700 whitespace-pre-wrap">{generatedPitch}</p>
              </div>
            )}
            <div className="space-y-2 max-h-96 overflow-auto">
              {leads.map((lead) => (
                <div key={lead.id} className="flex items-center justify-between border border-gray-100 rounded-lg p-3">
                  <div>
                    <p className="text-sm font-medium text-gray-900">{lead.name}</p>
                    <p className="text-xs text-gray-500">{lead.company} — {lead.email || 'no email'}</p>
                  </div>
                  <div className="flex gap-1">
                    <button
                      onClick={() => handleGeneratePitch(lead.id)}
                      disabled={generating}
                      className="p-1.5 text-purple-600 hover:bg-purple-50 rounded transition-colors"
                      title="Generate AI pitch"
                    >
                      <Sparkles className="w-4 h-4" />
                    </button>
                    {generatedPitch && lead.email && (
                      <button
                        onClick={() => handleSendMessage(lead.id, generatedPitch)}
                        className="p-1.5 text-green-600 hover:bg-green-50 rounded transition-colors"
                        title="Send pitch"
                      >
                        <Send className="w-4 h-4" />
                      </button>
                    )}
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    );
  }

  // Campaign List View
  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Campaigns</h1>
          <p className="text-gray-500 mt-1">{campaigns.length} campaigns</p>
        </div>
        <button
          onClick={() => setShowCreate(true)}
          className="px-4 py-2 bg-indigo-600 text-white rounded-lg hover:bg-indigo-700 text-sm font-medium flex items-center gap-2"
        >
          <Plus className="w-4 h-4" /> New Campaign
        </button>
      </div>

      {loading ? (
        <div className="flex items-center justify-center h-64">
          <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-indigo-600"></div>
        </div>
      ) : campaigns.length === 0 ? (
        <div className="bg-white rounded-xl border border-gray-200 flex flex-col items-center justify-center h-64 text-gray-400">
          <Sparkles className="w-12 h-12 mb-2" />
          <p>No campaigns yet. Create one to start outreach!</p>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {campaigns.map((campaign) => (
            <div key={campaign.id} className="bg-white rounded-xl border border-gray-200 p-5 hover:shadow-md transition-shadow">
              <div className="flex items-start justify-between mb-3">
                <div>
                  <h3 className="font-semibold text-gray-900">{campaign.name}</h3>
                  <span className={`inline-block mt-1 px-2 py-0.5 rounded text-xs font-medium ${STATUS_STYLES[campaign.status]}`}>
                    {campaign.status}
                  </span>
                </div>
                <button onClick={() => handleDelete(campaign.id)} className="text-gray-400 hover:text-red-600">
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>

              {campaign.target_industry && (
                <p className="text-xs text-gray-500 mb-1">Industry: {campaign.target_industry}</p>
              )}
              {campaign.target_role && (
                <p className="text-xs text-gray-500 mb-3">Role: {campaign.target_role}</p>
              )}

              <div className="grid grid-cols-3 gap-2 mb-4 text-center">
                <div className="bg-gray-50 rounded p-2">
                  <p className="text-lg font-bold text-gray-900">{campaign.sent_count}</p>
                  <p className="text-xs text-gray-500">Sent</p>
                </div>
                <div className="bg-gray-50 rounded p-2">
                  <p className="text-lg font-bold text-gray-900">{campaign.replied_count}</p>
                  <p className="text-xs text-gray-500">Replied</p>
                </div>
                <div className="bg-gray-50 rounded p-2">
                  <p className="text-lg font-bold text-green-600">{campaign.interested_count}</p>
                  <p className="text-xs text-gray-500">Interested</p>
                </div>
              </div>

              <div className="flex gap-2">
                <button onClick={() => handleViewCampaign(campaign)} className="flex-1 py-2 text-sm border border-gray-300 rounded-lg hover:bg-gray-50 flex items-center justify-center gap-1">
                  <Eye className="w-3.5 h-3.5" /> View
                </button>
                {campaign.status === 'draft' && (
                  <button onClick={() => handleLaunch(campaign.id)} className="flex-1 py-2 text-sm bg-green-600 text-white rounded-lg hover:bg-green-700 flex items-center justify-center gap-1">
                    <Play className="w-3.5 h-3.5" /> Launch
                  </button>
                )}
                {campaign.status === 'active' && (
                  <button onClick={() => handlePause(campaign.id)} className="flex-1 py-2 text-sm bg-yellow-500 text-white rounded-lg hover:bg-yellow-600 flex items-center justify-center gap-1">
                    <Pause className="w-3.5 h-3.5" /> Pause
                  </button>
                )}
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Create Campaign Modal */}
      {showCreate && (
        <div className="fixed inset-0 bg-black/40 flex items-center justify-center z-50" onClick={() => setShowCreate(false)}>
          <div className="bg-white rounded-2xl p-6 w-full max-w-lg shadow-xl" onClick={(e) => e.stopPropagation()}>
            <h2 className="text-lg font-semibold mb-4">Create New Campaign</h2>
            <form onSubmit={handleCreate} className="space-y-3">
              <input type="text" placeholder="Campaign Name *" required value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm" />
              <input type="text" placeholder="Target Industry (e.g. SaaS, Fintech)" value={form.target_industry} onChange={(e) => setForm({ ...form, target_industry: e.target.value })} className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm" />
              <input type="text" placeholder="Target Role (e.g. CTO, VP Engineering)" value={form.target_role} onChange={(e) => setForm({ ...form, target_role: e.target.value })} className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm" />
              <input type="text" placeholder="Target Location" value={form.target_location} onChange={(e) => setForm({ ...form, target_location: e.target.value })} className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm" />
              <textarea placeholder="Pitch Template / Guidance (AI will personalize this)" value={form.pitch_template} onChange={(e) => setForm({ ...form, pitch_template: e.target.value })} className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm h-24 resize-none" />
              <div className="flex gap-2 pt-2">
                <button type="button" onClick={() => setShowCreate(false)} className="flex-1 py-2 border border-gray-300 rounded-lg text-sm">Cancel</button>
                <button type="submit" className="flex-1 py-2 bg-indigo-600 text-white rounded-lg text-sm hover:bg-indigo-700">Create Campaign</button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
