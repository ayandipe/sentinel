import { useState } from 'react'
import apiClient from '../api/client'
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts'
import { RefreshCw, AlertTriangle, CheckCircle, Upload } from 'lucide-react'
import { Button } from '../components/ui/Button'
import { Badge } from '../components/ui/Badge'
import { format } from 'date-fns'

const MOCK_DRIFT_DATA = {
  model_version: 'v1.3.0',
  last_retrained: '2025-12-01T00:00:00Z',
  drift_checks: [
    { feature: 'amount_deviation_from_peer', psi: 0.23, threshold: 0.2, status: 'DRIFT_DETECTED' },
    { feature: 'amount_zscore_90d', psi: 0.15, threshold: 0.2, status: 'STABLE' },
    { feature: 'round_amount_flag', psi: 0.08, threshold: 0.2, status: 'STABLE' },
    { feature: 'device_fingerprint_change', psi: 0.31, threshold: 0.2, status: 'DRIFT_DETECTED' },
    { feature: 'pep_sanctions_match', psi: 0.02, threshold: 0.2, status: 'STABLE' },
  ],
  prediction_drift: { ks_statistic: 0.12, p_value: 0.034, status: 'WARNING' },
  retraining_recommended: true,
}

export default function Models() {
  const [activeTab, setActiveTab] = useState('drift')
  const [retraining, setRetraining] = useState(false)
  const [lastJob, setLastJob] = useState(null)

  const handleRefresh = () => {
    window.location.reload()
  }

  const handleRetrain = async () => {
    if (!window.confirm(
      'Trigger model retraining?\n\n' +
      'This will run in demo mode and return a mock job ID.'
    )) return

    setRetraining(true)
    try {
      const response = await apiClient.post('/models/retrain')
      setLastJob(response.data)
      alert(
        `✅ Retraining queued\n\n` +
        `Job ID: ${response.data.job_id}\n` +
        `Status: ${response.data.status}\n` +
        `Est. completion: ${response.data.estimated_completion_minutes} min`
      )
    } catch (err) {
      const detail = err.response?.data?.detail || err.message || 'Unknown error'
      alert(`❌ Failed to trigger retraining:\n${detail}`)
    } finally {
      setRetraining(false)
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Model Governance</h1>
          <p className="text-gray-500">Monitor model health, drift, and performance</p>
        </div>
        <div className="flex gap-2">
          <Button variant="outline" onClick={handleRefresh}>
            <RefreshCw className="w-4 h-4 mr-2" />
            Refresh
          </Button>
          <Button
            variant="primary"
            onClick={handleRetrain}
            disabled={retraining}
          >
            <Upload className="w-4 h-4 mr-2" />
            {retraining ? 'Retraining...' : 'Trigger Retrain'}
          </Button>
        </div>
      </div>

      {lastJob && (
        <div className="bg-blue-50 border border-blue-200 rounded-lg p-4 text-sm text-blue-800">
          <strong>Last retrain job:</strong> {lastJob.job_id} — {lastJob.status}
          {' · '}Triggered at {new Date(lastJob.triggered_at).toLocaleTimeString()}
        </div>
      )}

      <div className="border-b border-gray-200">
        <nav className="flex gap-4" aria-label="Tabs">
          {[
            { id: 'drift', label: 'Drift Monitor' },
            { id: 'performance', label: 'Performance' },
            { id: 'versions', label: 'Versions' },
          ].map(tab => (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`py-3 px-1 border-b-2 font-medium text-sm ${
                activeTab === tab.id
                  ? 'border-sentinel-600 text-sentinel-600'
                  : 'border-transparent text-gray-500 hover:text-gray-700'
              }`}
            >
              {tab.label}
            </button>
          ))}
        </nav>
      </div>

      {activeTab === 'drift' && <DriftMonitor data={MOCK_DRIFT_DATA} />}
      {activeTab === 'performance' && <PerformanceMonitor />}
      {activeTab === 'versions' && <VersionHistory />}
    </div>
  )
}

function DriftMonitor({ data }) {
  const getStatusColor = (status) => {
    switch (status) {
      case 'DRIFT_DETECTED': return 'bg-red-100 text-red-700'
      case 'WARNING': return 'bg-yellow-100 text-yellow-700'
      default: return 'bg-green-100 text-green-700'
    }
  }

  const getStatusIcon = (status) => {
    switch (status) {
      case 'DRIFT_DETECTED': return <AlertTriangle className="w-4 h-4" />
      case 'WARNING': return <AlertTriangle className="w-4 h-4" />
      default: return <CheckCircle className="w-4 h-4" />
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-lg font-semibold text-gray-900">Feature Drift (PSI)</h2>
          <p className="text-sm text-gray-500">
            Population Stability Index monitored hourly. Threshold: 0.2
          </p>
        </div>
        {data.retraining_recommended && (
          <div className="flex items-center gap-2 px-3 py-1 bg-red-50 border border-red-200 rounded-lg text-red-700 text-sm">
            <AlertTriangle className="w-4 h-4" />
            Retraining recommended
          </div>
        )}
      </div>

      <div className="overflow-x-auto">
        <table className="w-full">
          <thead>
            <tr className="text-left text-sm text-gray-500 border-b border-gray-200">
              <th className="pb-3 font-medium">Feature</th>
              <th className="pb-3 font-medium">PSI Value</th>
              <th className="pb-3 font-medium">Threshold</th>
              <th className="pb-3 font-medium">Status</th>
              <th className="pb-3 font-medium">Trend (7d)</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-100">
            {data.drift_checks.map((check) => (
              <tr key={check.feature} className="hover:bg-gray-50">
                <td className="py-3 font-mono text-sm">{check.feature}</td>
                <td className="py-3">
                  <div className="flex items-center gap-2">
                    <span className={`font-mono ${check.psi > check.threshold ? 'text-red-600' : 'text-gray-900'}`}>
                      {check.psi.toFixed(3)}
                    </span>
                    <div className="w-32 h-2 bg-gray-100 rounded overflow-hidden">
                      <div
                        className="h-full bg-sentinel-600 rounded"
                        style={{ width: `${Math.min(check.psi / 0.5, 1) * 100}%` }}
                      />
                    </div>
                  </div>
                </td>
                <td className="py-3 text-sm text-gray-500">{check.threshold}</td>
                <td className="py-3">
                  <Badge variant={check.status === 'DRIFT_DETECTED' ? 'danger' : check.status === 'WARNING' ? 'warning' : 'success'}>
                    {getStatusIcon(check.status)}
                    {check.status}
                  </Badge>
                </td>
                <td className="py-3">
                  <div className="h-16 w-full">
                    <ResponsiveContainer width="100%" height="100%">
                      <LineChart data={generateTrendData()}>
                        <CartesianGrid strokeDasharray="3 3" opacity={0.3} />
                        <XAxis dataKey="day" type="category" tick={{ display: false }} />
                        <YAxis tick={{ display: false }} domain={[0, 'auto']} />
                        <Tooltip />
                        <Line type="monotone" dataKey="psi" stroke="#dc2626" strokeWidth={2} dot={false} />
                      </LineChart>
                    </ResponsiveContainer>
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="bg-gray-50 rounded-lg p-4">
        <h3 className="text-sm font-medium text-gray-900 mb-3">
          Prediction Distribution Drift (KS-Test)
        </h3>
        <div className="grid grid-cols-3 gap-4 text-sm">
          <div>
            <p className="text-gray-500">KS Statistic</p>
            <p className="font-mono text-lg">{data.prediction_drift.ks_statistic.toFixed(3)}</p>
          </div>
          <div>
            <p className="text-gray-500">P-Value</p>
            <p className={`font-mono text-lg ${data.prediction_drift.p_value < 0.01 ? 'text-red-600' : 'text-gray-900'}`}>
              {data.prediction_drift.p_value.toFixed(4)}
            </p>
          </div>
          <div>
            <p className="text-gray-500">Status</p>
            <Badge variant={data.prediction_drift.status === 'DRIFT_DETECTED' ? 'danger' : data.prediction_drift.status === 'WARNING' ? 'warning' : 'success'}>
              {data.prediction_drift.status}
            </Badge>
          </div>
        </div>
      </div>
    </div>
  )
}

function PerformanceMonitor() {
  const metrics = [
    { name: 'Precision', value: '71.8%', target: '>70%', status: 'good' },
    { name: 'Recall', value: '57.4%', target: '>50%', status: 'good' },
    { name: 'F1-Score', value: '63.8%', target: '>60%', status: 'good' },
    { name: 'AUC-ROC', value: '92.7%', target: '>90%', status: 'good' },
    { name: 'False Positive Rate', value: '6%', target: '<10%', status: 'good' },
    { name: 'Latency (p99)', value: '63ms', target: '<500ms', status: 'good' },
  ]

  return (
    <div className="space-y-6">
      <h2 className="text-lg font-semibold text-gray-900">Model Performance Metrics</h2>
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {metrics.map(metric => (
          <div key={metric.name} className="bg-white rounded-lg border border-gray-200 p-6">
            <p className="text-sm font-medium text-gray-500">{metric.name}</p>
            <p className="text-3xl font-bold text-gray-900 mt-1">{metric.value}</p>
            <p className="text-sm text-gray-500 mt-1">Target: {metric.target}</p>
            <Badge variant={metric.status === 'good' ? 'success' : 'warning'} className="mt-2">
              {metric.status === 'good' ? 'On Target' : 'Attention Needed'}
            </Badge>
          </div>
        ))}
      </div>

      <div className="bg-white rounded-lg border border-gray-200 p-6">
        <h3 className="text-lg font-semibold text-gray-900 mb-4">
          Confusion Matrix (Holdout Set)
        </h3>
        <div className="overflow-x-auto">
          <table className="w-full text-center">
            <thead>
              <tr className="border-b border-gray-200">
                <th className="py-2 px-4 text-left text-sm font-medium text-gray-500"></th>
                <th className="py-2 px-4 text-sm font-medium text-gray-500">Predicted Benign</th>
                <th className="py-2 px-4 text-sm font-medium text-gray-500">Predicted Fraud</th>
              </tr>
            </thead>
            <tbody>
              <tr className="border-b border-gray-100">
                <td className="py-2 px-4 text-left font-medium text-gray-900">Actual Benign</td>
                <td className="py-2 px-4 text-lg font-bold text-green-600">18,432</td>
                <td className="py-2 px-4 text-lg font-bold text-red-600">1,214</td>
              </tr>
              <tr>
                <td className="py-2 px-4 text-left font-medium text-gray-900">Actual Fraud</td>
                <td className="py-2 px-4 text-lg font-bold text-red-600">653</td>
                <td className="py-2 px-4 text-lg font-bold text-green-600">4,312</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}

function VersionHistory() {
  const versions = [
    { version: 'v1.3.0', deployed: '2026-10-12', status: 'active', metrics: { precision: 0.718, recall: 0.574 } },
    { version: 'v1.2.0', deployed: '2026-09-01', status: 'archived', metrics: { precision: 0.65, recall: 0.50 } },
    { version: 'v1.1.0', deployed: '2026-08-01', status: 'archived', metrics: { precision: 0.58, recall: 0.42 } },
    { version: 'v1.0.0', deployed: '2026-07-01', status: 'archived', metrics: { precision: 0.50, recall: 0.38 } },
  ]

  return (
    <div className="space-y-6">
      <h2 className="text-lg font-semibold text-gray-900">Model Version History</h2>
      <div className="bg-white rounded-lg border border-gray-200 overflow-hidden">
        <table className="w-full">
          <thead>
            <tr className="text-left text-sm text-gray-500 border-b border-gray-200 bg-gray-50">
              <th className="pb-3 font-medium px-4">Version</th>
              <th className="pb-3 font-medium px-4">Deployed</th>
              <th className="pb-3 font-medium px-4">Status</th>
              <th className="pb-3 font-medium px-4">Precision</th>
              <th className="pb-3 font-medium px-4">Recall</th>
              <th className="pb-3 font-medium px-4">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-100">
            {versions.map(v => (
              <tr key={v.version} className="hover:bg-gray-50">
                <td className="py-4 px-4 font-mono text-sm">{v.version}</td>
                <td className="py-4 px-4 text-sm text-gray-600">
                  {format(new Date(v.deployed), 'MMM d, yyyy')}
                </td>
                <td className="py-4 px-4">
                  <Badge variant={v.status === 'active' ? 'success' : 'outline'}>
                    {v.status}
                  </Badge>
                </td>
                <td className="py-4 px-4 text-sm font-mono">
                  {(v.metrics.precision * 100).toFixed(1)}%
                </td>
                <td className="py-4 px-4 text-sm font-mono">
                  {(v.metrics.recall * 100).toFixed(1)}%
                </td>
                <td className="py-4 px-4">
                  <Button variant="ghost" size="sm" disabled={v.status === 'active'}>
                    Promote
                  </Button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}

function generateTrendData() {
  return Array.from({ length: 7 }, (_, i) => ({
    day: `Day ${7 - i}`,
    psi: 0.15 + Math.random() * 0.1,
  })).reverse()
}