import { useMemo } from 'react'
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts'
import { ChevronDown, ChevronUp, Copy, AlertTriangle, CheckCircle, Info } from 'lucide-react'
import { cn } from '../lib/utils'

export default function ExplanationPanel({ explanation }) {
  const [expandedReasons, setExpandedReasons] = useState(new Set())

  const chartData = useMemo(() => {
    if (!explanation?.primary_reasons) return []
    return explanation.primary_reasons.map((r, i) => ({
      name: r.feature.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase()),
      shapValue: Math.abs(r.shap_value),
      direction: r.shap_value > 0 ? 'Increases Risk' : 'Decreases Risk',
      description: r.description,
      fullReason: r,
    }))
  }, [explanation])

  const summary = explanation?.summary || 'No explanation available'
  const cbnCodes = explanation?.cbn_reason_codes || []
  const modelContrib = explanation?.model_contributions || {}

  const toggleReason = (index) => {
    setExpandedReasons(prev => {
      const next = new Set(prev)
      if (next.has(index)) next.delete(index)
      else next.add(index)
      return next
    })
  }

  return (
    <div className="p-6 space-y-6">
      <div>
        <h3 className="text-sm font-medium text-gray-900 mb-2">Summary</h3>
        <div className="flex items-start gap-3 p-4 bg-sentinel-50 rounded-lg border border-sentinel-100">
          <Info className="w-5 h-5 text-sentinel-600 flex-shrink-0 mt-0.5" />
          <p className="text-gray-700 text-sm leading-relaxed">{summary}</p>
        </div>
      </div>

      <div>
        <h3 className="text-sm font-medium text-gray-900 mb-3">Top Contributing Factors</h3>
        <div className="h-64">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={chartData} layout="vertical">
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis type="number" />
              <YAxis dataKey="name" type="category" width={160} tick={{ fontSize: 11 }} />
              <Tooltip 
                formatter={(value) => [value.toFixed(4), 'SHAP Impact']}
                contentStyle={{ backgroundColor: '#fff', border: '1px solid #e5e7eb', borderRadius: '8px' }}
              />
              <Bar 
                dataKey="shapValue" 
                fill="#dc2626" 
                radius={[0, 4, 4, 0]}
                maxBarSize={30}
              />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      <div>
        <h3 className="text-sm font-medium text-gray-900 mb-3">CBN Reason Codes</h3>
        <div className="flex flex-wrap gap-2">
          {cbnCodes.map(code => (
            <Badge key={code} variant="danger" className="text-xs">
              {code}
            </Badge>
          ))}
          {cbnCodes.length === 0 && (
            <span className="text-sm text-gray-500">No CBN codes assigned</span>
          )}
        </div>
      </div>

      <div className="border-t pt-6">
        <h3 className="text-sm font-medium text-gray-900 mb-3">Model Contributions</h3>
        <div className="space-y-2">
          {Object.entries(modelContrib).map(([model, weight]) => (
            <div key={model} className="flex items-center gap-3">
              <span className="w-40 text-xs text-gray-600 capitalize">{model.replace('_', ' ')}</span>
              <div className="flex-1 h-2 bg-gray-100 rounded overflow-hidden">
                <div 
                  className="h-full bg-blue-600 rounded" 
                  style={{ width: `${weight * 100}%` }}
                />
              </div>
              <span className="text-xs font-mono text-gray-500 w-12 text-right">{weight * 100}%</span>
            </div>
          ))}
        </div>
      </div>

      <div className="border-t pt-6">
        <h3 className="text-sm font-medium text-gray-900 mb-3">Detailed Reasons</h3>
        <div className="space-y-3">
          {chartData.map((item, i) => (
            <div 
              key={i} 
              className={cn(
                "p-4 bg-gray-50 rounded-lg border-l-4 transition-all",
                item.direction.includes('Increases') ? 'border-red-500' : 'border-green-500'
              )}
            >
              <div className="flex items-start justify-between">
                <div className="flex-1">
                  <div className="flex items-center gap-2 mb-2">
                    <h4 className="text-sm font-medium text-gray-900">{item.name}</h4>
                    <Badge variant={item.direction.includes('Increases') ? 'danger' : 'success'} className="text-xs">
                      {item.direction}
                    </Badge>
                  </div>
                  <p className="text-sm text-gray-700">{item.description}</p>
                </div>
                <button
                  onClick={() => toggleReason(i)}
                  className="p-1 text-gray-400 hover:text-gray-600"
                >
                  {expandedReasons.has(i) ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
                </button>
              </div>

              {expandedReasons.has(i) && (
                <div className="mt-3 p-3 bg-white rounded border border-gray-200 text-xs space-y-1">
                  <div className="flex justify-between">
                    <span className="text-gray-500">SHAP Value:</span>
                    <span className="font-mono">{item.fullReason.shap_value.toFixed(6)}</span>
                  </div>
                  {item.fullReason.baseline !== undefined && (
                    <div className="flex justify-between">
                      <span className="text-gray-500">Baseline:</span>
                      <span className="font-mono">{typeof item.fullReason.baseline === 'number' ? item.fullReason.baseline.toFixed(2) : item.fullReason.baseline}</span>
                    </div>
                  )}
                  <div className="flex justify-between">
                    <span className="text-gray-500">Observed Value:</span>
                    <span className="font-mono">{typeof item.fullReason.value === 'number' ? item.fullReason.value.toFixed(2) : item.fullReason.value}</span>
                  </div>
                </div>
              )}
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}