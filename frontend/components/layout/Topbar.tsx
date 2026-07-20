'use client';

import { useQuery } from '@tanstack/react-query';
import { apiFetch } from '@/lib/api';
import { ReportData } from '@/lib/types';

export default function Topbar() {
  const { data } = useQuery({
    queryKey: ['topbar-report'],
    queryFn: () => apiFetch<ReportData>('/reports/daily'),
    refetchInterval: 30_000,
  });

  const kpis = data?.kpis;

  return (
    <header className="flex h-16 flex-shrink-0 items-center justify-between border-b border-slate-200 bg-white px-6">
      <div>
        <h1 className="text-base font-semibold text-slate-900">
          Commercial Real Estate Acquisition Platform
        </h1>
        <p className="text-xs text-slate-500">
          {data?.narrative?.slice(0, 80) || 'Loading…'}
        </p>
      </div>
      <div className="flex gap-4">
        <Kpi label="Properties" value={kpis?.total_properties ?? '—'} />
        <Kpi label="Scored" value={kpis?.total_scored ?? '—'} />
        <Kpi label="Emails" value={kpis?.total_emails ?? '—'} />
        <Kpi label="Pending Approvals" value={kpis?.pending_approval ?? '—'} />
      </div>
    </header>
  );
}

function Kpi({ label, value }: { label: string; value: number | string }) {
  return (
    <div className="text-right">
      <div className="text-lg font-bold text-slate-900">{value}</div>
      <div className="text-[10px] uppercase tracking-wide text-slate-500">
        {label}
      </div>
    </div>
  );
}
