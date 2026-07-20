'use client';

import { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useParams } from 'next/navigation';
import Link from 'next/link';
import { apiFetch } from '@/lib/api';
import { LatestScores, Owner, PropertyDetail } from '@/lib/types';
import Card from '@/components/ui/Card';
import Badge from '@/components/ui/Badge';
import { ScoreBadge } from '@/components/ui/Badge';
import Button from '@/components/ui/Button';

const STATUS_OPTIONS = [
  'discovered',
  'analyzing',
  'qualified',
  'contacted',
  'interested',
  'negotiating',
  'under_contract',
  'closed',
];

const inputCls =
  'rounded-md border border-slate-300 px-2 py-1 text-sm focus:border-brand-500 focus:outline-none';

type InsightTrace = {
  agent?: string;
  status?: string;
  latency_ms?: number;
};

type InsightJson = {
  executive_summary?: string;
  pros?: string[];
  cons?: string[];
  investment_thesis?: string;
  redevelopment_potential?: string;
  risk_assessment?: string;
  comparables?: Array<Record<string, unknown>>;
  trace?: InsightTrace[];
} & Record<string, unknown>;

export default function PropertyDetailPage() {
  const params = useParams();
  const id = String(params.id);
  const queryClient = useQueryClient();

  const propertyQuery = useQuery({
    queryKey: ['property', id],
    queryFn: () => apiFetch<PropertyDetail>(`/properties/${id}`),
    enabled: !!id,
  });
  const insightsQuery = useQuery({
    queryKey: ['property-insights', id],
    queryFn: () => apiFetch<InsightJson>(`/properties/${id}/insights`),
    enabled: !!id,
  });

  const [statusValue, setStatusValue] = useState<string>('');

  const statusMutation = useMutation({
    mutationFn: (newStatus: string) =>
      apiFetch(`/properties/${id}/status`, {
        method: 'PATCH',
        body: JSON.stringify({ status: newStatus }),
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['property', id] });
    },
  });

  const [pipelineResult, setPipelineResult] = useState<InsightJson | null>(null);
  const pipelineMutation = useMutation({
    mutationFn: () =>
      apiFetch<InsightJson>(`/properties/${id}/run-pipeline`, {
        method: 'POST',
      }),
    onSuccess: (data) => {
      setPipelineResult(data);
      queryClient.invalidateQueries({ queryKey: ['property', id] });
      queryClient.invalidateQueries({ queryKey: ['property-insights', id] });
    },
  });

  const p = propertyQuery.data;
  const insights = insightsQuery.data;
  const owner: Owner | null | undefined = p?.owner;
  const scores = p?.latest_scores;

  return (
    <div className="space-y-4 p-6">
      <div className="flex items-center justify-between">
        <div>
          <Link
            href="/properties"
            className="text-xs text-brand-600 hover:underline"
          >
            ← Back to properties
          </Link>
          <h2 className="mt-1 text-xl font-semibold text-slate-900">
            {p?.address || p?.parcel_id || 'Property'}
          </h2>
          <p className="text-sm text-slate-600">
            {[p?.city, p?.state].filter(Boolean).join(', ') || 'Parcel detail'}
          </p>
        </div>
        <div className="flex items-center gap-2">
          <ScoreBadge score={p?.acquisition_score} />
          <Button
            onClick={() => pipelineMutation.mutate()}
            loading={pipelineMutation.isPending}
          >
            Run Full Pipeline
          </Button>
        </div>
      </div>

      {propertyQuery.isLoading && (
        <div className="py-8 text-center text-sm text-slate-400">Loading…</div>
      )}
      {propertyQuery.error && (
        <div className="py-4 text-center text-sm text-rose-600">
          {String((propertyQuery.error as Error).message)}
        </div>
      )}

      {p && (
        <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
          {/* Overview */}
          <Card
            title="Overview"
            className="lg:col-span-2"
            actions={
              <div className="flex items-center gap-2 text-xs text-slate-600">
                Status
                <select
                  className={inputCls}
                  value={statusValue || p.status}
                  onChange={(e) => {
                    setStatusValue(e.target.value);
                    statusMutation.mutate(e.target.value);
                  }}
                  disabled={statusMutation.isPending}
                >
                  {STATUS_OPTIONS.map((s) => (
                    <option key={s} value={s}>
                      {s}
                    </option>
                  ))}
                </select>
              </div>
            }
          >
            <dl className="grid grid-cols-2 gap-x-6 gap-y-2 text-sm">
              <Row label="Address" value={p.address || '—'} />
              <Row label="Parcel ID" value={p.parcel_id} mono />
              <Row
                label="Acreage"
                value={p.acreage != null ? `${p.acreage.toFixed(2)} ac` : '—'}
              />
              <Row label="Zoning Code" value={p.zoning_code || '—'} />
              <Row label="Road Class" value={p.road_class || '—'} />
              <Row label="Land Use" value={p.landuse || '—'} />
              <Row
                label="Corner Lot"
                value={p.is_corner ? 'Yes' : 'No'}
              />
              <Row
                label="Signalized"
                value={p.is_signalized ? 'Yes' : 'No'}
              />
              <Row label="County" value={p.county || '—'} />
              <Row label="ZIP" value={p.zip || '—'} />
            </dl>
          </Card>

          {/* Owner */}
          <Card title="Owner">
            {!owner ? (
              <div className="text-sm text-slate-400">No owner on record.</div>
            ) : (
              <div className="space-y-2 text-sm">
                <div className="font-semibold text-slate-900">
                  {owner.owner_name || 'Unknown'}
                </div>
                {owner.entity_name && (
                  <div className="text-slate-600">{owner.entity_name}</div>
                )}
                <div className="text-slate-600">
                  {owner.email || '— email'}
                </div>
                <div className="text-slate-600">
                  {owner.phone || '— phone'}
                </div>
                <div className="text-slate-600">
                  {owner.mailing_address || '— address'}
                </div>
                <div className="flex flex-wrap items-center gap-2 pt-2">
                  <Badge color="gray">
                    conf {(owner.confidence * 100).toFixed(0)}%
                  </Badge>
                  {owner.simulated && <Badge color="amber">simulated</Badge>}
                  {owner.dnc_listed ? (
                    <Badge color="red">DNC LISTED</Badge>
                  ) : (
                    <Badge color="green">not on DNC</Badge>
                  )}
                </div>
              </div>
            )}
          </Card>

          {/* AI Insights */}
          <Card
            title="AI Insights"
            className="lg:col-span-2"
            actions={
              insightsQuery.isFetching ? (
                <span className="text-xs text-slate-400">refreshing…</span>
              ) : undefined
            }
          >
            {insightsQuery.isLoading ? (
              <div className="text-sm text-slate-400">Loading…</div>
            ) : insightsQuery.error ? (
              <div className="text-sm text-rose-600">
                {String((insightsQuery.error as Error).message)}
              </div>
            ) : !insights ? (
              <div className="text-sm text-slate-400">
                No insights yet. Run the pipeline.
              </div>
            ) : (
              <div className="space-y-3 text-sm">
                {insights.executive_summary && (
                  <p className="text-slate-700">{insights.executive_summary}</p>
                )}
                {(insights.pros?.length || insights.cons?.length) && (
                  <div className="grid grid-cols-2 gap-4">
                    <div>
                      <div className="mb-1 text-xs font-semibold uppercase tracking-wide text-emerald-600">
                        Pros
                      </div>
                      <ul className="list-disc space-y-1 pl-5 text-slate-700">
                        {(insights.pros || []).map((x, i) => (
                          <li key={i}>{String(x)}</li>
                        ))}
                      </ul>
                    </div>
                    <div>
                      <div className="mb-1 text-xs font-semibold uppercase tracking-wide text-rose-600">
                        Cons
                      </div>
                      <ul className="list-disc space-y-1 pl-5 text-slate-700">
                        {(insights.cons || []).map((x, i) => (
                          <li key={i}>{String(x)}</li>
                        ))}
                      </ul>
                    </div>
                  </div>
                )}
                {insights.investment_thesis && (
                  <Block label="Investment Thesis" value={insights.investment_thesis} />
                )}
                {insights.redevelopment_potential && (
                  <Block
                    label="Redevelopment Potential"
                    value={insights.redevelopment_potential}
                  />
                )}
                {insights.risk_assessment && (
                  <Block label="Risk Assessment" value={insights.risk_assessment} />
                )}
                {insights.comparables && insights.comparables.length > 0 && (
                  <div>
                    <div className="mb-1 text-xs font-semibold uppercase tracking-wide text-slate-500">
                      Comparables
                    </div>
                    <pre className="overflow-x-auto rounded-md bg-slate-50 p-2 text-xs">
                      {JSON.stringify(insights.comparables, null, 2)}
                    </pre>
                  </div>
                )}
              </div>
            )}
          </Card>

          {/* Scores */}
          <Card title="Scores Breakdown">
            {!scores ? (
              <div className="text-sm text-slate-400">
                No scores yet.
              </div>
            ) : (
              <ScoreBars scores={scores} />
            )}
          </Card>
        </div>
      )}

      {/* Pipeline trace */}
      {pipelineMutation.isError && (
        <div className="rounded-md border border-rose-200 bg-rose-50 p-3 text-sm text-rose-700">
          Pipeline error: {String((pipelineMutation.error as Error).message)}
        </div>
      )}
      {pipelineResult && (
        <Card title="Pipeline Trace">
          {pipelineResult.trace && pipelineResult.trace.length > 0 ? (
            <ul className="divide-y divide-slate-100">
              {pipelineResult.trace.map((t, i) => (
                <li
                  key={i}
                  className="flex items-center justify-between py-2 text-sm"
                >
                  <div className="flex items-center gap-2">
                    <span className="font-mono text-xs text-slate-700">
                      {t.agent || `step-${i}`}
                    </span>
                    <span
                      className={
                        t.status === 'success'
                          ? 'text-emerald-600'
                          : t.status === 'failed'
                            ? 'text-rose-600'
                            : 'text-amber-600'
                      }
                    >
                      ● {t.status}
                    </span>
                  </div>
                  <span className="text-xs text-slate-500">
                    {t.latency_ms != null ? `${t.latency_ms}ms` : '—'}
                  </span>
                </li>
              ))}
            </ul>
          ) : (
            <pre className="overflow-x-auto rounded-md bg-slate-50 p-2 text-xs">
              {JSON.stringify(pipelineResult, null, 2)}
            </pre>
          )}
        </Card>
      )}
    </div>
  );
}

function Row({
  label,
  value,
  mono,
}: {
  label: string;
  value: string;
  mono?: boolean;
}) {
  return (
    <div className="flex flex-col">
      <dt className="text-xs uppercase tracking-wide text-slate-500">{label}</dt>
      <dd className={mono ? 'font-mono text-slate-900' : 'text-slate-900'}>
        {value}
      </dd>
    </div>
  );
}

function Block({ label, value }: { label: string; value: string }) {
  return (
    <div>
      <div className="mb-1 text-xs font-semibold uppercase tracking-wide text-slate-500">
        {label}
      </div>
      <p className="text-slate-700">{value}</p>
    </div>
  );
}

function ScoreBars({ scores }: { scores: LatestScores }) {
  const entries = Object.entries(scores).filter(
    ([k, v]) =>
      typeof v === 'number' &&
      k.endsWith('_score') &&
      k !== 'acquisition_score',
  ) as [string, number][];
  const bars: Array<{ label: string; value: number }> = [
    { label: 'Acquisition', value: scores.acquisition_score },
    ...(entries.map(([k, v]) => ({
      label: k.replace('_score', ''),
      value: v,
    })) as Array<{ label: string; value: number }>),
  ];

  return (
    <div className="space-y-2">
      {bars.map((b) => (
        <ScoreBar key={b.label} label={b.label} value={b.value} />
      ))}
      <div className="pt-1 text-xs text-slate-500">
        confidence: {((scores.confidence ?? 0) * 100).toFixed(0)}%
      </div>
    </div>
  );
}

function ScoreBar({ label, value }: { label: string; value: number }) {
  const pct = Math.max(0, Math.min(100, value));
  const color =
    pct >= 75 ? 'bg-emerald-500' : pct >= 60 ? 'bg-blue-500' : pct >= 40 ? 'bg-amber-500' : 'bg-rose-500';
  return (
    <div>
      <div className="flex justify-between text-xs text-slate-600">
        <span className="capitalize">{label}</span>
        <span>{pct.toFixed(0)}</span>
      </div>
      <div className="h-2 w-full overflow-hidden rounded bg-slate-100">
        <div className={`h-full ${color}`} style={{ width: `${pct}%` }} />
      </div>
    </div>
  );
}
