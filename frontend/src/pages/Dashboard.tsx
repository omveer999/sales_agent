import { useEffect, useState } from 'react';
import { dashboardAPI } from '../services/api';
import { Users, Megaphone, Mail, MessageSquare, ThumbsUp, TrendingUp } from 'lucide-react';
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
  PieChart, Pie, Cell,
} from 'recharts';

interface Stats {
  total_leads: number;
  total_campaigns: number;
  total_messages_sent: number;
  total_replies: number;
  interested_count: number;
  conversion_rate: number;
}

interface LeadStatus {
  status: string;
  count: number;
}

interface CampaignPerf {
  campaign_name: string;
  sent: number;
  replied: number;
  interested: number;
  reply_rate: number;
}

const COLORS = ['#6366f1', '#8b5cf6', '#ec4899', '#f59e0b', '#10b981'];

export default function Dashboard() {
  const [stats, setStats] = useState<Stats | null>(null);
  const [leadsByStatus, setLeadsByStatus] = useState<LeadStatus[]>([]);
  const [campaignPerf, setCampaignPerf] = useState<CampaignPerf[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchData = async () => {
      try {
        const [statsRes, leadsRes, perfRes] = await Promise.all([
          dashboardAPI.stats(),
          dashboardAPI.leadsByStatus(),
          dashboardAPI.campaignPerformance(),
        ]);
        setStats(statsRes.data);
        setLeadsByStatus(leadsRes.data);
        setCampaignPerf(perfRes.data);
      } catch (err) {
        console.error('Failed to load dashboard:', err);
      } finally {
        setLoading(false);
      }
    };
    fetchData();
  }, []);

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-indigo-600"></div>
      </div>
    );
  }

  const statCards = [
    { label: 'Total Leads', value: stats?.total_leads || 0, icon: Users, color: 'bg-blue-500' },
    { label: 'Campaigns', value: stats?.total_campaigns || 0, icon: Megaphone, color: 'bg-purple-500' },
    { label: 'Emails Sent', value: stats?.total_messages_sent || 0, icon: Mail, color: 'bg-indigo-500' },
    { label: 'Replies', value: stats?.total_replies || 0, icon: MessageSquare, color: 'bg-pink-500' },
    { label: 'Interested', value: stats?.interested_count || 0, icon: ThumbsUp, color: 'bg-green-500' },
    { label: 'Conversion', value: `${stats?.conversion_rate || 0}%`, icon: TrendingUp, color: 'bg-amber-500' },
  ];

  return (
    <div>
      <div className="mb-8">
        <h1 className="text-2xl font-bold text-gray-900">Dashboard</h1>
        <p className="text-gray-500 mt-1">Overview of your lead generation performance</p>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6 gap-4 mb-8">
        {statCards.map(({ label, value, icon: Icon, color }) => (
          <div key={label} className="bg-white rounded-xl border border-gray-200 p-5">
            <div className="flex items-center justify-between mb-3">
              <span className="text-sm text-gray-500">{label}</span>
              <div className={`${color} p-2 rounded-lg`}>
                <Icon className="w-4 h-4 text-white" />
              </div>
            </div>
            <p className="text-2xl font-bold text-gray-900">{value}</p>
          </div>
        ))}
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Leads by Status */}
        <div className="bg-white rounded-xl border border-gray-200 p-6">
          <h3 className="text-lg font-semibold text-gray-900 mb-4">Leads by Status</h3>
          {leadsByStatus.length > 0 ? (
            <ResponsiveContainer width="100%" height={300}>
              <PieChart>
                <Pie
                  data={leadsByStatus}
                  dataKey="count"
                  nameKey="status"
                  cx="50%"
                  cy="50%"
                  outerRadius={100}
                  label={({ status, count }) => `${status} (${count})`}
                >
                  {leadsByStatus.map((_, index) => (
                    <Cell key={index} fill={COLORS[index % COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
          ) : (
            <div className="flex items-center justify-center h-64 text-gray-400">
              No lead data yet. Import some leads to get started!
            </div>
          )}
        </div>

        {/* Campaign Performance */}
        <div className="bg-white rounded-xl border border-gray-200 p-6">
          <h3 className="text-lg font-semibold text-gray-900 mb-4">Campaign Performance</h3>
          {campaignPerf.length > 0 ? (
            <ResponsiveContainer width="100%" height={300}>
              <BarChart data={campaignPerf}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="campaign_name" tick={{ fontSize: 12 }} />
                <YAxis />
                <Tooltip />
                <Bar dataKey="sent" fill="#6366f1" name="Sent" />
                <Bar dataKey="replied" fill="#8b5cf6" name="Replied" />
                <Bar dataKey="interested" fill="#10b981" name="Interested" />
              </BarChart>
            </ResponsiveContainer>
          ) : (
            <div className="flex items-center justify-center h-64 text-gray-400">
              No campaigns yet. Create one to see performance data!
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
