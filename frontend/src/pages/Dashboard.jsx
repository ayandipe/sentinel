import { useQuery } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import apiClient from '../api/client'
import {
  AlertTriangle, CheckCircle, TrendingUp, BarChart3, MapPin, RefreshCw,
  ArrowUpRight, ArrowDownRight, Activity
} from 'lucide-react'
import {
  LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip,
  ResponsiveContainer, BarChart, Bar, Legend,
} from 'recharts'

// ---- Local date formatter ----
function timeAgo(date) {
  const d = new Date(date)
  if (isNaN(d.getTime())) return '—'
  const diffMin = Math.floor((Date.now() - d.getTime()) / 60000)
  if (diffMin < 1) return 'just now'
  if (diffMin < 60) return `${diffMin} min ago`
  const diffHr = Math.floor(diffMin / 60)
  if (diffHr < 24) return `${diffHr} hr ago`
  return `${Math.floor(diffHr / 24)}d ago`
}

const riskColors = {
  CRITICAL: 'bg-red-100 text-red-700 border-red-200',
  HIGH: 'bg-orange-100 text-orange-700 border-orange-200',
  MEDIUM: 'bg-yellow-100 text-yellow-700 border-yellow-200',
  LOW: 'bg-green-100 text-green-700 border-green-200',
}

export default function Dashboard() {
  // ---- Fetch dashboard stats ----
  const { data: stats, isLoading: statsLoading, refetch } = useQuery({
    queryKey: ['dashboard-stats'],
    queryFn: () => apiClient.get('/dashboard/stats').then(r => r.data),
    refetchInterval: 10_000,  // auto-refresh every 10s
  })

  // ---- Fetch 7-day trends ----
  const { data: trends } = useQuery({
    queryKey: ['dashboard-trends'],
    queryFn: () => apiClient.get('/dashboard/trends?days=7').then(r => r.data),
  })

  // ---- Fetch recent alerts ----
  const { data: recentAlerts } = useQuery({
    queryKey: ['dashboard-recent-alerts'],
    queryFn: () => apiClient.get('/dashboard/recent-alerts?limit=5').then(r => r.data),
    refetchInterval: 10_000,
  })

  // ---- Build stat cards from live data ----
  const statCards = [
    {
      name: "Today's Alerts",
      value: stats?.todays_alerts?.value ?? '—',
      change: stats?.todays_alerts?.change_pct ? `+${stats.todays_alerts.change_pct}%` : '',
      trend: 'up',
      icon: AlertTriangle,
      color: 'bg-red-500',
    },
    {
      name: 'False Positive Rate',
      value: stats?.false_positive_rate?.value != null
        ? `${stats.false_positive_rate.value}%`
        : '—',
      change: stats?.false_positive_rate?.change_pct
        ? `${stats.false_positive_rate.change_pct}%`
        : '',
      trend: 'down',
      icon: CheckCircle,
      color: 'bg-green-500',
    },
    {
      name: 'Model Health',
      value: stats?.model_health?.value ?? '—',
      change: stats?.model_health?.subtitle ?? '',
      trend: 'neutral',
      icon: BarChart3,
      color: 'bg-blue-500',
    },
    {
      name: 'Fraud Prevented',
      value: stats?.fraud_prevented?.value != null
        ? `₦${stats.fraud_prevented.value}M`
        : '—',
      change: stats?.fraud_prevented?.change_value
        ? `+₦${stats.fraud_prevented.change_value}M`
        : '',
      trend: 'up',
      icon: TrendingUp,
      color: 'bg-red-600',
    },
  ]

  const alerts = recentAlerts?.alerts || []

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Dashboard</h1>
          <p className="text-gray-500">
            Overview of AML monitoring and compliance status
          </p>
        </div>
        <button
          onClick={() => refetch()}
          className="inline-flex items-center gap-2 px-4 py-2 text-sm font-medium text-gray-700 bg-white border border-gray-300 rounded-lg hover:bg-gray-50"
        >
          <RefreshCw className="w-4 h-4" />
          Refresh
        </button>
      </div>

      {/* Stat cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        {statCards.map((stat) => (
          <div
            key={stat.name}
            className="bg-white rounded-lg border border-gray-200 p-6 hover:shadow-sm transition"
          >
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm font-medium text-gray-500">{stat.name}</p>
                <p className="text-2xl font-bold text-gray-900 mt-1">
                  {statsLoading ? '...' : stat.value}
                </p>
                <p className={`text-xs mt-1 flex items-center gap-1 ${
                  stat.trend === 'up' ? 'text-green-600' :
                  stat.trend === 'down' ? 'text-red-600' : 'text-gray-500'
                }`}>
                  {stat.trend === 'up' && <ArrowUpRight className="w-3 h-3" />}
                  {stat.trend === 'down' && <ArrowDownRight className="w-3 h-3" />}
                  {stat.change}
                </p>
              </div>
              <div className={`p-3 rounded-lg ${stat.color}`}>
                <stat.icon className="w-6 h-6 text-white" />
              </div>
            </div>
          </div>
        ))}
      </div>

      {/* Summary banner */}
      {stats?.summary && (
        <div className="bg-gray-50 border border-gray-200 rounded-lg px-6 py-3 flex items-center justify-between text-sm">
          <div className="flex items-center gap-6">
            <span className="text-gray-600">
              <strong className="text-gray-900">{stats.summary.total_alerts}</strong> total alerts
            </span>
            <span className="text-gray-600">
              <strong className="text-red-600">{stats.summary.critical_alerts}</strong> critical
            </span>
            <span className="text-gray-600">
              <strong className="text-orange-600">{stats.summary.high_alerts}</strong> high
            </span>
            <span className="text-gray-600">
              <strong className="text-blue-600">{stats.summary.open_alerts}</strong> open
            </span>
          </div>
          <span className="text-xs text-gray-400">
            AUC {stats.summary.auc_roc} · {stats.summary.model_version}
          </span>
        </div>
      )}

      {/* Charts row */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Alert Trends chart */}
        <div className="bg-white rounded-lg border border-gray-200 p-6">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-lg font-semibold text-gray-900">Alert Trends (7 days)</h2>
            <Activity className="w-5 h-5 text-gray-400" />
          </div>
          <div className="h-64">
            {trends?.trends ? (
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={trends.trends}>
                  <CartesianGrid strokeDasharray="3 3" opacity={0.3} />
                  <XAxis dataKey="day" tick={{ fontSize: 12 }} />
                  <YAxis tick={{ fontSize: 12 }} />
                  <Tooltip />
                  <Legend />
                  <Line
                    type="monotone"
                    dataKey="alerts"
                    stroke="#dc2626"
                    strokeWidth={2}
                    name="Total"
                  />
                  <Line
                    type="monotone"
                    dataKey="critical"
                    stroke="#ea580c"
                    strokeWidth={2}
                    name="Critical"
                    strokeDasharray="5 3"
                  />
                </LineChart>
              </ResponsiveContainer>
            ) : (
              <div className="h-full flex items-center justify-center text-gray-400 text-sm">
                Loading trends...
              </div>
            )}
          </div>
        </div>

        {/* Risk Distribution chart */}
        <div className="bg-white rounded-lg border border-gray-200 p-6">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-lg font-semibold text-gray-900">Risk Distribution</h2>
            <BarChart3 className="w-5 h-5 text-gray-400" />
          </div>
          <div className="h-64">
            {stats?.summary ? (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart
                  data={[
                    { name: 'Critical', count: stats.summary.critical_alerts, fill: '#dc2626' },
                    { name: 'High', count: stats.summary.high_alerts, fill: '#ea580c' },
                    { name: 'Medium', count: Math.max(1, stats.summary.total_alerts - stats.summary.critical_alerts - stats.summary.high_alerts), fill: '#eab308' },
                    { name: 'Low', count: 0, fill: '#16a34a' },
                  ]}
                  margin={{ top: 5, right: 20, left: 0, bottom: 5 }}
                >
                  <CartesianGrid strokeDasharray="3 3" opacity={0.3} />
                  <XAxis dataKey="name" tick={{ fontSize: 12 }} />
                  <YAxis tick={{ fontSize: 12 }} />
                  <Tooltip />
                  <Bar dataKey="count" radius={[4, 4, 0, 0]}>
                    {[
                      { fill: '#dc2626' },
                      { fill: '#ea580c' },
                      { fill: '#eab308' },
                      { fill: '#16a34a' },
                    ].map((entry, index) => (
                      <rect key={index} fill={entry.fill} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            ) : (
              <div className="h-full flex items-center justify-center text-gray-400 text-sm">
                Loading distribution...
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Recent alerts */}
      <div className="bg-white rounded-lg border border-gray-200 p-6">
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-lg font-semibold text-gray-900">Recent High-Risk Alerts</h2>
          <Link
            to="/alerts"
            className="text-sm text-red-600 hover:text-red-800 font-medium"
          >
            View all →
          </Link>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full">
            <thead>
              <tr className="text-left text-sm text-gray-500 border-b border-gray-200">
                <th className="pb-3 font-medium">Alert ID</th>
                <th className="pb-3 font-medium">Customer</th>
                <th className="pb-3 font-medium">Summary</th>
                <th className="pb-3 font-medium">Risk</th>
                <th className="pb-3 font-medium">Status</th>
                <th className="pb-3 font-medium">Time</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              {alerts.length === 0 ? (
                <tr>
                  <td colSpan={6} className="py-8 text-center text-gray-500 text-sm">
                    No alerts yet. Run a suspicious transaction in the{' '}
                    <Link to="/score" className="text-red-600 hover:underline font-medium">
                      Score Tester
                    </Link>{' '}
                    to generate alerts.
                  </td>
                </tr>
              ) : (
                alerts.map((alert) => (
                  <tr key={alert.alert_id} className="hover:bg-gray-50">
                    <td className="py-3 font-mono text-sm text-gray-900">
                      {alert.alert_id}
                    </td>
                    <td className="py-3 font-mono text-sm text-gray-600">
                      {alert.customer_id}
                    </td>
                    <td className="py-3 text-sm text-gray-700 max-w-md truncate">
                      {alert.summary}
                    </td>
                    <td className="py-3">
                      <span className={`inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium border ${riskColors[alert.risk_level] || 'bg-gray-100 text-gray-700'}`}>
                        {alert.risk_level} · {((alert.risk_score || 0) * 100).toFixed(0)}%
                      </span>
                    </td>
                    <td className="py-3">
                      <span className="inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium capitalize bg-gray-50 text-gray-700">
                        {(alert.status || '').replace('_', ' ')}
                      </span>
                    </td>
                    <td className="py-3 text-sm text-gray-500">
                      {timeAgo(alert.created_at)}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}