'use client';

import { useQuery } from '@tanstack/react-query';
import Link from 'next/link';
import { apiFetch } from '@/lib/api';
import { Property } from '@/lib/types';
import Card from '@/components/ui/Card';
import { ScoreBadge } from '@/components/ui/Badge';

interface PropsResponse {
  items: Property[];
  total: number;
}

export default function RankingPage() {
  const { data, isLoading, error } = useQuery({
    queryKey: ['ranking'],
    queryFn: () =>
      apiFetch<PropsResponse>(
        '/properties?page=1&page_size=100&min_score=0',
      ),
  });

  const items = (data?.items ?? [])
    .slice()
    .sort(
      (a, b) =>
        (b.acquisition_score ?? -1) - (a.acquisition_score ?? -1),
    )
    .filter((p) => p.acquisition_score != null);

  return (
    <div className="space-y-4 p-6">
      <div>
        <h2 className="text-xl font-semibold text-slate-900">
          AI Opportunity Ranking
        </h2>
        <p className="text-sm text-slate-600">
          Top {items.length} ranked by acquisition score.
        </p>
      </div>

      {isLoading && (
        <div className="py-8 text-center text-sm text-slate-400">Loading…</div>
      )}
      {error && (
        <div className="py-4 text-center text-sm text-rose-600">
          {String((error as Error).message)}
        </div>
      )}

      {!isLoading && items.length === 0 && (
        <Card>
          <div className="py-8 text-center text-sm text-slate-400">
            No scored properties yet.
          </div>
        </Card>
      )}

      <div className="grid grid-cols-1 gap-3 md:grid-cols-2 xl:grid-cols-3">
        {items.map((p, i) => {
          const rank = i + 1;
          const rankCls =
            rank === 1
              ? 'bg-amber-100 text-amber-700'
              : rank === 2
                ? 'bg-slate-100 text-slate-700'
                : rank === 3
                  ? 'bg-orange-100 text-orange-700'
                  : 'bg-slate-100 text-slate-500';
          return (
            <Link key={p.id} href={`/properties/${p.id}`} className="block">
              <Card className="transition hover:border-brand-400 hover:shadow-md">
                <div className="flex items-start justify-between">
                  <div className="flex items-center gap-2">
                    <span
                      className={`inline-flex h-6 w-6 items-center justify-center rounded-full text-xs font-bold ${rankCls}`}
                    >
                      {rank}
                    </span>
                  </div>
                  <ScoreBadge score={p.acquisition_score} />
                </div>
                <div className="mt-2 text-sm font-medium text-brand-700">
                  {p.address || p.parcel_id}
                </div>
                <div className="font-mono text-xs text-slate-500">
                  {p.parcel_id}
                </div>
                <div className="mt-1 text-xs text-slate-600">
                  {[p.city, p.state].filter(Boolean).join(', ') || '—'} ·{' '}
                  {p.landuse || '—'} · {p.acreage?.toFixed(2) ?? '—'} ac
                </div>
              </Card>
            </Link>
          );
        })}
      </div>
    </div>
  );
}
