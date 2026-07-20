'use client';

import { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import Link from 'next/link';
import { apiFetch } from '@/lib/api';
import { Outreach } from '@/lib/types';
import Card from '@/components/ui/Card';
import Badge from '@/components/ui/Badge';
import Button from '@/components/ui/Button';

const inputCls =
  'rounded-md border border-slate-300 px-2 py-1 text-sm focus:border-brand-500 focus:outline-none';

const FILTERS = [
  { key: 'all', label: 'All' },
  { key: 'pending_approval', label: 'Pending Approval' },
  { key: 'approved', label: 'Approved' },
  { key: 'exported', label: 'Exported' },
] as const;

type FilterKey = (typeof FILTERS)[number]['key'];

function statusColor(status: string): 'gray' | 'amber' | 'green' | 'blue' | 'red' {
  switch (status) {
    case 'pending_approval':
      return 'amber';
    case 'approved':
      return 'green';
    case 'exported':
      return 'blue';
    case 'rejected':
      return 'red';
    default:
      return 'gray';
  }
}

export default function OutreachManagerPage() {
  const queryClient = useQueryClient();
  const [filter, setFilter] = useState<FilterKey>('all');
  const [personalizeId, setPersonalizeId] = useState('');

  const { data, isLoading, error } = useQuery({
    queryKey: ['outreach'],
    queryFn: () =>
      apiFetch<Outreach[] | { items: Outreach[] }>('/outreach?limit=50'),
  });

  const allItems: Outreach[] = Array.isArray(data)
    ? data
    : data?.items ?? [];

  const items =
    filter === 'all'
      ? allItems
      : allItems.filter((o) => o.status === filter);

  const personalizeMutation = useMutation({
    mutationFn: (propertyId: string) =>
      apiFetch('/outreach/personalize', {
        method: 'POST',
        body: JSON.stringify({ property_id: propertyId, channel: 'email' }),
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['outreach'] });
      setPersonalizeId('');
    },
  });

  return (
    <div className="space-y-4 p-6">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h2 className="text-xl font-semibold text-slate-900">
            Campaign Manager
          </h2>
          <p className="text-sm text-slate-600">
            Outbound messaging overview · {allItems.length} records
          </p>
        </div>
        <Link
          href="/outreach/approvals"
          className="text-sm text-brand-600 hover:underline"
        >
          Approval Queue →
        </Link>
      </div>

      <Card title="Personalize New">
        <div className="flex flex-wrap items-end gap-2">
          <label className="flex flex-col gap-1 text-xs text-slate-600">
            Property ID
            <input
              className={inputCls}
              value={personalizeId}
              onChange={(e) => setPersonalizeId(e.target.value)}
              placeholder="paste property_id"
              style={{ minWidth: 320 }}
            />
          </label>
          <Button
            onClick={() => personalizeId && personalizeMutation.mutate(personalizeId)}
            loading={personalizeMutation.isPending}
            disabled={!personalizeId}
          >
            Personalize Email
          </Button>
        </div>
        {personalizeMutation.isError && (
          <div className="mt-2 text-xs text-rose-600">
            {String((personalizeMutation.error as Error).message)}
          </div>
        )}
        {personalizeMutation.isSuccess && (
          <div className="mt-2 text-xs text-emerald-600">
            Personalization generated.
          </div>
        )}
      </Card>

      <Card
        title="Outreach Records"
        actions={
          <div className="flex gap-1">
            {FILTERS.map((f) => (
              <button
                key={f.key}
                onClick={() => setFilter(f.key)}
                className={
                  'rounded-md px-2 py-1 text-xs ' +
                  (filter === f.key
                    ? 'bg-brand-600 text-white'
                    : 'bg-slate-100 text-slate-700 hover:bg-slate-200')
                }
              >
                {f.label}
              </button>
            ))}
          </div>
        }
      >
        {isLoading ? (
          <div className="py-8 text-center text-sm text-slate-400">Loading…</div>
        ) : error ? (
          <div className="py-4 text-center text-sm text-rose-600">
            {String((error as Error).message)}
          </div>
        ) : items.length === 0 ? (
          <div className="py-8 text-center text-sm text-slate-400">
            No outreach records.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-slate-200 text-xs uppercase tracking-wide text-slate-500">
                <tr>
                  <th className="px-2 py-2">Property</th>
                  <th className="px-2 py-2">Owner</th>
                  <th className="px-2 py-2">Channel</th>
                  <th className="px-2 py-2">Subject</th>
                  <th className="px-2 py-2 text-right">Seq Day</th>
                  <th className="px-2 py-2">Status</th>
                  <th className="px-2 py-2">Created</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {items.map((o) => (
                  <tr key={o.id} className="hover:bg-slate-50">
                    <td className="px-2 py-2">
                      {o.property_address || (
                        <span className="font-mono text-xs text-slate-500">
                          {o.property_id}
                        </span>
                      )}
                    </td>
                    <td className="px-2 py-2">{o.owner_name || '—'}</td>
                    <td className="px-2 py-2 capitalize">{o.channel}</td>
                    <td className="px-2 py-2 max-w-xs truncate" title={o.subject || ''}>
                      {o.subject || '—'}
                    </td>
                    <td className="px-2 py-2 text-right">{o.sequence_day}</td>
                    <td className="px-2 py-2">
                      <Badge color={statusColor(o.status)}>{o.status}</Badge>
                    </td>
                    <td className="px-2 py-2 text-xs text-slate-500">
                      {o.created_at
                        ? new Date(o.created_at).toLocaleString()
                        : '—'}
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
