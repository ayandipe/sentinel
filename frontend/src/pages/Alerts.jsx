import { useState, useCallback } from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import apiClient from '../api/client'
import { Filter, ChevronDown, ChevronUp, Search, AlertTriangle, CheckCircle, XCircle, Clock } from 'lucide-react'
import AlertDashboard from '../components/AlertDashboard'

const RISK_LEVELS = ['', 'LOW', 'MEDIUM', 'HIGH', 'CRITICAL']
const STATUSES = ['', 'open', 'investigating', 'closed_fp', 'closed_tp', 'escalated']

export default function Alerts() {
  return <AlertDashboard />
}