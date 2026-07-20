'use client';

import { useMemo, useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import Link from 'next/link';
import { apiFetch } from '@/lib/api';
import { AuditEntry } from '@/lib/types';
import Card from '@/components/ui/Card';

type FilterKey = 'All' | 'CRM' | 'Email' | 'Export' | 'Pipeline' | 'Settings';

const FILTERS: FilterKey[] = ['All', 'CRM', 'Email', 'Export', 'Pipeline', 'Settings'];

// Map filter buckets to action/target substrings for matching
const FILTER_MATCHERS: Record<Exclude<FilterKey, 'All'>, RegExp> = {
  CRM: /crm|contact|owner|note|deal|pipeline_stage/i,
  Email: /email|outreach|campaign|message|sent|approved/i,
  Export: /export|download|csv|xlsx/i,
  Pipeline: /pipeline|status|stage|qualified|negotiat/i,
  Settings: /settings|config|byok|api_key|provider/i,
};

const COLORS = {
  gray: 'bg-slate-100 text-slate-700',
  blue: 'bg-blue-100 text-blue-700',
  green: 'bg-emerald-100 text-emerald-700',
  amber: 'bg-amber-100 text-amber-700',
  red: 'bg-rose-100 text-rose-700',
  brand: 'bg-brand-50 text-brand-700',
};

// Color per broad category, picked from action+target_type+note
function pickColor(entry: AuditEntry): keyof typeof COLORS {
  const hay = `${entry.action} ${entry.target_type ?? ''} ${entry.note ?? ''}`;
  if (/email|outreach|campaign|sent|approved/i.test(hay)) return 'blue';
  if (/export|download|csv|xlsx/i.test(hay)) return 'amber';
  if (/settings|config|byok|provider/i.test(hay)) return 'gray';
  if (/error|fail|delete|removed/i.test(hay)) return 'red';
  if (/create|added|new|imported/i.test(hay)) return 'green';
  return 'brand';
}

function payloadSummary(p: unknown): string {
  if (p == null) return '';
  if (typeof p === 'string') return p;
  if (typeof p === 'object') {
    try {
      const j = JSON.stringify(p);
      return j.length > 160 ? j.slice(0, 157) + '…' : j;
    } catch {
      return '';
    }
  }
  return String(p);
}

export default function ActivityPage() {
  const [filter, setFilter] = useState<FilterKey>('All');
  const [q, setQ] = useState('');

  const { data, isLoading, error } = useQuery({
    queryKey: ['crm-activity', 'feed'],
    queryFn: () =>
      apiFetch<AuditEntry[] | { items: AuditEntry[] }>(
        '/crm/activity?limit=200',
      ),
  });

  const raw: AuditEntry[] = Array.isArray(data)
    ? data
    : data?.items ?? [];

  const items = useMemo(() => {
    const needle = q.trim().toLowerCase();
    return raw
      .filter((e) => {
        if (filter !== 'All' && !FILTER_MATCHERS[filter].test(
          `${e.action} ${e.target_type ?? ''} ${e.note ?? ''}`,
        )) {
          return false;
        }
        if (!needle) return true;
        const hay = `${e.action} ${e.note ?? ''} ${e.target_type ?? ''}`.toLowerCase();
        return hay.includes(needle);
      })
      .sort((a, b) => +new Date(b.created_at) - +new Date(a.created_at));
  }, [raw, filter, q]);

  const total = raw.length;
  const byFilter = useMemo(() => {
    const counts: Record<string, number> = { All: total };
    for (const f of FILTERS) {
      if (f === 'All') continue;
      counts[f] = raw.filter((e) =>
        FILTER_MATCHERS[f as Exclude<FilterKey, 'All'>].test(
          `${e.action} ${e.target_type ?? ''} ${e.note ?? ''}`,
        ),
      ).length;
    }
    return counts;
  }, [raw, total]);

  return (
    <div className="space-y-4 p-6">
      <div>
        <h2 className="text-xl font-semibold text-slate-900">Activity Feed</h2>
        <p className="text-sm text-slate-600">
          Audit timeline · {total} events (showing {items.length})
        </p>
      </div>

      <Card>
        <div className="flex flex-col gap-3 md:flex-row md:items-center md:justify-between">
          <div className="flex flex-wrap gap-1">
            {FILTERS.map((f) => {
              const active = filter === f;
              return (
                <button
                  key={f}
                  onClick={() => setFilter(f)}
                  className={`rounded-full px-3 py-1 text-xs font-medium transition ${
                    active
                      ? 'bg-brand-600 text-white'
                      : 'bg-slate-100 text-slate-700 hover:bg-slate-200'
                  }`}
                >
                  {f}{' '}
                  <span className={active ? 'text-brand-100' : 'text-slate-400'}>
                    {byFilter[f] ?? 0}
                  </span>
                </button>
              );
            })}
          </div>
          <input
            className="w-full rounded-md border border-slate-300 px-3 py-1.5 text-sm focus:border-brand-500 focus:outline-none md:w-72"
            placeholder="Search action / note…"
            value={q}
            onChange={(e) => setQ(e.target.value)}
          />
        </div>
      </Card>

      {error && (
        <div className="rounded-md border border-rose-200 bg-rose-50 p-2 text-xs text-rose-700">
          {String((error as Error).message)}
        </div>
      )}

      {isLoading ? (
        <div className="py-8 text-center text-sm text-slate-400">Loading…</div>
      ) : items.length === 0 ? (
        <Card>
          <div className="py-8 text-center text-sm text-slate-400">
            No activity matches the current filters.
          </div>
        </Card>
      ) : (
        <Card>
          <ol className="relative space-y-4 border-l border-slate-200 pl-6">
            {items.map((e) => {
              const color = pickColor(e);
              const summary = payloadSummary(e.payload);
              const isProperty =
                e.target_type?.toLowerCase().includes('propert') ||
                !!e.target_id;
              return (
                <li key={e.id} className="relative">
                  <span
                    className={`absolute -left-[26px] top-1.5 h-3 w-3 rounded-full ring-2 ring-white ${COLORS[color]}`}
                  />
                  <div className="flex flex-wrap items-baseline justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <span
                        className={`inline-flex items-center rounded-full px-2 py-0.5 text-xs font-medium ${COLORS[color]}`}
                      >
                        {e.action}
                      </span>
                      {e.target_type && (
                        <span className="text-xs text-slate-500">
                          {e.target_type}
                        </span>
                      )}
                    </div>
                    <time className="text-xs text-slate-400">
                      {e.created_at
                        ? new Date(e.created_at).toLocaleString()
                        : ''}
                    </time>
                  </div>

                  {e.note && (
                    <div className="mt-1 text-sm text-slate-800">{e.note}</div>
                  )}

                  {isProperty && e.target_id && (
                    <div className="mt-0.5 text-xs">
                      <Link
                        href={`/properties/${e.target_id}`}
                        className="font-mono text-brand-600 hover:underline"
                      >
                        → {e.target_id.slice(0, 8)}…
                      </Link>
                    </div>
                  )}

                  {summary && (
                    <pre className="mt-1 max-w-full overflow-x-auto rounded bg-slate-50 p-2 font-mono text-[11px] text-slate-600">
                      {summary}
                    </pre>
                  )}
                </li>
              );
            })}
          </ol>
        </Card>
      )}
    </div>
  );
}
