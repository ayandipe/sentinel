import { useState } from 'react'
import { Tab, Tabs, TabList, TabPanel } from '../components/ui/Tabs'
import { Button } from '../components/ui/Button'
import { Badge } from '../components/ui/Badge'
import ExplanationPanel from './ExplanationPanel'
import { Copy, Download, Flag, MessageSquare, ExternalLink, ChevronLeft, ChevronRight } from 'lucide-react'
import { format } from 'date-fns'

const TABS = [
  { id: 'explanation', label: 'Explanation', icon: null },
  { id: 'evidence', label: 'Evidence', icon: null },
  { id: 'actions', label: 'Actions', icon: null },
]

export default function AlertDetail({ alert }) {
  const [activeTab, setActiveTab] = useState('explanation')

  return (
    <div className="flex-1 flex flex-col overflow-hidden">
      <div className="p-4 border-b bg-gray-50">
        <div className="flex items-center justify-between mb-4">
          <div>
            <h3 className="text-lg font-semibold text-gray-900">{alert.alert_id}</h3>
            <p className="text-sm text-gray-500">{alert.customer_id} • {format(new Date(alert.timestamp), 'MMMM d, yyyy HH:mm')}</p>
          </div>
          <div className="flex items-center gap-2">
            <Badge variant={alert.risk_level.toLowerCase()}>{alert.risk_level}</Badge>
            <Badge variant="outline">{alert.status.replace('_', ' ')}</Badge>
          </div>
        </div>

        <Tabs value={activeTab} onChange={setActiveTab} className="border-b border-gray-200">
          <TabList className="flex gap-1">
            {TABS.map((tab) => (
              <Tab key={tab.id} value={tab.id} className="px-4 py-2 text-sm">
                {tab.label}
              </Tab>
            ))}
          </TabList>
        </Tabs>
      </div>

      <div className="flex-1 overflow-y-auto">
        <TabPanel value={activeTab}>
          {activeTab === 'explanation' && <ExplanationPanel explanation={alert.explanation} />}
          {activeTab === 'evidence' && <EvidencePanel alert={alert} />}
          {activeTab === 'actions' && <ActionsPanel alert={alert} />}
        </TabPanel>
      </div>
    </div>
  )
}

function EvidencePanel({ alert }) {
  const evidence = {
    transaction: {
      amount: `₦${alert.amount.toLocaleString()}`,
      channel: 'TRANSFER',
      beneficiary_bank: 'GTBank',
      beneficiary_account: '0123456789',
      narration: 'Invoice payment',
      device_id: 'DEV_ABC12345',
      location: 'Lagos',
    },
    customer: {
      kyc_tier: 'Tier 2',
      account_age: '2.3 years',
      pep_status: 'Clear',
      typical_daily_volume: '₦150,000',
      preferred_channels: ['TRANSFER', 'POS', 'USSD'],
    },
    counterparty: {
      risk_score: 0.23,
      account_age: '45 days',
      kyc_tier: 'Tier 1',
      sanctions_match: false,
    },
  }

  return (
    <div className="p-6 space-y-6">
      <section>
        <h4 className="text-sm font-medium text-gray-900 mb-3">Transaction Details</h4>
        <dl className="grid grid-cols-2 gap-4 text-sm">
          {Object.entries(evidence.transaction).map(([key, value]) => (
            <div key={key}>
              <dt className="text-gray-500">{key.replace('_', ' ')}</dt>
              <dd className="font-medium">{value}</dd>
            </div>
          ))}
        </dl>
      </section>

      <section>
        <h4 className="text-sm font-medium text-gray-900 mb-3">Customer Profile</h4>
        <dl className="grid grid-cols-2 gap-4 text-sm">
          {Object.entries(evidence.customer).map(([key, value]) => (
            <div key={key}>
              <dt className="text-gray-500">{key.replace('_', ' ')}</dt>
              <dd className="font-medium">{Array.isArray(value) ? value.join(', ') : value}</dd>
            </div>
          ))}
        </dl>
      </section>

      <section>
        <h4 className="text-sm font-medium text-gray-900 mb-3">Counterparty Risk</h4>
        <dl className="grid grid-cols-2 gap-4 text-sm">
          {Object.entries(evidence.counterparty).map(([key, value]) => (
            <div key={key}>
              <dt className="text-gray-500">{key.replace('_', ' ')}</dt>
              <dd className="font-medium">{typeof value === 'boolean' ? (value ? 'Yes' : 'No') : value}</dd>
            </div>
          ))}
        </dl>
      </section>
    </div>
  )
}

function ActionsPanel({ alert }) {
  const handleFeedback = (decision) => {
    const reason = prompt(`Reason for marking as ${decision}:`)
    if (reason) {
      console.log('Submit feedback:', { alert_id: alert.alert_id, decision, reason })
      alert('Feedback submitted. Model retraining queued.')
    }
  }

  return (
    <div className="p-6 space-y-6">
      <div className="bg-gray-50 rounded-lg p-4">
        <h4 className="text-sm font-medium text-gray-900 mb-3">Quick Actions</h4>
        <div className="flex flex-wrap gap-3">
          <Button variant="outline" onClick={() => handleFeedback('FALSE_POSITIVE')}>
            <Flag className="w-4 h-4 mr-2" />
            Mark False Positive
          </Button>
          <Button variant="outline" onClick={() => handleFeedback('TRUE_POSITIVE')}>
            <Flag className="w-4 h-4 mr-2" />
            Confirm True Positive
          </Button>
          <Button variant="outline" onClick={() => handleFeedback('ESCALATE')}>
            <MessageSquare className="w-4 h-4 mr-2" />
            Escalate
          </Button>
          <Button variant="outline">
            <Download className="w-4 h-4 mr-2" />
            Export Evidence
          </Button>
        </div>
      </div>

      <div className="border-t pt-6">
        <h4 className="text-sm font-medium text-gray-900 mb-3">Audit Trail</h4>
        <div className="space-y-3 text-sm">
          <div className="flex items-center gap-3 text-gray-600">
            <span className="text-gray-400 font-mono">{format(new Date(alert.timestamp), 'MMM d, HH:mm')}</span>
            <span>Alert created</span>
          </div>
          <div className="flex items-center gap-3 text-gray-600">
            <span className="text-gray-400 font-mono">{format(new Date(), 'MMM d, HH:mm')}</span>
            <span>Viewed by analyst</span>
          </div>
        </div>
      </div>
    </div>
  )
}