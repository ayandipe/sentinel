import { useState, useEffect, useCallback } from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { Filter, ChevronDown, ChevronUp, Search, AlertTriangle, CheckCircle, XCircle, Clock, MoreVertical } from 'lucide-react'
import apiClient from '../api/client'
import AlertDetail from './AlertDetail'
import { format } from 'date-fns'

const RISK_LEVELS = ['', 'LOW', 'MEDIUM', 'HIGH', 'CRITICAL']
const STATUSES = ['', 'open', 'investigating', 'closed_fp', 'closed_tp', 'escalated']

export default function AlertDashboard() {
  const [filters, setFilters] = useState({
    status: 'open',
    risk_level: '',
    page: 1,
    size: 20,
  })
  const [selectedAlert, setSelectedAlert] = useState(null)
  const queryClient = useQueryClient()

  const { data, isLoading, error } = useQuery({
    queryKey: ['alerts', filters],
    queryFn: () => apiClient.get('/alerts', { params: filters }),
    refetchInterval: 5000,
  })

  const handleFilterChange = useCallback((newFilters) => {
    setFilters(prev => ({ ...prev, ...newFilters, page: 1 }))
  }, [])

  const handlePageChange = useCallback((page) => {
    setFilters(prev => ({ ...prev, page }))
  }, [])

  const handleRowClick = useCallback((alert) => {
    setSelectedAlert(alert)
  }, [])

  if (isLoading) return <DashboardSkeleton />
  if (error) return <ErrorMessage error={error} />

  return (
    <div className="h-full flex flex-col bg-gray-50">
      <div className="p-4 border-b bg-white">
        <div className="flex items-center justify-between mb-4">
          <div>
            <h1 className="text-2xl font-semibold text-gray-900">Alert Dashboard</h1>
            <p className="text-sm text-gray-500 mt-1">
              {data?.pagination?.total || 0} total alerts • {data?.alerts?.filter(a => a.risk_level === 'HIGH' || a.risk_level === 'CRITICAL').length || 0} HIGH/CRITICAL
            </p>
          </div>
        </div>

        <AlertFilters filters={filters} onChange={handleFilterChange} />
      </div>

      <div className="flex-1 overflow-hidden">
        <AlertTable
          alerts={data?.alerts || []}
          onRowClick={handleRowClick}
          selectedId={selectedAlert?.alert_id}
        />
        
        <Pagination
          currentPage={data?.pagination?.page || 1}
          totalPages={data?.pagination?.pages || 1}
          onPageChange={handlePageChange}
        />
      </div>

      {selectedAlert && (
        <AlertDetailPanel alert={selectedAlert} onClose={() => setSelectedAlert(null)} />
      )}
    </div>
  )
}

function AlertFilters({ filters, onChange }) {
  return (
    <div className="flex flex-wrap gap-4">
      <div className="relative">
        <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" />
        <input
          type="text"
          placeholder="Search alerts..."
          className="w-64 pl-10 pr-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-sentinel-500 focus:border-sentinel-500"
        />
      </div>

      <select
        value={filters.status}
        onChange={(e) => onChange({ status: e.target.value })}
        className="px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-sentinel-500 focus:border-sentinel-500"
      >
        <option value="">All Statuses</option>
        <option value="open">Open</option>
        <option value="investigating">Investigating</option>
        <option value="closed_fp">Closed - False Positive</option>
        <option value="closed_tp">Closed - True Positive</option>
        <option value="escalated">Escalated</option>
      </select>

      <select
        value={filters.risk_level}
        onChange={(e) => onChange({ risk_level: e.target.value })}
        className="px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-sentinel-500 focus:border-sentinel-500"
      >
        <option value="">All Risk Levels</option>
        <option value="LOW">Low</option>
        <option value="MEDIUM">Medium</option>
        <option value="HIGH">High</option>
        <option value="CRITICAL">Critical</option>
      </select>
    </div>
  )
}

function AlertTable({ alerts, onRowClick, selectedId }) {
  const getRiskColor = (level) => {
    switch (level) {
      case 'CRITICAL': return 'bg-red-100 text-red-700'
      case 'HIGH': return 'bg-orange-100 text-orange-700'
      case 'MEDIUM': return 'bg-yellow-100 text-yellow-700'
      default: return 'bg-green-100 text-green-700'
    }
  }

  const getStatusColor = (status) => {
    switch (status) {
      case 'open': return 'bg-blue-100 text-blue-700'
      case 'investigating': return 'bg-purple-100 text-purple-700'
      case 'closed_fp': return 'bg-green-100 text-green-700'
      case 'closed_tp': return 'bg-red-100 text-red-700'
      default: return 'bg-gray-100 text-gray-700'
    }
  }

  return (
    <div className="overflow-x-auto">
      <table className="w-full">
        <thead>
          <tr className="text-left text-sm text-gray-500 border-b border-gray-200 bg-gray-50">
            <th className="pb-3 font-medium w-8"></th>
            <th className="pb-3 font-medium">Alert ID</th>
            <th className="pb-3 font-medium">Customer</th>
            <th className="pb-3 font-medium">Amount</th>
            <th className="pb-3 font-medium">Risk</th>
            <th className="pb-3 font-medium">Status</th>
            <th className="pb-3 font-medium">Time</th>
            <th className="pb-3 font-medium w-12"></th>
          </tr>
        </thead>
        <tbody className="divide-y divide-gray-100">
          {alerts.map((alert) => (
            <tr
              key={alert.alert_id}
              onClick={() => onRowClick(alert)}
              className={`cursor-pointer hover:bg-gray-50 transition-colors ${
                selectedId === alert.alert_id ? 'bg-sentinel-50' : ''
              }`}
            >
              <td className="py-3">
                <input
                  type="checkbox"
                  className="rounded border-gray-300 text-sentinel-600 focus:ring-sentinel-500"
                />
              </td>
              <td className="py-3 text-sm font-mono text-gray-900">{alert.alert_id}</td>
              <td className="py-3 text-sm text-gray-600">{alert.customer_id}</td>
              <td className="py-3 text-sm font-medium">₦{alert.amount.toLocaleString()}</td>
              <td className="py-3">
                <span className={`px-2 py-1 text-xs rounded-full ${getRiskColor(alert.risk_level)}`}>
                  {alert.risk_level}
                </span>
              </td>
              <td className="py-3">
                <span className={`px-2 py-1 text-xs rounded-full ${getStatusColor(alert.status)}`}>
                  {alert.status.replace('_', ' ')}
                </span>
              </td>
              <td className="py-3 text-sm text-gray-500">{format(new Date(alert.timestamp), 'MMM d, HH:mm')}</td>
              <td className="py-3">
                <MoreVertical className="w-4 h-4 text-gray-400" />
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      
      {alerts.length === 0 && (
        <div className="text-center py-12 text-gray-500">
          <AlertTriangle className="w-12 h-12 mx-auto mb-2 opacity-50" />
          <p>No alerts found matching your criteria</p>
        </div>
      )}
    </div>
  )
}

function Pagination({ currentPage, totalPages, onPageChange }) {
  if (totalPages <= 1) return null

  return (
    <div className="flex items-center justify-center gap-2 p-4 border-t border-gray-200">
      <button
        onClick={() => onPageChange(currentPage - 1)}
        disabled={currentPage === 1}
        className="px-3 py-1 text-sm border border-gray-300 rounded hover:bg-gray-50 disabled:opacity-50"
      >
        Previous
      </button>
      
      <span className="px-3 py-1 text-sm text-gray-600">
        Page {currentPage} of {totalPages}
      </span>
      
      <button
        onClick={() => onPageChange(currentPage + 1)}
        disabled={currentPage === totalPages}
        className="px-3 py-1 text-sm border border-gray-300 rounded hover:bg-gray-50 disabled:opacity-50"
      >
        Next
      </button>
    </div>
  )
}

function DashboardSkeleton() {
  return (
    <div className="flex-1 p-6 space-y-6">
      <div className="h-8 bg-gray-200 rounded w-1/4 animate-pulse" />
      <div className="grid grid-cols-4 gap-4">
        {[1,2,3,4].map(i => <div key={i} className="h-24 bg-gray-200 rounded animate-pulse" />)}
      </div>
      <div className="h-64 bg-gray-200 rounded animate-pulse" />
    </div>
  )
}

function ErrorMessage({ error }) {
  return (
    <div className="flex-1 flex items-center justify-center">
      <div className="text-center">
        <XCircle className="w-12 h-12 text-red-500 mx-auto mb-4" />
        <p className="text-gray-600">Failed to load alerts</p>
        <p className="text-sm text-gray-500 mt-1">{error.message}</p>
      </div>
    </div>
  )
}

function AlertDetailPanel({ alert, onClose }) {
  return (
    <div className="fixed inset-0 z-50 flex items-end sm:items-center sm:justify-end bg-black/50">
      <div className="w-full sm:max-w-2xl bg-white shadow-xl h-full sm:h-[90vh] flex flex-col">
        <div className="flex items-center justify-between p-4 border-b sticky top-0 bg-white z-10">
          <h2 className="text-lg font-semibold">Alert Detail</h2>
          <button onClick={onClose} className="p-2 hover:bg-gray-100 rounded">
            <X className="w-5 h-5" />
          </button>
        </div>
        <AlertDetail alert={alert} />
      </div>
    </div>
  )
}