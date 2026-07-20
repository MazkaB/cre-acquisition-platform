'use client';

import { useState } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import Link from 'next/link';
import { API_BASE, apiFetch } from '@/lib/api';
import { ReportData } from '@/lib/types';
import Card from '@/components/ui/Card';
import Button from '@/components/ui/Button';

export default function ReportsPage() {
  const queryClient = useQueryClient();
  const [exporting, setExporting] = useState(false);
  const [exportError, setExportError] = useState('');

  const { data, isLoading, error, isFetching } = useQuery({
    queryKey: ['report-daily'],
    queryFn: () => apiFetch<ReportData>('/reports/daily'),
  });

  async function handleExport() {
    setExporting(true);
    setExportError('');
    try {
      const res = await fetch(`${API_BASE}/outreach/export`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: 'Bearer local-dev-token',
        },
        body: JSON.stringify({ channel: 'email' }),
      });
      if (!res.ok) {
        throw new Error(`Export failed: ${res.status}`);
      }
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = 'outreach-export.csv';
      a.click();
      URL.revokeObjectURL(url);
    } catch (e) {
      setExportError(String((e as Error).message));
    } finally {
      setExporting(false);
    }
  }

  const k = data?.kpis;

  return (
    <div className="space-y-4 p-6">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h2 className="text-xl font-semibold text-slate-900">Daily Report</h2>
          <p className="text-sm text-slate-600">
            {data?.generated_at
              ? `Generated ${new Date(data.generated_at).toLocaleString()}`
              : 'Latest narrative from the reporting agent.'}
          </p>
        </div>
        <div className="flex gap-2">
          <Button
            variant="secondary"
            onClick={() => queryClient.invalidateQueries({ queryKey: ['report-daily'] })}
            loading={isFetching}
          >
            Refresh
          </Button>
          <Button onClick={handleExport} loading={exporting}>
            Export CSV
          </Button>
        </div>
      </div>

      {exportError && (
        <div className="rounded-md border border-rose-200 bg-rose-50 p-2 text-xs text-rose-700">
          {exportError}
        </div>
      )}

      {isLoading ? (
        <div className="py-12 text-center text-sm text-slate-400">Loading…</div>
      ) : error ? (
        <div className="py-4 text-center text-sm text-rose-600">
          {String((error as Error).message)}
        </div>
      ) : (
        <>
          <Card title="Narrative">
            <p className="whitespace-pre-line text-sm text-slate-700">
              {data?.narrative || 'No narrative available.'}
            </p>
          </Card>

          {k && (
            <div className="grid grid-cols-2 gap-4 md:grid-cols-5">
              <StatCard
                label="Properties"
                value={k.total_properties}
                color="bg-brand-600"
              />
              <StatCard
                label="Scored"
                value={k.total_scored}
                color="bg-emerald-600"
              />
              <StatCard
                label="Emails"
                value={k.total_emails}
                color="bg-violet-600"
              />
              <StatCard
                label="Pending Approval"
                value={k.pending_approval}
                color="bg-amber-600"
              />
              <StatCard
                label="Agent Runs (24h)"
                value={k.agent_runs_24h}
                color="bg-slate-700"
              />
            </div>
          )}

          <Card title="Top Opportunity">
            {data?.top_opportunity ? (
              <p className="text-sm text-slate-700">{data.top_opportunity}</p>
            ) : (
              <div className="text-sm text-slate-400">
                No top opportunity recorded.{' '}
                <Link
                  href="/ranking"
                  className="text-brand-600 hover:underline"
                >
                  View ranking →
                </Link>
              </div>
            )}
          </Card>
        </>
      )}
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
