import { useQuery } from '@tanstack/react-query'
import apiClient from '../api/client'
import { AlertTriangle, CheckCircle, TrendingUp, Clock, BarChart3, MapPin, Users } from 'lucide-react'

const STAT_CARDS = [
  { name: 'Today\'s Alerts', value: '127', change: '+12%', icon: AlertTriangle, color: 'bg-red-500' },
  { name: 'False Positive Rate', value: '23.8%', change: '-5.2%', icon: CheckCircle, color: 'bg-green-500' },
  { name: 'Model Health', value: 'Healthy', change: 'PSI: 0.15', icon: BarChart3, color: 'bg-blue-500' },
  { name: 'Fraud Prevented', value: '₦124.5M', change: '+₦23.1M', icon: TrendingUp, color: 'bg-sentinel-600' },
]

export default function Dashboard() {
  const { data: alerts } = useQuery({ queryKey: ['alerts-summary'], queryFn: () => apiClient.get('/alerts?size=5') })

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Dashboard</h1>
          <p className="text-gray-500">Overview of AML monitoring and compliance status</p>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        {STAT_CARDS.map((stat) => (
          <div key={stat.name} className="bg-white rounded-lg border border-gray-200 p-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm font-medium text-gray-500">{stat.name}</p>
                <p className="text-2xl font-bold text-gray-900 mt-1">{stat.value}</p>
                <p className="text-xs text-green-600 mt-1">{stat.change}</p>
              </div>
              <div className={`p-3 rounded-lg ${stat.color}`}>
                <stat.icon className="w-6 h-6 text-white" />
              </div>
            </div>
          </div>
        ))}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white rounded-lg border border-gray-200 p-6">
          <h2 className="text-lg font-semibold text-gray-900 mb-4">Risk Heatmap</h2>
          <div className="h-64 flex items-center justify-center">
            <div className="text-center text-gray-500">
              <MapPin className="w-12 h-12 mx-auto mb-2 opacity-50" />
              <p>Geographic risk distribution chart</p>
              <p className="text-sm">(Recharts integration pending)</p>
            </div>
          </div>
        </div>

        <div className="bg-white rounded-lg border border-gray-200 p-6">
          <h2 className="text-lg font-semibold text-gray-900 mb-4">Alert Trends (7 days)</h2>
          <div className="h-64 flex items-center justify-center">
            <div className="text-center text-gray-500">
              <BarChart3 className="w-12 h-12 mx-auto mb-2 opacity-50" />
              <p>Daily alert volume trend</p>
              <p className="text-sm">(Recharts integration pending)</p>
            </div>
          </div>
        </div>
      </div>

      <div className="bg-white rounded-lg border border-gray-200 p-6">
        <h2 className="text-lg font-semibold text-gray-900 mb-4">Recent High-Risk Alerts</h2>
        <div className="overflow-x-auto">
          <table className="w-full">
            <thead>
              <tr className="text-left text-sm text-gray-500 border-b border-gray-200">
                <th className="pb-3 font-medium">Alert ID</th>
                <th className="pb-3 font-medium">Customer</th>
                <th className="pb-3 font-medium">Amount</th>
                <th className="pb-3 font-medium">Risk</th>
                <th className="pb-3 font-medium">Status</th>
                <th className="pb-3 font-medium">Time</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              {alerts?.alerts?.slice(0, 5).map((alert) => (
                <tr key={alert.alert_id} className="hover:bg-gray-50">
                  <td className="py-3 text-sm font-mono">{alert.alert_id}</td>
                  <td className="py-3 text-sm">{alert.customer_id}</td>
                  <td className="py-3 text-sm">₦{alert.amount.toLocaleString()}</td>
                  <td className="py-3">
                    <span className={`px-2 py-1 text-xs rounded-full ${
                      alert.risk_level === 'CRITICAL' ? 'bg-red-100 text-red-700' :
                      alert.risk_level === 'HIGH' ? 'bg-orange-100 text-orange-700' :
                      alert.risk_level === 'MEDIUM' ? 'bg-yellow-100 text-yellow-700' :
                      'bg-green-100 text-green-700'
                    }`}>
                      {alert.risk_level}
                    </span>
                  </td>
                  <td className="py-3 text-sm capitalize">{alert.status.replace('_', ' ')}</td>
                  <td className="py-3 text-sm text-gray-500">{new Date(alert.timestamp).toLocaleString()}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}