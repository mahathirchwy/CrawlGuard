export interface DatasetSummary { name: string; label: string; count: number }

const apiBase = import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000/api/v1'

export async function getDatasetSummary(): Promise<DatasetSummary[]> {
  const response = await fetch(`${apiBase}/datasets/summary`)
  if (!response.ok) throw new Error(`Dataset summary request failed: ${response.status}`)
  return response.json() as Promise<DatasetSummary[]>
}
