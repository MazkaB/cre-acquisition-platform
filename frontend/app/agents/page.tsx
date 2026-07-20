'use client';

import { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { apiFetch } from '@/lib/api';
import { AgentRun } from '@/lib/types';
import Card from '@/components/ui/Card';
import Button from '@/components/ui/Button';

const inputCls =
  'rounded-md border border-slate-300 px-2 py-1 text-sm focus:border-brand-500 focus:outline-none';

const AGENT_NAMES = [
  'CEO',
  'search',
  'gis',
  'satellite',
  'traffic',
  'zoning',
  'scoring',
  'owner_intel',
  'contact_enrichment',
  'email_personalization',
  'campaign',
  'voice',
  'crm',
  'reporting',
];

const STATUS_OPTIONS = ['success', 'running', 'failed', 'pending'];

function statusDotColor(status: string): string {
  switch (status) {
    case 'success':
      return 'bg-emerald-500';
    case 'running':
      return 'bg-blue-500';
    case 'failed':
      return 'bg-rose-500';
    case 'pending':
      return 'bg-amber-500';
    default:
      return 'bg-slate-400';
  }
}

export default function AgentsPage() {
  const queryClient = useQueryClient();
  const [agentFilter, setAgentFilter] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [detailId, setDetailId] = useState<string | null>(null);

  const { data, isLoading, error } = useQuery({
    queryKey: ['agent-runs'],
    queryFn: () =>
      apiFetch<AgentRun[] | { items: AgentRun[] }>('/agents/runs?limit=100'),
    refetchInterval: 15_000,
  });

  const allRuns: AgentRun[] = Array.isArray(data) ? data : data?.items ?? [];

  const runs = allRuns.filter(
    (r) =>
      (!agentFilter || r.agent_name === agentFilter) &&
      (!statusFilter || r.status === statusFilter),
  );

  // CEO plan
  const ceoMutation = useMutation({
    mutationFn: () =>
      apiFetch('/agents/run/ceo', { method: 'POST' }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['agent-runs'] }),
  });

  // Discovery form
  const [bboxInput, setBboxInput] = useState('-95.4,29.7,-95.3,29.8');
  const [bboxError, setBboxError] = useState('');
  const discoveryMutation = useMutation({
    mutationFn: (bbox: number[]) =>
      apiFetch('/agents/run/discovery', {
        method: 'POST',
        body: JSON.stringify(bbox),
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['agent-runs'] });
      setBboxError('');
    },
    onError: (e) => setBboxError(String((e as Error).message)),
  });

  function runDiscovery() {
    setBboxError('');
    const parts = bboxInput
      .split(',')
      .map((s) => parseFloat(s.trim()));
    if (parts.length !== 4 || parts.some((n) => Number.isNaN(n))) {
      setBboxError('bbox must be 4 comma-separated numbers');
      return;
    }
    discoveryMutation.mutate(parts);
  }

  const totalCost = runs.reduce((sum, r) => sum + (r.cost_usd ?? 0), 0);

  return (
    <div className="space-y-4 p-6">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h2 className="text-xl font-semibold text-slate-900">
            Agent Monitoring Console
          </h2>
          <p className="text-sm text-slate-600">
            {runs.length} runs shown · total cost $
            {totalCost.toFixed(6)}
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Button
            onClick={() => ceoMutation.mutate()}
            loading={ceoMutation.isPending}
          >
            Run CEO Plan
          </Button>
        </div>
      </div>

      <Card title="Discovery Run">
        <div className="flex flex-wrap items-end gap-2">
          <label className="flex flex-col gap-1 text-xs text-slate-600">
            Bounding Box (minLng,minLat,maxLng,maxLat)
            <input
              className={inputCls}
              value={bboxInput}
              onChange={(e) => setBboxInput(e.target.value)}
              style={{ minWidth: 300 }}
            />
          </label>
          <Button
            onClick={runDiscovery}
            loading={discoveryMutation.isPending}
          >
            Run Discovery
          </Button>
        </div>
        {bboxError && (
          <div className="mt-2 text-xs text-rose-600">{bboxError}</div>
        )}
        {discoveryMutation.isSuccess && (
          <div className="mt-2 text-xs text-emerald-600">
            Discovery started.
          </div>
        )}
      </Card>

      <Card
        title="Runs"
        actions={
          <div className="flex gap-2">
            <select
              className={inputCls}
              value={agentFilter}
              onChange={(e) => setAgentFilter(e.target.value)}
            >
              <option value="">all agents</option>
              {AGENT_NAMES.map((n) => (
                <option key={n} value={n}>
                  {n}
                </option>
              ))}
            </select>
            <select
              className={inputCls}
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
            >
              <option value="">any status</option>
              {STATUS_OPTIONS.map((s) => (
                <option key={s} value={s}>
                  {s}
                </option>
              ))}
            </select>
          </div>
        }
      >
        {isLoading ? (
          <div className="py-8 text-center text-sm text-slate-400">
            Loading…
          </div>
        ) : error ? (
          <div className="py-4 text-center text-sm text-rose-600">
            {String((error as Error).message)}
          </div>
        ) : runs.length === 0 ? (
          <div className="py-8 text-center text-sm text-slate-400">
            No agent runs.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-slate-200 text-xs uppercase tracking-wide text-slate-500">
                <tr>
                  <th className="px-2 py-2">Agent</th>
                  <th className="px-2 py-2">Status</th>
                  <th className="px-2 py-2 text-right">Latency</th>
                  <th className="px-2 py-2 text-right">Tok In</th>
                  <th className="px-2 py-2 text-right">Tok Out</th>
                  <th className="px-2 py-2 text-right">Cost</th>
                  <th className="px-2 py-2">Started</th>
                  <th className="px-2 py-2">Ended</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {runs.map((r) => (
                  <tr
                    key={r.id}
                    className="cursor-pointer hover:bg-slate-50"
                    onClick={() => setDetailId(r.id)}
                  >
                    <td className="px-2 py-2 font-mono text-xs">
                      {r.agent_name}
                    </td>
                    <td className="px-2 py-2">
                      <span className="inline-flex items-center gap-1.5 text-xs">
                        <span
                          className={`inline-block h-2 w-2 rounded-full ${statusDotColor(
                            r.status,
                          )}`}
                        />
                        {r.status}
                      </span>
                    </td>
                    <td className="px-2 py-2 text-right">
                      {r.latency_ms != null ? `${r.latency_ms}ms` : '—'}
                    </td>
                    <td className="px-2 py-2 text-right">
                      {r.llm_tokens_in ?? '—'}
                    </td>
                    <td className="px-2 py-2 text-right">
                      {r.llm_tokens_out ?? '—'}
                    </td>
                    <td className="px-2 py-2 text-right font-mono text-xs">
                      {r.cost_usd != null
                        ? `$${r.cost_usd.toFixed(6)}`
                        : '—'}
                    </td>
                    <td className="px-2 py-2 text-xs text-slate-500">
                      {r.started_at
                        ? new Date(r.started_at).toLocaleString()
                        : '—'}
                    </td>
                    <td className="px-2 py-2 text-xs text-slate-500">
                      {r.ended_at
                        ? new Date(r.ended_at).toLocaleString()
                        : '—'}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>

      {detailId && (
        <RunDetailModal id={detailId} onClose={() => setDetailId(null)} />
      )}
    </div>
  );
}

function RunDetailModal({
  id,
  onClose,
}: {
  id: string;
  onClose: () => void;
}) {
  const { data, isLoading, error } = useQuery({
    queryKey: ['agent-run', id],
    queryFn: () => apiFetch<Record<string, unknown>>(`/agents/runs/${id}`),
  });

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 p-4"
      onClick={onClose}
    >
      <div
        className="max-h-[80vh] w-full max-w-3xl overflow-auto rounded-lg bg-white p-4 shadow-xl"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="mb-3 flex items-center justify-between">
          <h3 className="text-sm font-semibold text-slate-900">
            Agent Run · <span className="font-mono">{id}</span>
          </h3>
          <Button variant="ghost" onClick={onClose}>
            Close
          </Button>
        </div>
        {isLoading ? (
          <div className="py-8 text-center text-sm text-slate-400">
            Loading…
          </div>
        ) : error ? (
          <div className="py-4 text-center text-sm text-rose-600">
            {String((error as Error).message)}
          </div>
        ) : (
          <pre className="overflow-auto rounded-md bg-slate-50 p-3 text-xs">
            {JSON.stringify(data, null, 2)}
          </pre>
        )}
      </div>
    </div>
  );
}
