import { useState } from 'react'
import apiClient from '../api/client'
import { Loader2, Shield, ShieldAlert, ShieldCheck } from 'lucide-react'

const SAMPLE_TXNS = {
  structuring: {
    transaction_id: `TXN-${Date.now()}`,
    customer_id: 'CUST_0000001',
    amount: 4950000,
    timestamp: new Date().toISOString().slice(0, 19),
    channel: 'TRANSFER',
    counterparty_id: 'CP-99999',
    counterparty_account_age_days: 5,
    customer_avg_amount_90d: 150000,
    customer_tenure_days: 400,
    customer_daily_limit: 5000000,
    customer_kyc_tier: 3,
  },
  simswap: {
    transaction_id: `TXN-${Date.now()}`,
    customer_id: 'CUST_0000042',
    amount: 480000,
    timestamp: new Date().toISOString().slice(0, 19),
    channel: 'USSD',
    counterparty_id: 'CP-77777',
    counterparty_account_age_days: 2,
    customer_avg_amount_90d: 50000,
    customer_tenure_days: 800,
    customer_daily_limit: 500000,
    customer_kyc_tier: 2,
  },
  normal: {
    transaction_id: `TXN-${Date.now()}`,
    customer_id: 'CUST_0000001',
    amount: 25000,
    timestamp: new Date().toISOString().slice(0, 19),
    channel: 'POS',
    counterparty_id: 'CP-11111',
    counterparty_account_age_days: 800,
    customer_avg_amount_90d: 20000,
    customer_tenure_days: 1200,
    customer_daily_limit: 200000,
    customer_kyc_tier: 2,
  },
}

export default function ScoreTester() {
  const [form, setForm] = useState(SAMPLE_TXNS.normal)
  const [loading, setLoading] = useState(false)
  const [result, setResult] = useState(null)
  const [error, setError] = useState(null)

  const handleChange = (e) => {
    const { name, value } = e.target
    const numericFields = [
      'amount', 'counterparty_account_age_days', 'customer_avg_amount_90d',
      'customer_tenure_days', 'customer_daily_limit', 'customer_kyc_tier',
    ]
    setForm((f) => ({
      ...f,
      [name]: numericFields.includes(name) ? Number(value) : value,
    }))
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    setLoading(true)
    setError(null)
    setResult(null)

    try {
      const response = await apiClient.post('/transactions/score', form)
      setResult(response.data)
    } catch (err) {
      const detail = err.response?.data?.detail || err.message || 'Unknown error'
      setError(detail)
    } finally {
      setLoading(false)
    }
  }

  const loadSample = (key) => {
    setForm(SAMPLE_TXNS[key])
    setResult(null)
    setError(null)
  }

  const riskColor = (score) => {
    if (score >= 0.85) return 'text-red-500'
    if (score >= 0.70) return 'text-orange-500'
    if (score >= 0.40) return 'text-yellow-500'
    return 'text-green-500'
  }

  const riskBg = (score) => {
    if (score >= 0.85) return 'bg-red-500'
    if (score >= 0.70) return 'bg-orange-500'
    if (score >= 0.40) return 'bg-yellow-500'
    return 'bg-green-500'
  }

  const RiskIcon = ({ level }) => {
    if (level === 'CRITICAL' || level === 'HIGH') return <ShieldAlert className="w-8 h-8 text-red-500" />
    if (level === 'MEDIUM') return <Shield className="w-8 h-8 text-yellow-500" />
    return <ShieldCheck className="w-8 h-8 text-green-500" />
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Live Transaction Scoring</h1>
        <p className="text-gray-500 text-sm mt-1">
          Submit a transaction to the ML ensemble for real-time risk scoring with SHAP-based explanation.
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Input form */}
        <div className="bg-white rounded-lg border border-gray-200 p-6">
          <h2 className="font-semibold mb-4">Transaction Details</h2>

          <div className="flex gap-2 mb-4">
            <button
              type="button"
              onClick={() => loadSample('normal')}
              className="text-xs px-3 py-1.5 rounded-md bg-green-50 text-green-700 border border-green-200 hover:bg-green-100"
            >
              Load Normal
            </button>
            <button
              type="button"
              onClick={() => loadSample('structuring')}
              className="text-xs px-3 py-1.5 rounded-md bg-orange-50 text-orange-700 border border-orange-200 hover:bg-orange-100"
            >
              Load Structuring
            </button>
            <button
              type="button"
              onClick={() => loadSample('simswap')}
              className="text-xs px-3 py-1.5 rounded-md bg-red-50 text-red-700 border border-red-200 hover:bg-red-100"
            >
              Load SIM Swap
            </button>
          </div>

          <form onSubmit={handleSubmit} className="space-y-3">
            {[
              ['transaction_id', 'Transaction ID', 'text'],
              ['customer_id', 'Customer ID', 'text'],
              ['amount', 'Amount (₦)', 'number'],
              ['timestamp', 'Timestamp', 'text'],
              ['channel', 'Channel', 'text'],
              ['counterparty_id', 'Counterparty ID', 'text'],
              ['counterparty_account_age_days', 'Counterparty Age (days)', 'number'],
              ['customer_avg_amount_90d', '90-day Avg Amount (₦)', 'number'],
              ['customer_tenure_days', 'Tenure (days)', 'number'],
              ['customer_daily_limit', 'Daily Limit (₦)', 'number'],
              ['customer_kyc_tier', 'KYC Tier', 'number'],
            ].map(([name, label, type]) => (
              <div key={name}>
                <label className="block text-xs text-gray-500 mb-1">{label}</label>
                <input
                  name={name}
                  type={type}
                  value={form[name]}
                  onChange={handleChange}
                  className="w-full border border-gray-300 rounded-md px-3 py-2 text-sm focus:ring-2 focus:ring-red-500 focus:border-red-500"
                />
              </div>
            ))}

            <button
              type="submit"
              disabled={loading}
              className="w-full bg-red-600 hover:bg-red-700 disabled:opacity-50 text-white font-medium py-2.5 rounded-md transition flex items-center justify-center gap-2"
            >
              {loading ? (
                <>
                  <Loader2 className="w-4 h-4 animate-spin" />
                  Scoring...
                </>
              ) : (
                'Score Transaction'
              )}
            </button>
          </form>

          {error && (
            <div className="mt-4 p-3 rounded-md bg-red-50 border border-red-200 text-red-700 text-sm">
              <strong>Error:</strong> {error}
            </div>
          )}
        </div>

        {/* Result */}
        <div className="bg-white rounded-lg border border-gray-200 p-6">
          <h2 className="font-semibold mb-4">Scoring Result</h2>

          {!result && !loading && (
            <div className="text-gray-400 text-sm py-12 text-center">
              Submit a transaction to see the result.
            </div>
          )}

          {result && (
            <div className="space-y-4">
              {/* Score */}
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <RiskIcon level={result.risk_level} />
                  <div>
                    <div className={`text-3xl font-bold ${riskColor(result.risk_score)}`}>
                      {(result.risk_score * 100).toFixed(1)}%
                    </div>
                    <div className="text-xs text-gray-500 uppercase tracking-wider">
                      {result.risk_level} RISK
                    </div>
                  </div>
                </div>
                {result.is_flagged && (
                  <span className="px-3 py-1 rounded-full text-xs font-medium bg-red-100 text-red-700">
                    FLAGGED
                  </span>
                )}
              </div>

              {/* Progress bar */}
              <div className="w-full bg-gray-200 rounded-full h-2 overflow-hidden">
                <div
                  className={`h-full transition-all ${riskBg(result.risk_score)}`}
                  style={{ width: `${result.risk_score * 100}%` }}
                />
              </div>

              {/* Summary */}
              <div className="pt-4 border-t border-gray-200">
                <p className="text-xs text-gray-500 mb-2">Summary</p>
                <p className="text-sm leading-relaxed">{result.summary}</p>
              </div>

              {/* CBN Codes */}
              {result.cbn_reason_codes?.length > 0 && (
                <div>
                  <p className="text-xs text-gray-500 mb-2">CBN Reason Codes</p>
                  <div className="flex flex-wrap gap-2">
                    {result.cbn_reason_codes.map((code, i) => (
                      <span key={i} className="px-2 py-1 rounded text-xs font-mono bg-blue-50 text-blue-700 border border-blue-200">
                        {code}
                      </span>
                    ))}
                  </div>
                </div>
              )}

              {/* Reasons */}
              {result.primary_reasons?.length > 0 && (
                <div className="pt-4 border-t border-gray-200">
                  <p className="text-xs text-gray-500 mb-3">Why This Was Flagged</p>
                  <div className="space-y-3">
                    {result.primary_reasons.map((r, i) => (
                      <div key={i} className="flex gap-3">
                        <div className="flex-1">
                          <div className="text-sm text-gray-800">{r.description}</div>
                          <div className="flex items-center gap-2 mt-1">
                            <span className="text-xs font-mono text-gray-500">{r.feature}</span>
                            <span className="text-xs px-1.5 py-0.5 rounded bg-gray-100 text-gray-600">
                              {r.cbn_code}
                            </span>
                          </div>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Model contributions */}
              <div className="pt-4 border-t border-gray-200">
                <p className="text-xs text-gray-500 mb-2">Model Ensemble</p>
                <div className="flex gap-4 text-xs text-gray-600">
                  <span>Autoencoder: {(result.model_contributions?.autoencoder * 100).toFixed(0)}%</span>
                  <span>Isolation Forest: {(result.model_contributions?.isolation_forest * 100).toFixed(0)}%</span>
                </div>
              </div>

              {/* Latency */}
              {result.latency_ms !== undefined && (
                <div className="text-xs text-gray-400 pt-2">
                  Scored in {result.latency_ms}ms
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  )
}