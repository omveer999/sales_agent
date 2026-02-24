import { useEffect, useState, useRef } from 'react';
import { leadsAPI } from '../services/api';
import {
  Search, Plus, Upload, Trash2, ExternalLink, ChevronLeft, ChevronRight,
  Globe, Linkedin, Users, Mail, Pencil, X, Check, AlertTriangle,
} from 'lucide-react';

interface Lead {
  id: string;
  name: string;
  email: string | null;
  company: string | null;
  role: string | null;
  location: string | null;
  source: string;
  status: string;
  linkedin_url: string | null;
  website: string | null;
  metadata_json: Record<string, unknown> | null;
  created_at: string;
}

const isGenerated = (lead: Lead) =>
  lead.metadata_json?.source === 'generated';

const STATUSES = ['new', 'contacted', 'replied', 'converted', 'lost'] as const;

const STATUS_COLORS: Record<string, string> = {
  new: 'bg-blue-100 text-blue-700 border-blue-200',
  contacted: 'bg-yellow-100 text-yellow-700 border-yellow-200',
  replied: 'bg-purple-100 text-purple-700 border-purple-200',
  converted: 'bg-green-100 text-green-700 border-green-200',
  lost: 'bg-gray-100 text-gray-600 border-gray-200',
};

const SOURCE_COLORS: Record<string, string> = {
  manual: 'bg-gray-100 text-gray-600',
  csv: 'bg-emerald-100 text-emerald-700',
  google: 'bg-blue-100 text-blue-700',
  linkedin: 'bg-sky-100 text-sky-700',
  mock: 'bg-orange-100 text-orange-700',
};

export default function Leads() {
  const [leads, setLeads] = useState<Lead[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [perPage] = useState(20);
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [loading, setLoading] = useState(true);
  const [showAdd, setShowAdd] = useState(false);
  const [showSearch, setShowSearch] = useState(false);
  const [editingLead, setEditingLead] = useState<Lead | null>(null);
  const [toast, setToast] = useState<{ type: 'success' | 'error'; msg: string } | null>(null);
  const fileRef = useRef<HTMLInputElement>(null);

  // New lead form state
  const [newLead, setNewLead] = useState({ name: '', email: '', company: '', role: '', location: '' });

  // Edit lead form state
  const [editForm, setEditForm] = useState({ name: '', email: '', company: '', role: '', location: '', linkedin_url: '', website: '' });

  // Search form state
  const [searchQuery, setSearchQuery] = useState({
    industry: '', location: '', role: '', source: 'google', max_results: 20,
  });

  const showToast = (type: 'success' | 'error', msg: string) => {
    setToast({ type, msg });
    setTimeout(() => setToast(null), 3000);
  };

  const fetchLeads = async () => {
    setLoading(true);
    try {
      const params: Record<string, string | number> = { page, per_page: perPage };
      if (search) params.search = search;
      if (statusFilter) params.status = statusFilter;
      const res = await leadsAPI.list(params);
      setLeads(res.data.leads);
      setTotal(res.data.total);
    } catch (err) {
      console.error('Failed to fetch leads:', err);
      showToast('error', 'Failed to fetch leads');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { fetchLeads(); }, [page, statusFilter]);

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault();
    setPage(1);
    fetchLeads();
  };

  const handleAddLead = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await leadsAPI.create(newLead);
      setNewLead({ name: '', email: '', company: '', role: '', location: '' });
      setShowAdd(false);
      showToast('success', 'Lead added successfully');
      fetchLeads();
    } catch (err) {
      console.error('Failed to add lead:', err);
      showToast('error', 'Failed to add lead');
    }
  };

  const handleCSVImport = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    try {
      const res = await leadsAPI.importCSV(file);
      showToast('success', `Imported ${Array.isArray(res.data) ? res.data.length : 0} leads`);
      fetchLeads();
    } catch (err) {
      console.error('Failed to import CSV:', err);
      showToast('error', 'Failed to import CSV');
    }
    if (fileRef.current) fileRef.current.value = '';
  };

  const handleExternalSearch = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    try {
      const res = await leadsAPI.search(searchQuery);
      const results = Array.isArray(res.data) ? res.data : [];
      const count = results.length;
      const hasGenerated = results.some((l: Lead) => l.metadata_json?.source === 'generated');
      setShowSearch(false);
      if (hasGenerated) {
        showToast('error', `Found ${count} placeholder leads. Configure SERPAPI_API_KEY or GOOGLE_CSE_KEY in .env for real leads.`);
      } else {
        showToast('success', `Found ${count} real leads`);
      }
      fetchLeads();
    } catch (err) {
      console.error('Search failed:', err);
      showToast('error', 'Search failed');
    } finally {
      setLoading(false);
    }
  };

  const handleStatusChange = async (lead: Lead, newStatus: string) => {
    try {
      await leadsAPI.update(lead.id, { status: newStatus });
      setLeads((prev) => prev.map((l) => (l.id === lead.id ? { ...l, status: newStatus } : l)));
      showToast('success', `Status updated to ${newStatus}`);
    } catch (err) {
      console.error('Failed to update status:', err);
      showToast('error', 'Failed to update status');
    }
  };

  const handleDelete = async (id: string) => {
    if (!confirm('Delete this lead?')) return;
    try {
      await leadsAPI.delete(id);
      showToast('success', 'Lead deleted');
      fetchLeads();
    } catch (err) {
      console.error('Failed to delete:', err);
      showToast('error', 'Failed to delete lead');
    }
  };

  const openEditModal = (lead: Lead) => {
    setEditingLead(lead);
    setEditForm({
      name: lead.name,
      email: lead.email || '',
      company: lead.company || '',
      role: lead.role || '',
      location: lead.location || '',
      linkedin_url: lead.linkedin_url || '',
      website: lead.website || '',
    });
  };

  const handleEditLead = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!editingLead) return;
    try {
      await leadsAPI.update(editingLead.id, editForm);
      setEditingLead(null);
      showToast('success', 'Lead updated');
      fetchLeads();
    } catch (err) {
      console.error('Failed to update lead:', err);
      showToast('error', 'Failed to update lead');
    }
  };

  const totalPages = Math.ceil(total / perPage);

  return (
    <div>
      {/* Toast */}
      {toast && (
        <div className={`fixed top-4 right-4 z-50 px-4 py-3 rounded-lg shadow-lg text-sm font-medium flex items-center gap-2 transition-all ${
          toast.type === 'success' ? 'bg-green-600 text-white' : 'bg-red-600 text-white'
        }`}>
          {toast.type === 'success' ? <Check className="w-4 h-4" /> : <X className="w-4 h-4" />}
          {toast.msg}
        </div>
      )}

      {/* Header */}
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Leads</h1>
          <p className="text-gray-500 mt-1">{total} total leads</p>
        </div>
        <div className="flex gap-2">
          <button
            onClick={() => setShowSearch(true)}
            className="px-4 py-2 bg-purple-600 text-white rounded-lg hover:bg-purple-700 text-sm font-medium flex items-center gap-2"
          >
            <Globe className="w-4 h-4" /> Find Leads
          </button>
          <button
            onClick={() => fileRef.current?.click()}
            className="px-4 py-2 bg-white border border-gray-300 text-gray-700 rounded-lg hover:bg-gray-50 text-sm font-medium flex items-center gap-2"
          >
            <Upload className="w-4 h-4" /> Import CSV
          </button>
          <input ref={fileRef} type="file" accept=".csv" className="hidden" onChange={handleCSVImport} />
          <button
            onClick={() => setShowAdd(true)}
            className="px-4 py-2 bg-indigo-600 text-white rounded-lg hover:bg-indigo-700 text-sm font-medium flex items-center gap-2"
          >
            <Plus className="w-4 h-4" /> Add Lead
          </button>
        </div>
      </div>

      {/* Filters */}
      <div className="flex gap-3 mb-4">
        <form onSubmit={handleSearch} className="flex-1 relative">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search leads by name, company, or email..."
            className="w-full pl-10 pr-4 py-2 border border-gray-300 rounded-lg text-sm focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500"
          />
        </form>
        <select
          value={statusFilter}
          onChange={(e) => { setStatusFilter(e.target.value); setPage(1); }}
          className="px-3 py-2 border border-gray-300 rounded-lg text-sm bg-white"
        >
          <option value="">All Status</option>
          <option value="new">New</option>
          <option value="contacted">Contacted</option>
          <option value="replied">Replied</option>
          <option value="converted">Converted</option>
          <option value="lost">Lost</option>
        </select>
      </div>

      {/* Table */}
      <div className="bg-white rounded-xl border border-gray-200 overflow-hidden">
        {loading ? (
          <div className="flex items-center justify-center h-64">
            <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-indigo-600"></div>
          </div>
        ) : leads.length === 0 ? (
          <div className="flex flex-col items-center justify-center h-64 text-gray-400">
            <Users className="w-12 h-12 mb-2" />
            <p className="mb-3">No leads found. Add some or import a CSV!</p>
            <button
              onClick={() => setShowSearch(true)}
              className="px-4 py-2 bg-purple-600 text-white rounded-lg hover:bg-purple-700 text-sm"
            >
              Find Leads
            </button>
          </div>
        ) : (
          <table className="w-full">
            <thead className="bg-gray-50 border-b border-gray-200">
              <tr>
                <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">Name</th>
                <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">Company</th>
                <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">Role</th>
                <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">Email</th>
                <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">Source</th>
                <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">Status</th>
                <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">Links</th>
                <th className="px-4 py-3"></th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              {leads.map((lead) => (
                <tr key={lead.id} className="hover:bg-gray-50 transition-colors">
                  {/* Name - clickable to edit */}
                  <td className="px-4 py-3 text-sm">
                    <button
                      onClick={() => openEditModal(lead)}
                      className="font-medium text-indigo-600 hover:text-indigo-800 hover:underline text-left"
                      title="Click to edit"
                    >
                      {lead.name}
                    </button>
                  </td>

                  {/* Company */}
                  <td className="px-4 py-3 text-sm text-gray-600">{lead.company || '—'}</td>

                  {/* Role */}
                  <td className="px-4 py-3 text-sm text-gray-600">{lead.role || '—'}</td>

                  {/* Email - clickable mailto */}
                  <td className="px-4 py-3 text-sm">
                    {lead.email ? (
                      <a
                        href={`mailto:${lead.email}`}
                        className="text-indigo-600 hover:text-indigo-800 hover:underline flex items-center gap-1"
                        title={`Send email to ${lead.email}`}
                      >
                        <Mail className="w-3.5 h-3.5 flex-shrink-0" />
                        <span className="truncate max-w-[180px]">{lead.email}</span>
                      </a>
                    ) : (
                      <span className="text-gray-400">—</span>
                    )}
                  </td>

                  {/* Source */}
                  <td className="px-4 py-3 text-sm">
                    <div className="flex items-center gap-1">
                      <span className={`px-2 py-0.5 rounded text-xs font-medium ${SOURCE_COLORS[lead.source] || 'bg-gray-100 text-gray-600'}`}>
                        {lead.source}
                      </span>
                      {isGenerated(lead) && (
                        <span title="Placeholder lead — configure a search API key for real data" className="text-amber-500">
                          <AlertTriangle className="w-3.5 h-3.5" />
                        </span>
                      )}
                    </div>
                  </td>

                  {/* Status - inline editable dropdown */}
                  <td className="px-4 py-3 text-sm">
                    <select
                      value={lead.status}
                      onChange={(e) => handleStatusChange(lead, e.target.value)}
                      className={`px-2 py-0.5 rounded text-xs font-medium border cursor-pointer focus:ring-2 focus:ring-indigo-500 ${
                        STATUS_COLORS[lead.status] || 'bg-gray-100 border-gray-200'
                      }`}
                    >
                      {STATUSES.map((s) => (
                        <option key={s} value={s}>{s.charAt(0).toUpperCase() + s.slice(1)}</option>
                      ))}
                    </select>
                  </td>

                  {/* Links */}
                  <td className="px-4 py-3 text-sm">
                    <div className="flex gap-1.5">
                      {lead.linkedin_url && (
                        <a
                          href={lead.linkedin_url}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="text-blue-500 hover:text-blue-700 p-1 hover:bg-blue-50 rounded transition-colors"
                          title="LinkedIn Profile"
                        >
                          <Linkedin className="w-4 h-4" />
                        </a>
                      )}
                      {lead.website && (
                        <a
                          href={lead.website}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="text-gray-400 hover:text-gray-600 p-1 hover:bg-gray-50 rounded transition-colors"
                          title="Website"
                        >
                          <ExternalLink className="w-4 h-4" />
                        </a>
                      )}
                    </div>
                  </td>

                  {/* Actions */}
                  <td className="px-4 py-3 text-right">
                    <div className="flex gap-1 justify-end">
                      <button
                        onClick={() => openEditModal(lead)}
                        className="text-gray-400 hover:text-indigo-600 transition-colors p-1 hover:bg-indigo-50 rounded"
                        title="Edit lead"
                      >
                        <Pencil className="w-4 h-4" />
                      </button>
                      <button
                        onClick={() => handleDelete(lead.id)}
                        className="text-gray-400 hover:text-red-600 transition-colors p-1 hover:bg-red-50 rounded"
                        title="Delete lead"
                      >
                        <Trash2 className="w-4 h-4" />
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}

        {/* Pagination */}
        {totalPages > 1 && (
          <div className="flex items-center justify-between px-4 py-3 border-t border-gray-200 bg-gray-50">
            <span className="text-sm text-gray-500">
              Page {page} of {totalPages} ({total} leads)
            </span>
            <div className="flex gap-2">
              <button
                onClick={() => setPage((p) => Math.max(1, p - 1))}
                disabled={page === 1}
                className="px-3 py-1 border border-gray-300 rounded text-sm disabled:opacity-50 hover:bg-white"
              >
                <ChevronLeft className="w-4 h-4" />
              </button>
              <button
                onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
                disabled={page === totalPages}
                className="px-3 py-1 border border-gray-300 rounded text-sm disabled:opacity-50 hover:bg-white"
              >
                <ChevronRight className="w-4 h-4" />
              </button>
            </div>
          </div>
        )}
      </div>

      {/* Add Lead Modal */}
      {showAdd && (
        <div className="fixed inset-0 bg-black/40 flex items-center justify-center z-50" onClick={() => setShowAdd(false)}>
          <div className="bg-white rounded-2xl p-6 w-full max-w-md shadow-xl" onClick={(e) => e.stopPropagation()}>
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-lg font-semibold">Add New Lead</h2>
              <button onClick={() => setShowAdd(false)} className="text-gray-400 hover:text-gray-600"><X className="w-5 h-5" /></button>
            </div>
            <form onSubmit={handleAddLead} className="space-y-3">
              <input type="text" placeholder="Name *" required value={newLead.name} onChange={(e) => setNewLead({ ...newLead, name: e.target.value })} className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500" />
              <input type="email" placeholder="Email" value={newLead.email} onChange={(e) => setNewLead({ ...newLead, email: e.target.value })} className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500" />
              <input type="text" placeholder="Company" value={newLead.company} onChange={(e) => setNewLead({ ...newLead, company: e.target.value })} className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500" />
              <input type="text" placeholder="Role" value={newLead.role} onChange={(e) => setNewLead({ ...newLead, role: e.target.value })} className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500" />
              <input type="text" placeholder="Location" value={newLead.location} onChange={(e) => setNewLead({ ...newLead, location: e.target.value })} className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500" />
              <div className="flex gap-2 pt-2">
                <button type="button" onClick={() => setShowAdd(false)} className="flex-1 py-2 border border-gray-300 rounded-lg text-sm hover:bg-gray-50">Cancel</button>
                <button type="submit" className="flex-1 py-2 bg-indigo-600 text-white rounded-lg text-sm hover:bg-indigo-700">Add Lead</button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Edit Lead Modal */}
      {editingLead && (
        <div className="fixed inset-0 bg-black/40 flex items-center justify-center z-50" onClick={() => setEditingLead(null)}>
          <div className="bg-white rounded-2xl p-6 w-full max-w-md shadow-xl" onClick={(e) => e.stopPropagation()}>
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-lg font-semibold">Edit Lead</h2>
              <button onClick={() => setEditingLead(null)} className="text-gray-400 hover:text-gray-600"><X className="w-5 h-5" /></button>
            </div>
            <form onSubmit={handleEditLead} className="space-y-3">
              <div>
                <label className="block text-xs font-medium text-gray-500 mb-1">Name *</label>
                <input type="text" required value={editForm.name} onChange={(e) => setEditForm({ ...editForm, name: e.target.value })} className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500" />
              </div>
              <div>
                <label className="block text-xs font-medium text-gray-500 mb-1">Email</label>
                <input type="email" value={editForm.email} onChange={(e) => setEditForm({ ...editForm, email: e.target.value })} className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500" />
              </div>
              <div>
                <label className="block text-xs font-medium text-gray-500 mb-1">Company</label>
                <input type="text" value={editForm.company} onChange={(e) => setEditForm({ ...editForm, company: e.target.value })} className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500" />
              </div>
              <div>
                <label className="block text-xs font-medium text-gray-500 mb-1">Role</label>
                <input type="text" value={editForm.role} onChange={(e) => setEditForm({ ...editForm, role: e.target.value })} className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500" />
              </div>
              <div>
                <label className="block text-xs font-medium text-gray-500 mb-1">Location</label>
                <input type="text" value={editForm.location} onChange={(e) => setEditForm({ ...editForm, location: e.target.value })} className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500" />
              </div>
              <div>
                <label className="block text-xs font-medium text-gray-500 mb-1">LinkedIn URL</label>
                <input type="url" value={editForm.linkedin_url} onChange={(e) => setEditForm({ ...editForm, linkedin_url: e.target.value })} placeholder="https://linkedin.com/in/..." className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500" />
              </div>
              <div>
                <label className="block text-xs font-medium text-gray-500 mb-1">Website</label>
                <input type="url" value={editForm.website} onChange={(e) => setEditForm({ ...editForm, website: e.target.value })} placeholder="https://..." className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500" />
              </div>
              <div className="flex gap-2 pt-2">
                <button type="button" onClick={() => setEditingLead(null)} className="flex-1 py-2 border border-gray-300 rounded-lg text-sm hover:bg-gray-50">Cancel</button>
                <button type="submit" className="flex-1 py-2 bg-indigo-600 text-white rounded-lg text-sm hover:bg-indigo-700">Save Changes</button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* External Search Modal */}
      {showSearch && (
        <div className="fixed inset-0 bg-black/40 flex items-center justify-center z-50" onClick={() => setShowSearch(false)}>
          <div className="bg-white rounded-2xl p-6 w-full max-w-md shadow-xl" onClick={(e) => e.stopPropagation()}>
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-lg font-semibold">Find Leads</h2>
              <button onClick={() => setShowSearch(false)} className="text-gray-400 hover:text-gray-600"><X className="w-5 h-5" /></button>
            </div>
            <form onSubmit={handleExternalSearch} className="space-y-3">
              <div>
                <label className="block text-xs font-medium text-gray-500 mb-1">Source</label>
                <select
                  value={searchQuery.source}
                  onChange={(e) => setSearchQuery({ ...searchQuery, source: e.target.value })}
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm bg-white focus:ring-2 focus:ring-purple-500"
                >
                  <option value="google">Google Search (API key required)</option>
                  <option value="mock">Mock Data (Demo)</option>
                  <option value="linkedin">LinkedIn (requires Playwright)</option>
                </select>
                {searchQuery.source === 'google' && (
                  <p className="text-xs text-amber-600 bg-amber-50 p-2 rounded-lg mt-1 flex items-start gap-1.5">
                    <AlertTriangle className="w-3.5 h-3.5 mt-0.5 flex-shrink-0" />
                    <span>Requires <strong>SERPAPI_API_KEY</strong> or <strong>GOOGLE_CSE_KEY</strong> in <code>.env</code>. Without an API key, placeholder leads will be generated (no real links).</span>
                  </p>
                )}
              </div>
              <input type="text" placeholder="Industry (e.g. SaaS, Fintech)" value={searchQuery.industry} onChange={(e) => setSearchQuery({ ...searchQuery, industry: e.target.value })} className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm focus:ring-2 focus:ring-purple-500" />
              <input type="text" placeholder="Role (e.g. CTO, VP Engineering)" value={searchQuery.role} onChange={(e) => setSearchQuery({ ...searchQuery, role: e.target.value })} className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm focus:ring-2 focus:ring-purple-500" />
              <input type="text" placeholder="Location (e.g. Bangalore, USA)" value={searchQuery.location} onChange={(e) => setSearchQuery({ ...searchQuery, location: e.target.value })} className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm focus:ring-2 focus:ring-purple-500" />
              <input type="number" placeholder="Max Results" value={searchQuery.max_results} onChange={(e) => setSearchQuery({ ...searchQuery, max_results: parseInt(e.target.value) || 20 })} className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm focus:ring-2 focus:ring-purple-500" min={1} max={50} />
              <div className="flex gap-2 pt-2">
                <button type="button" onClick={() => setShowSearch(false)} className="flex-1 py-2 border border-gray-300 rounded-lg text-sm hover:bg-gray-50">Cancel</button>
                <button type="submit" disabled={loading} className="flex-1 py-2 bg-purple-600 text-white rounded-lg text-sm hover:bg-purple-700 disabled:opacity-50 flex items-center justify-center gap-2">
                  {loading && <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-white" />}
                  Search
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
