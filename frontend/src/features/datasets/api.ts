export interface DatasetSummary { name: string; label: string; count: number }

export interface Batch {
  id: string
  dataset_name: string
  source: string
  status: string
  records_received: number
  inserted_count: number
  updated_count: number
  duplicate_count: number
  rejected_count: number
  attempt: number
  replay_of: string | null
  started_at: string
  completed_at: string | null
}

export interface Incident {
  id: string
  batch_id: string | null
  dataset_name: string
  category: string
  severity: string
  message: string
  created_at: string
}

export interface Benchmark {
  id: string
  records_per_dataset: number
  total_records: number
  elapsed_ms: number
  records_per_second: number
  dataset_results: Record<string, { received: number; inserted: number; updated: number; duplicates: number; rejected: number; status: string }>
  created_at: string
}

export interface DashboardMetrics {
  datasets: DatasetSummary[]
  total_records: number
  total_batches: number
  successful_batches: number
  failed_batches: number
  open_incidents: number
  recent_batches: Batch[]
  incidents: Incident[]
  benchmarks: Benchmark[]
}

const apiBase = import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000/api/v1'

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${apiBase}${path}`, {
    ...init,
    headers: { 'Content-Type': 'application/json', ...init?.headers },
  })
  if (!response.ok) {
    let detail = `${response.status} ${response.statusText}`
    try { detail = (await response.json()).detail ?? detail } catch { /* keep status text */ }
    throw new Error(detail)
  }
  return response.json() as Promise<T>
}

export const getDashboardMetrics = () => request<DashboardMetrics>('/dashboard/metrics')
export const runGuidedDemo = () => request<{ batches: Batch[]; defect_batch_id: string }>('/demo/run', { method: 'POST' })
export const recoverGuidedDemo = () => request<Batch>('/demo/recover', { method: 'POST' })
export const runBenchmark = (recordsPerDataset: number) => request<Benchmark>('/benchmarks/run', {
  method: 'POST', body: JSON.stringify({ records_per_dataset: recordsPerDataset }),
})
export const replayBatch = (id: string) => request<Batch>(`/ingestion/batches/${id}/replay`, { method: 'POST' })
