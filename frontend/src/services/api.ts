import axios from 'axios';

const api = axios.create({
  baseURL: '/api',
  headers: {
    'Content-Type': 'application/json',
  },
});

// Request interceptor to add auth token
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('access_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// Response interceptor to handle 401 and refresh token
api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config;

    if (error.response?.status === 401 && !originalRequest._retry) {
      originalRequest._retry = true;

      const refreshToken = localStorage.getItem('refresh_token');
      if (refreshToken) {
        try {
          const res = await axios.post('/api/auth/refresh', {
            refresh_token: refreshToken,
          });
          const { access_token, refresh_token } = res.data;
          localStorage.setItem('access_token', access_token);
          localStorage.setItem('refresh_token', refresh_token);
          originalRequest.headers.Authorization = `Bearer ${access_token}`;
          return api(originalRequest);
        } catch {
          localStorage.removeItem('access_token');
          localStorage.removeItem('refresh_token');
          window.location.href = '/login';
        }
      } else {
        window.location.href = '/login';
      }
    }

    return Promise.reject(error);
  }
);

export default api;

// ====== Auth ======
export const authAPI = {
  register: (data: { name: string; email: string; password: string }) =>
    api.post('/auth/register', data),
  login: (data: { email: string; password: string }) =>
    api.post('/auth/login', data),
  me: () => api.get('/auth/me'),
};

// ====== Leads ======
export const leadsAPI = {
  list: (params?: { page?: number; per_page?: number; status?: string; source?: string; search?: string }) =>
    api.get('/leads', { params }),
  create: (data: Record<string, unknown>) => api.post('/leads', data),
  get: (id: string) => api.get(`/leads/${id}`),
  update: (id: string, data: Record<string, unknown>) => api.patch(`/leads/${id}`, data),
  delete: (id: string) => api.delete(`/leads/${id}`),
  importCSV: (file: File) => {
    const formData = new FormData();
    formData.append('file', file);
    return api.post('/leads/import/csv', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
  },
  search: (query: Record<string, unknown>) => api.post('/leads/search', query),
};

// ====== Campaigns ======
export const campaignsAPI = {
  list: (params?: { status?: string }) => api.get('/campaigns', { params }),
  create: (data: Record<string, unknown>) => api.post('/campaigns', data),
  get: (id: string) => api.get(`/campaigns/${id}`),
  update: (id: string, data: Record<string, unknown>) => api.patch(`/campaigns/${id}`, data),
  delete: (id: string) => api.delete(`/campaigns/${id}`),
  generatePitch: (data: { lead_id: string; campaign_id: string; provider?: string }) =>
    api.post('/campaigns/generate-pitch', data),
};

// ====== Outreach ======
export const outreachAPI = {
  send: (data: { campaign_id: string; lead_id: string; channel?: string; content: string }) =>
    api.post('/outreach/send', data),
  launch: (campaignId: string, leadIds?: string[]) =>
    api.post(`/outreach/launch/${campaignId}`, leadIds),
  messages: (campaignId: string) => api.get(`/outreach/messages/${campaignId}`),
  classifyReply: (data: { reply_text: string; provider?: string }) =>
    api.post('/outreach/classify-reply', data),
};

// ====== Dashboard ======
export const dashboardAPI = {
  stats: () => api.get('/outreach/dashboard/stats'),
  leadsByStatus: () => api.get('/outreach/dashboard/leads-by-status'),
  campaignPerformance: () => api.get('/outreach/dashboard/campaign-performance'),
};

// ====== Settings / Prompts ======
export const settingsAPI = {
  listPrompts: () => api.get('/settings/prompts'),
  getPrompt: (key: string) => api.get(`/settings/prompts/${key}`),
  updatePrompt: (key: string, content: string) => api.put(`/settings/prompts/${key}`, { content }),
  resetPrompt: (key: string) => api.post(`/settings/prompts/${key}/reset`),
};
