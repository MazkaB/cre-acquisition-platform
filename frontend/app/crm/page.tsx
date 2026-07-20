'use client';

import { useQuery } from '@tanstack/react-query';
import Link from 'next/link';
import { apiFetch } from '@/lib/api';
import { PipelineColumn } from '@/lib/types';
import Card from '@/components/ui/Card';
import { ScoreBadge } from '@/components/ui/Badge';

interface ActivityRow {
  id: string;
  action?: string;
  target_type?: string;
  target_id?: string;
  created_at?: string;
  [k: string]: unknown;
}

export default function CrmPipelinePage() {
  const pipelineQuery = useQuery({
    queryKey: ['crm-pipeline'],
    queryFn: () =>
      apiFetch<PipelineColumn[] | { columns: PipelineColumn[] }>(
        '/crm/pipeline',
      ),
  });
  const activityQuery = useQuery({
    queryKey: ['crm-activity'],
    queryFn: () =>
      apiFetch<ActivityRow[] | { items: ActivityRow[] }>(
        '/crm/activity?limit=50',
      ),
  });

  const columns: PipelineColumn[] = Array.isArray(pipelineQuery.data)
    ? pipelineQuery.data
    : pipelineQuery.data?.columns ?? [];

  const activity: ActivityRow[] = Array.isArray(activityQuery.data)
    ? activityQuery.data
    : activityQuery.data?.items ?? [];

  return (
    <div className="space-y-4 p-6">
      <div>
        <h2 className="text-xl font-semibold text-slate-900">
          CRM Pipeline
        </h2>
        <p className="text-sm text-slate-600">
          {columns.reduce((n, c) => n + (c.items?.length ?? 0), 0)} deals ·{' '}
          {columns.length} stages
        </p>
      </div>

      {pipelineQuery.error && (
        <div className="rounded-md border border-rose-200 bg-rose-50 p-2 text-xs text-rose-700">
          {String((pipelineQuery.error as Error).message)}
        </div>
      )}

      <div className="overflow-x-auto pb-2">
        <div className="flex gap-3" style={{ minWidth: 'max-content' }}>
          {columns.length === 0 && !pipelineQuery.isLoading && (
            <div className="w-full py-12 text-center text-sm text-slate-400">
              No pipeline stages yet.
            </div>
          )}
          {columns.map((col) => (
            <div
              key={col.status}
              className="flex w-64 flex-shrink-0 flex-col rounded-lg bg-slate-100"
            >
              <div className="flex items-center justify-between border-b border-slate-200 px-3 py-2">
                <span className="text-xs font-semibold uppercase tracking-wide text-slate-700">
                  {col.status.replace('_', ' ')}
                </span>
                <span className="rounded-full bg-slate-300 px-2 text-xs font-medium text-slate-700">
                  {col.items?.length ?? 0}
                </span>
              </div>
              <div className="flex flex-col gap-2 p-2">
                {(col.items ?? []).map((item) => (
                  <Link key={item.id} href={`/properties/${item.id}`}>
                    <div className="cursor-pointer rounded-md border border-slate-200 bg-white p-2 shadow-sm transition hover:border-brand-400 hover:shadow">
                      <div className="flex items-start justify-between gap-2">
                        <div className="font-mono text-[11px] text-slate-500">
                          {item.parcel_id}
                        </div>
                        <ScoreBadge score={item.acquisition_score} />
                      </div>
                      <div className="mt-1 text-xs font-medium text-slate-800">
                        {item.address || item.parcel_id}
                      </div>
                      {(item.city || item.state) && (
                        <div className="text-[11px] text-slate-500">
                          {[item.city, item.state]
                            .filter(Boolean)
                            .join(', ')}
                        </div>
                      )}
                    </div>
                  </Link>
                ))}
                {(col.items?.length ?? 0) === 0 && (
                  <div className="py-4 text-center text-xs text-slate-400">
                    empty
                  </div>
                )}
              </div>
            </div>
          ))}
        </div>
      </div>

      <Card title="Activity Timeline" subtitle={`${activity.length} recent events`}>
        {activityQuery.isLoading ? (
          <div className="py-6 text-center text-sm text-slate-400">
            Loading…
          </div>
        ) : activityQuery.error ? (
          <div className="py-4 text-center text-sm text-rose-600">
            {String((activityQuery.error as Error).message)}
          </div>
        ) : activity.length === 0 ? (
          <div className="py-6 text-center text-sm text-slate-400">
            No activity recorded.
          </div>
        ) : (
          <ol className="relative space-y-3 border-l border-slate-200 pl-4">
            {activity.map((a) => (
              <li key={a.id} className="relative">
                <span className="absolute -left-[21px] top-1 h-2.5 w-2.5 rounded-full bg-brand-500" />
                <div className="flex flex-wrap items-baseline justify-between gap-2">
                  <div className="text-sm font-medium text-slate-900">
                    {a.action || 'event'}
                  </div>
                  <div className="text-xs text-slate-400">
                    {a.created_at
                      ? new Date(a.created_at).toLocaleString()
                      : ''}
                  </div>
                </div>
                {(a.target_type || a.target_id) && (
                  <div className="text-xs text-slate-500">
                    {a.target_type && <span>{a.target_type}: </span>}
                    {a.target_id && (
                      <span className="font-mono">{a.target_id}</span>
                    )}
                  </div>
                )}
              </li>
            ))}
          </ol>
        )}
      </Card>
    </div>
  );
}
