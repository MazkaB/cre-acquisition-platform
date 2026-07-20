'use client';

import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import Link from 'next/link';
import { apiFetch } from '@/lib/api';
import { Property } from '@/lib/types';
import Card from '@/components/ui/Card';
import Badge from '@/components/ui/Badge';
import { ScoreBadge } from '@/components/ui/Badge';
import Button from '@/components/ui/Button';

interface PropsResponse {
  items: Property[];
  total: number;
  page: number;
  page_size: number;
}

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

const STATUS_COLOR: Record<string, 'gray' | 'blue' | 'green' | 'amber' | 'red'> = {
  discovered: 'gray',
  analyzing: 'amber',
  qualified: 'blue',
  contacted: 'blue',
  interested: 'blue',
  negotiating: 'amber',
  under_contract: 'green',
  closed: 'green',
};

const inputCls =
  'rounded-md border border-slate-300 px-2 py-1 text-sm focus:border-brand-500 focus:outline-none';

export default function PropertyExplorer() {
  const [filters, setFilters] = useState({
    q: '',
    state: '',
    county: '',
    zoning: '',
    min_score: '',
    max_score: '',
    status: '',
  });
  const [submitted, setSubmitted] = useState<Record<string, string>>({});

  const queryParams = new URLSearchParams({
    page: '1',
    page_size: '50',
    ...Object.fromEntries(
      Object.entries(submitted).filter(([, v]) => v !== ''),
    ),
  }).toString();

  const { data, isLoading, error } = useQuery({
    queryKey: ['properties', submitted],
    queryFn: () => apiFetch<PropsResponse>(`/properties?${queryParams}`),
  });

  const items = data?.items ?? [];
  const total = data?.total ?? 0;
  const page = data?.page ?? 1;
  const pageSize = data?.page_size ?? 50;

  function handleSearch(e: React.FormEvent) {
    e.preventDefault();
    setSubmitted(filters);
  }

  return (
    <div className="space-y-4 p-6">
      <div>
        <h2 className="text-xl font-semibold text-slate-900">Property Explorer</h2>
        <p className="text-sm text-slate-600">
          Filter and browse discovered parcels.
        </p>
      </div>

      <Card title="Filters">
        <form
          onSubmit={handleSearch}
          className="grid grid-cols-1 gap-3 md:grid-cols-4"
        >
          <label className="flex flex-col gap-1 text-xs text-slate-600">
            Search (q)
            <input
              className={inputCls}
              value={filters.q}
              onChange={(e) => setFilters({ ...filters, q: e.target.value })}
              placeholder="address / parcel"
            />
          </label>
          <label className="flex flex-col gap-1 text-xs text-slate-600">
            State
            <input
              className={inputCls}
              value={filters.state}
              onChange={(e) => setFilters({ ...filters, state: e.target.value })}
              placeholder="TX"
            />
          </label>
          <label className="flex flex-col gap-1 text-xs text-slate-600">
            County
            <input
              className={inputCls}
              value={filters.county}
              onChange={(e) => setFilters({ ...filters, county: e.target.value })}
              placeholder="Harris"
            />
          </label>
          <label className="flex flex-col gap-1 text-xs text-slate-600">
            Zoning
            <input
              className={inputCls}
              value={filters.zoning}
              onChange={(e) => setFilters({ ...filters, zoning: e.target.value })}
              placeholder="C-1"
            />
          </label>
          <label className="flex flex-col gap-1 text-xs text-slate-600">
            Min Score
            <input
              type="number"
              className={inputCls}
              value={filters.min_score}
              onChange={(e) => setFilters({ ...filters, min_score: e.target.value })}
              placeholder="0"
            />
          </label>
          <label className="flex flex-col gap-1 text-xs text-slate-600">
            Max Score
            <input
              type="number"
              className={inputCls}
              value={filters.max_score}
              onChange={(e) => setFilters({ ...filters, max_score: e.target.value })}
              placeholder="100"
            />
          </label>
          <label className="flex flex-col gap-1 text-xs text-slate-600">
            Status
            <select
              className={inputCls}
              value={filters.status}
              onChange={(e) => setFilters({ ...filters, status: e.target.value })}
            >
              <option value="">any</option>
              {STATUS_OPTIONS.map((s) => (
                <option key={s} value={s}>
                  {s}
                </option>
              ))}
            </select>
          </label>
          <div className="flex items-end">
            <Button type="submit" className="w-full">
              Search
            </Button>
          </div>
        </form>
      </Card>

      <Card
        title="Results"
        subtitle={`${total} total · page ${page} (${items.length} of ${pageSize}/page)`}
      >
        {isLoading ? (
          <div className="py-8 text-center text-sm text-slate-400">Loading…</div>
        ) : error ? (
          <div className="py-8 text-center text-sm text-rose-600">
            {String((error as Error).message)}
          </div>
        ) : items.length === 0 ? (
          <div className="py-8 text-center text-sm text-slate-400">
            No properties found.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-slate-200 text-xs uppercase tracking-wide text-slate-500">
                <tr>
                  <th className="px-2 py-2">Parcel ID</th>
                  <th className="px-2 py-2">Address</th>
                  <th className="px-2 py-2">City</th>
                  <th className="px-2 py-2">State</th>
                  <th className="px-2 py-2 text-right">Acreage</th>
                  <th className="px-2 py-2">Road</th>
                  <th className="px-2 py-2">Land Use</th>
                  <th className="px-2 py-2">Status</th>
                  <th className="px-2 py-2 text-right">Score</th>
                  <th className="px-2 py-2"></th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {items.map((p) => (
                  <tr key={p.id} className="hover:bg-slate-50">
                    <td className="px-2 py-2 font-mono text-xs">{p.parcel_id}</td>
                    <td className="px-2 py-2">{p.address || '—'}</td>
                    <td className="px-2 py-2">{p.city || '—'}</td>
                    <td className="px-2 py-2">{p.state || '—'}</td>
                    <td className="px-2 py-2 text-right">
                      {p.acreage != null ? p.acreage.toFixed(2) : '—'}
                    </td>
                    <td className="px-2 py-2">{p.road_class || '—'}</td>
                    <td className="px-2 py-2">{p.landuse || '—'}</td>
                    <td className="px-2 py-2">
                      <Badge color={STATUS_COLOR[p.status] || 'gray'}>
                        {p.status}
                      </Badge>
                    </td>
                    <td className="px-2 py-2 text-right">
                      <ScoreBadge score={p.acquisition_score} />
                    </td>
                    <td className="px-2 py-2 text-right">
                      <Link
                        href={`/properties/${p.id}`}
                        className="text-xs text-brand-600 hover:underline"
                      >
                        Detail →
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>
    </div>
  );
}
