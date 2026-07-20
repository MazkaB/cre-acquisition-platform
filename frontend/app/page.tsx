'use client';

import { useQuery } from '@tanstack/react-query';
import Link from 'next/link';
import { apiFetch } from '@/lib/api';
import { AgentRun, Property, ReportData } from '@/lib/types';
import Card from '@/components/ui/Card';
import { ScoreBadge } from '@/components/ui/Badge';

export default function ExecutiveDashboard() {
  const report = useQuery({
    queryKey: ['report-daily'],
    queryFn: () => apiFetch<ReportData>('/reports/daily'),
    refetchInterval: 60_000,
  });
  const top = useQuery({
    queryKey: ['top-properties'],
    queryFn: () =>
      apiFetch<{ items: Property[] }>('/properties?page=1&page_size=5&min_score=0'),
  });
  const runs = useQuery({
    queryKey: ['recent-runs'],
    queryFn: () => apiFetch<AgentRun[]>('/agents/runs?limit=8'),
    refetchInterval: 10_000,
  });

  const k = report.data?.kpis;

  return (
    <div className="space-y-4 p-6">
      <div>
        <h2 className="text-xl font-semibold text-slate-900">
          Executive Dashboard
        </h2>
        <p className="text-sm text-slate-600">
          {report.data?.narrative ||
            'Loading daily report… (requires backend + DB up)'}
        </p>
      </div>

      <div className="grid grid-cols-1 gap-4 md:grid-cols-5">
        <StatCard label="Properties Discovered" value={k?.total_properties ?? '—'} color="bg-brand-600" />
        <StatCard label="Properties Scored" value={k?.total_scored ?? '—'} color="bg-emerald-600" />
        <StatCard label="Emails Drafted" value={k?.total_emails ?? '—'} color="bg-violet-600" />
        <StatCard label="Pending Approvals" value={k?.pending_approval ?? '—'} color="bg-amber-600" />
        <StatCard label="Agent Runs (24h)" value={k?.agent_runs_24h ?? '—'} color="bg-slate-700" />
      </div>

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
        <Card
          title="Top Opportunities"
          subtitle="Highest acquisition score"
          className="lg:col-span-2"
          actions={
            <Link href="/ranking" className="text-xs text-brand-600">
              View all →
            </Link>
          }
        >
          {top.data?.items?.length ? (
            <ul className="divide-y divide-slate-100">
              {top.data.items.map((p) => (
                <li key={p.id} className="flex items-center justify-between py-2">
                  <div>
                    <Link
                      href={`/properties/${p.id}`}
                      className="text-sm font-medium text-brand-700 hover:underline"
                    >
                      {p.address || p.parcel_id}
                    </Link>
                    <div className="text-xs text-slate-500">
                      {[p.city, p.state].filter(Boolean).join(', ')} ·{' '}
                      {p.landuse || 'unknown'} · {p.acreage?.toFixed(2)} ac
                    </div>
                  </div>
                  <div className="flex items-center gap-3">
                    <ScoreBadge score={p.acquisition_score} />
                    <Link
                      href={`/properties/${p.id}`}
                      className="text-xs text-brand-600"
                    >
                      Detail →
                    </Link>
                  </div>
                </li>
              ))}
            </ul>
          ) : (
            <EmptyState message="No properties yet. Run discovery first." />
          )}
        </Card>

        <Card
          title="Recent Agent Activity"
          subtitle="Latest LangGraph runs"
          actions={
            <Link href="/agents" className="text-xs text-brand-600">
              Console →
            </Link>
          }
        >
          {runs.data?.length ? (
            <ul className="space-y-2">
              {runs.data.map((r) => (
                <li
                  key={r.id}
                  className="flex items-center justify-between text-xs"
                >
                  <div>
                    <span className="font-mono">{r.agent_name}</span>{' '}
                    <span
                      className={`inline-flex items-center gap-1.5 ${
                        r.status === 'success'
                          ? 'text-emerald-600'
                          : r.status === 'failed'
                            ? 'text-rose-600'
                            : 'text-amber-600'
                      }`}
                    >
                      <span
                        className={`inline-block h-2 w-2 rounded-full ${
                          r.status === 'success'
                            ? 'bg-emerald-500'
                            : r.status === 'failed'
                              ? 'bg-rose-500'
                              : 'bg-amber-500'
                        }`}
                      />
                      {r.status}
                    </span>
                  </div>
                  <div className="text-slate-500">
                    {r.latency_ms}ms · {r.llm_tokens_in ?? 0}+{r.llm_tokens_out ?? 0} tok
                  </div>
                </li>
              ))}
            </ul>
          ) : (
            <EmptyState message="No agent runs yet." />
          )}
        </Card>
      </div>

      <Card
        title="Pipeline Snapshot"
        actions={
          <Link href="/crm" className="text-xs text-brand-600">
            Open CRM →
          </Link>
        }
      >
        <PipelineMini />
      </Card>
    </div>
  );
}

function StatCard({
  label,
  value,
  color,
}: {
  label: string;
  value: number | string;
  color: string;
}) {
  return (
    <div className="rounded-lg border border-slate-200 bg-white p-4 shadow-sm">
      <div className={`mb-2 h-1 w-10 rounded ${color}`} />
      <div className="text-2xl font-bold text-slate-900">{value}</div>
      <div className="text-xs uppercase tracking-wide text-slate-500">
        {label}
      </div>
    </div>
  );
}

function EmptyState({ message }: { message: string }) {
  return (
    <div className="flex h-24 items-center justify-center text-sm text-slate-400">
      {message}
    </div>
  );
}

function PipelineMini() {
  const { data } = useQuery({
    queryKey: ['crm-summary'],
    queryFn: () =>
      apiFetch<{ status_counts: Record<string, number> }>('/crm/summary'),
  });
  const counts = data?.status_counts || {};
  const stages = [
    'discovered',
    'analyzing',
    'qualified',
    'contacted',
    'interested',
    'negotiating',
    'under_contract',
    'closed',
  ];
  return (
    <div className="flex gap-2 overflow-x-auto pb-2">
      {stages.map((s) => (
        <div
          key={s}
          className="flex min-w-[120px] flex-col rounded-md border border-slate-200 bg-slate-50 p-3"
        >
          <div className="text-[10px] uppercase tracking-wide text-slate-500">
            {s.replace('_', ' ')}
          </div>
          <div className="text-xl font-bold text-slate-900">
            {counts[s] ?? 0}
          </div>
        </div>
      ))}
    </div>
  );
}
