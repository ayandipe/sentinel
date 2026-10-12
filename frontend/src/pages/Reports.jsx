import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import apiClient from '../api/client'
import { Button } from '../components/ui/Button'
import { Badge } from '../components/ui/Badge'
import { Calendar, Download, FileText, Settings, Shield, CheckCircle } from 'lucide-react'
import { format } from 'date-fns'

const PERIODS = ['daily', 'weekly', 'monthly', 'quarterly', 'annual']
const FORMATS = ['json', 'pdf', 'csv']

const MOCK_REPORTS = [
  { report_id: 'RPT_202601_A1B2C3D4', period: 'monthly', generated_at: '2026-02-01T10:00:00Z', format: 'pdf', status: 'ready' },
  { report_id: 'RPT_202601_E5F6G7H8', period: 'weekly', generated_at: '2026-01-29T10:00:00Z', format: 'pdf', status: 'ready' },
  { report_id: 'RPT_202601_I9J0K1L2', period: 'monthly', generated_at: '2026-01-15T10:00:00Z', format: 'csv', status: 'ready' },
  { report_id: 'RPT_202512_M3N4O5P6', period: 'monthly', generated_at: '2026-01-02T10:00:00Z', format: 'pdf', status: 'ready' },
]

const CBN_REQUIREMENTS = [
  { section: 'Section 4.1', description: 'Real-time anomaly detection', feature: 'Ensemble scoring API (<500ms)', status: 'COMPLIANT', evidence: 'API latency p99: 127ms' },
  { section: 'Section 4.2', description: 'Explainable AI (human-readable reasons)', feature: 'SHAP + LIME → Natural language', status: 'COMPLIANT', evidence: '100% alerts have explanations' },
  { section: 'Section 4.3', description: 'False positive reduction', feature: 'Behavioral baselining + FP feedback loop', status: 'COMPLIANT', evidence: '62% FP reduction achieved' },
  { section: 'Section 5.1', description: 'KYC integration (BVN/NIN)', feature: 'KYC sync service + risk-tier thresholds', status: 'COMPLIANT', evidence: 'Real-time BVN/NIN enrichment' },
  { section: 'Section 6.2', description: 'Drift detection & monitoring', feature: 'PSI/KS/ADWIN automated + alerts', status: 'COMPLIANT', evidence: 'Hourly PSI, daily KS-test' },
  { section: 'Section 7.1', description: 'Governance dashboards', feature: 'Real-time model health + compliance reports', status: 'COMPLIANT', evidence: 'Dashboard + auditor API' },
  { section: 'Section 6.3', description: 'Annual model validation', feature: 'Validation pipeline + audit trail', status: 'COMPLIANT', evidence: 'Automated validation reports' },
]

export default function Reports() {
  const [period, setPeriod] = useState('monthly')
  const [format, setFormat] = useState('pdf')
  const [startDate, setStartDate] = useState(format(new Date(new Date().setDate(1)), 'yyyy-MM-dd'))
  const [endDate, setEndDate] = useState(format(new Date(), 'yyyy-MM-dd'))
  const [generating, setGenerating] = useState(false)

  const handleGenerate = async () => {
    setGenerating(true)
    try {
      await apiClient.get('/compliance/report', {
        params: { period, format, start_date: startDate, end_date: endDate }
      })
      alert('Report generated successfully!')
    } catch (error) {
      alert('Failed to generate report')
    } finally {
      setGenerating(false)
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Compliance Reports</h1>
          <p className="text-gray-500">Generate and download CBN compliance reports</p>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 space-y-6">
          <div className="bg-white rounded-lg border border-gray-200 p-6">
            <h2 className="text-lg font-semibold text-gray-900 mb-4">Generate Report</h2>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Period</label>
                <select
                  value={period}
                  onChange={(e) => setPeriod(e.target.value)}
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-sentinel-500 focus:border-sentinel-500"
                >
                  {PERIODS.map(p => <option key={p} value={p}>{p.charAt(0).toUpperCase() + p.slice(1)}</option>)}
                </select>
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Format</label>
                <select
                  value={format}
                  onChange={(e) => setFormat(e.target.value)}
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-sentinel-500 focus:border-sentinel-500"
                >
                  {FORMATS.map(f => <option key={f} value={f}>{f.toUpperCase()}</option>)}
                </select>
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Start Date</label>
                <input
                  type="date"
                  value={startDate}
                  onChange={(e) => setStartDate(e.target.value)}
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-sentinel-500 focus:border-sentinel-500"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">End Date</label>
                <input
                  type="date"
                  value={endDate}
                  onChange={(e) => setEndDate(e.target.value)}
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-sentinel-500 focus:border-sentinel-500"
                />
              </div>
            </div>
            <Button onClick={handleGenerate} disabled={generating} className="w-full md:w-auto">
              {generating ? 'Generating...' : 'Generate Report'}
            </Button>
          </div>

          <div className="bg-white rounded-lg border border-gray-200 p-6">
            <h2 className="text-lg font-semibold text-gray-900 mb-4">Report History</h2>
            <div className="overflow-x-auto">
              <table className="w-full">
                <thead>
                  <tr className="text-left text-sm text-gray-500 border-b border-gray-200">
                    <th className="pb-3 font-medium">Report ID</th>
                    <th className="pb-3 font-medium">Period</th>
                    <th className="pb-3 font-medium">Generated</th>
                    <th className="pb-3 font-medium">Format</th>
                    <th className="pb-3 font-medium">Status</th>
                    <th className="pb-3 font-medium">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-gray-100">
                  {MOCK_REPORTS.map(report => (
                    <tr key={report.report_id} className="hover:bg-gray-50">
                      <td className="py-3 font-mono text-sm">{report.report_id}</td>
                      <td className="py-3 text-sm capitalize">{report.period}</td>
                      <td className="py-3 text-sm text-gray-600">{format(new Date(report.generated_at), 'MMM d, yyyy HH:mm')}</td>
                      <td className="py-3 text-sm">{report.format.toUpperCase()}</td>
                      <td className="py-3">
                        <Badge variant={report.status === 'ready' ? 'success' : 'warning'}>
                          {report.status}
                        </Badge>
                      </td>
                      <td className="py-3">
                        <Button variant="ghost" size="sm" className="gap-1">
                          <Download className="w-4 h-4" />
                          Download
                        </Button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>

        <div className="space-y-6">
          <div className="bg-white rounded-lg border border-gray-200 p-6">
            <div className="flex items-center gap-3 mb-4">
              <div className="p-3 bg-sentinel-100 rounded-lg">
                <Shield className="w-6 h-6 text-sentinel-600" />
              </div>
              <div>
                <h3 className="font-semibold text-gray-900">CBN Compliance</h3>
                <p className="text-sm text-gray-500">Requirement mapping</p>
              </div>
            </div>
            <div className="space-y-2">
              {CBN_REQUIREMENTS.map((req, i) => (
                <div key={i} className="flex items-center justify-between p-3 bg-gray-50 rounded-lg">
                  <div className="flex-1 min-w-0">
                    <p className="text-xs font-medium text-gray-900 truncate">{req.section}</p>
                    <p className="text-xs text-gray-500 truncate">{req.description}</p>
                  </div>
                  <Badge variant={req.status === 'COMPLIANT' ? 'success' : 'warning'} className="text-xs">
                    <CheckCircle className="w-3 h-3 mr-1" />
                    {req.status}
                  </Badge>
                </div>
              ))}
            </div>
            <Button variant="outline" className="w-full mt-4 gap-2">
              <FileText className="w-4 h-4" />
              View Full Mapping
            </Button>
          </div>

          <div className="bg-white rounded-lg border border-gray-200 p-6">
            <h3 className="font-semibold text-gray-900 mb-3">Quick Actions</h3>
            <div className="space-y-2">
              <Button variant="outline" className="w-full justify-start gap-3">
                <Settings className="w-4 h-4" />
                Schedule Monthly Reports
              </Button>
              <Button variant="outline" className="w-full justify-start gap-3">
                <Shield className="w-4 h-4" />
                Generate Audit Package
              </Button>
              <Button variant="outline" className="w-full justify-start gap-3">
                <Download className="w-4 h-4" />
                Export All Reports (ZIP)
              </Button>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}