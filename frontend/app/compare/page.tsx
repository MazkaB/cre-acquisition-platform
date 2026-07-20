'use client';

import { Suspense, useMemo, useState } from 'react';
import { useRouter, useSearchParams } from 'next/navigation';
import { useQuery } from '@tanstack/react-query';
import Link from 'next/link';
import { apiFetch } from '@/lib/api';
import { CompareProperty, CompareResponse, Property } from '@/lib/types';
import Badge from '@/components/ui/Badge';
import Button from '@/components/ui/Button';
import Card from '@/components/ui/Card';
import Icon from '@/components/ui/Icon';

interface PropsResponse { items: Property[]; total: number; }

type Row = {
  label: string;
  get: (p: CompareProperty) => number | string | boolean | null | undefined;
  numeric?: boolean;
  higherBetter?: boolean;
};

const ROWS: Row[] = [
  { label: 'Acquisition Score', get: (p) => p.acquisition_score, numeric: true, higherBetter: true },
  { label: 'Acreage', get: (p) => p.acreage, numeric: true, higherBetter: true },
  { label: 'Confidence', get: (p) => p.scores?.confidence, numeric: true, higherBetter: true },
  { label: 'Traffic', get: (p) => p.scores?.traffic_score, numeric: true, higherBetter: true },
  { label: 'Visibility', get: (p) => p.scores?.visibility_score, numeric: true, higherBetter: true },
  { label: 'Accessibility', get: (p) => p.scores?.accessibility_score, numeric: true, higherBetter: true },
  { label: 'Corner Value', get: (p) => p.scores?.corner_value_score, numeric: true, higherBetter: true },
  { label: 'Population', get: (p) => p.scores?.population_score, numeric: true, higherBetter: true },
  { label: 'Income', get: (p) => p.scores?.income_score, numeric: true, higherBetter: true },
  { label: 'Competition', get: (p) => p.scores?.competition_score, numeric: true, higherBetter: true },
  { label: 'Development', get: (p) => p.scores?.development_score, numeric: true, higherBetter: true },
  { label: 'Zoning', get: (p) => p.zoning_code },
  { label: 'Road Class', get: (p) => p.road_class },
  { label: 'Land Use', get: (p) => p.landuse },
  { label: 'Corner Lot', get: (p) => p.is_corner },
  { label: 'Signalized', get: (p) => p.is_signalized },
  { label: 'Status', get: (p) => p.status },
  { label: 'Owner', get: (p) => p.owner?.name },
  { label: 'Owner Entity', get: (p) => p.owner?.entity },
  { label: 'Owner Confidence', get: (p) => p.owner?.confidence, numeric: true, higherBetter: true },
];

function fmt(v: unknown): string {
  if (v == null || v === '') return '—';
  if (typeof v === 'number') return v.toFixed(v % 1 === 0 ? 0 : 2);
  if (typeof v === 'boolean') return v ? 'Yes' : 'No';
  return String(v);
}

function CompareContent() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const idsParam = searchParams.get('ids') || '';
  const ids = useMemo(
    () => idsParam.split(',').map((s) => s.trim()).filter(Boolean),
    [idsParam],
  );

  const [search, setSearch] = useState('');

  const compareQuery = useQuery({
    queryKey: ['compare', idsParam],
    enabled: ids.length >= 2,
    queryFn: () =>
      apiFetch<CompareResponse>(`/compare?ids=${encodeURIComponent(ids.join(','))}`),
  });

  const searchQuery = useQuery({
    queryKey: ['properties', { q: search, picker: true }],
    enabled: search.length >= 2,
    queryFn: () =>
      apiFetch<PropsResponse>(
        `/properties?page=1&page_size=20&q=${encodeURIComponent(search)}`,
      ),
  });

  const properties: CompareProperty[] = compareQuery.data?.properties ?? [];
  const searchResults: Property[] = searchQuery.data?.items ?? [];

  function setIds(next: string[]) {
    const cleaned = next.filter(Boolean).slice(0, 4);
    const qs = cleaned.length ? `?ids=${cleaned.join(',')}` : '';
    router.replace(`/compare${qs}`);
  }
  function addId(id: string) {
    if (ids.includes(id) || ids.length >= 4) return;
    setIds([...ids, id]);
    setSearch('');
  }
  function removeId(id: string) {
    setIds(ids.filter((x) => x !== id));
  }

  // For each numeric row, find the best value among properties
  const bestByRow = useMemo(() => {
    const out: Record<string, number | null> = {};
    for (const row of ROWS) {
      if (!row.numeric) continue;
      let best: number | null = null;
      for (const p of properties) {
        const v = row.get(p);
        if (typeof v === 'number') {
          if (best === null || (row.higherBetter ? v > best : v < best)) best = v;
        }
      }
      out[row.label] = best;
    }
    return out;
  }, [properties]);

  return (
    <div className="space-y-4 p-6">
      <div className="flex flex-wrap items-end justify-between gap-2">
        <div>
          <h2 className="text-xl font-semibold text-slate-900">Property Comparison</h2>
          <p className="text-sm text-slate-600">
            {properties.length} of {ids.length} selected · max 4
          </p>
        </div>
        <div className="flex w-full max-w-md items-center gap-2">
          <input
            className="w-full rounded-md border border-slate-300 px-3 py-1.5 text-sm focus:border-brand-500 focus:outline-none"
            placeholder="Search address / parcel to add…"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
        </div>
      </div>

      {/* Search dropdown */}
      {search.length >= 2 && (
        <Card title={`Search results (${searchResults.length})`}>
          {searchQuery.isLoading ? (
            <div className="py-4 text-center text-sm text-slate-400">Searching…</div>
          ) : searchResults.length === 0 ? (
            <div className="py-4 text-center text-sm text-slate-400">No matches.</div>
          ) : (
            <ul className="divide-y divide-slate-100">
              {searchResults.map((p) => {
                const added = ids.includes(p.id);
                const full = ids.length >= 4;
                return (
                  <li
                    key={p.id}
                    className="flex items-center justify-between py-2 text-sm"
                  >
                    <div>
                      <div className="font-medium text-slate-800">
                        {p.address || p.parcel_id}
                      </div>
                      <div className="font-mono text-[11px] text-slate-500">
                        {[p.city, p.state].filter(Boolean).join(', ') || p.parcel_id}
                        {p.acquisition_score != null && ` · score ${p.acquisition_score.toFixed(0)}`}
                      </div>
                    </div>
                    <Button
                      variant={added ? 'secondary' : 'primary'}
                      disabled={added || full}
                      onClick={() => addId(p.id)}
                    >
                      {added ? 'Added' : full ? 'Max 4' : 'Add'}
                    </Button>
                  </li>
                );
              })}
            </ul>
          )}
        </Card>
      )}

      {ids.length < 2 ? (
        <Card title="Select 2–4 properties to compare">
          <div className="py-8 text-center text-sm text-slate-400">
            Use the search box above to add at least 2 properties. Current selection:{' '}
            <strong>{ids.length}</strong>
          </div>
          {ids.length > 0 && (
            <ul className="mb-2 flex flex-wrap justify-center gap-2">
              {ids.map((id) => (
                <li key={id}>
                  <Badge color="blue">
                    {id.slice(0, 8)}…
                    <button
                      className="ml-1 inline-flex items-center text-brand-700 hover:underline"
                      onClick={() => removeId(id)}
                      aria-label="remove"
                    >
                      <Icon name="x" className="h-3 w-3" />
                    </button>
                  </Badge>
                </li>
              ))}
            </ul>
          )}
        </Card>
      ) : compareQuery.isLoading ? (
        <div className="py-8 text-center text-sm text-slate-400">Loading comparison…</div>
      ) : compareQuery.error ? (
        <div className="rounded-md border border-rose-200 bg-rose-50 p-2 text-xs text-rose-700">
          {String((compareQuery.error as Error).message)}
        </div>
      ) : (
        <div className="overflow-x-auto rounded-lg border border-slate-200 bg-white shadow-sm">
          <table className="w-full border-collapse text-sm" style={{ minWidth: 'max-content' }}>
            <thead>
              <tr className="border-b border-slate-200 bg-slate-50">
                <th className="sticky left-0 z-10 w-44 bg-slate-50 px-3 py-2 text-left text-xs font-semibold uppercase tracking-wide text-slate-500">
                  Attribute
                </th>
                {properties.map((p) => (
                  <th key={p.id} className="min-w-[180px] px-3 py-2 text-left align-top">
                    <div className="flex items-start justify-between gap-2">
                      <div>
                        <Link
                          href={`/properties/${p.id}`}
                          className="text-sm font-semibold text-brand-700 hover:underline"
                        >
                          {p.address || p.parcel_id}
                        </Link>
                        <div className="font-mono text-[11px] text-slate-500">
                          {[p.city, p.state].filter(Boolean).join(', ') || p.parcel_id}
                        </div>
                      </div>
                      <button
                        className="text-slate-400 hover:text-rose-600"
                        onClick={() => removeId(p.id)}
                        aria-label="remove"
                      >
                        <Icon name="x" className="h-4 w-4" />
                      </button>
                    </div>
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {ROWS.map((row, i) => {
                const best = bestByRow[row.label];
                return (
                  <tr
                    key={row.label}
                    className={i % 2 === 0 ? 'bg-white' : 'bg-slate-50/50'}
                  >
                    <th className="sticky left-0 z-10 w-44 border-t border-slate-100 bg-inherit px-3 py-2 text-left text-xs font-medium text-slate-600">
                      {row.label}
                    </th>
                    {properties.map((p) => {
                      const v = row.get(p);
                      const isBest =
                        row.numeric &&
                        typeof v === 'number' &&
                        best !== null &&
                        v === best;
                      return (
                        <td
                          key={p.id}
                          className={`border-t border-slate-100 px-3 py-2 ${
                            isBest
                              ? 'bg-emerald-50 font-semibold text-emerald-700'
                              : 'text-slate-700'
                          }`}
                        >
                          {row.label === 'Status' ? (
                            <Badge>{fmt(v)}</Badge>
                          ) : (
                            fmt(v)
                          )}
                        </td>
                      );
                    })}
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

export default function ComparePage() {
  return (
    <Suspense
      fallback={<div className="p-6 text-sm text-slate-400">Loading…</div>}
    >
      <CompareContent />
    </Suspense>
  );
}
