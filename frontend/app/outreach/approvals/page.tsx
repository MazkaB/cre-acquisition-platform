'use client';

import { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { API_BASE, apiFetch } from '@/lib/api';
import { Outreach } from '@/lib/types';
import Card from '@/components/ui/Card';
import Button from '@/components/ui/Button';

const inputCls =
  'w-full rounded-md border border-slate-300 px-2 py-1 text-sm focus:border-brand-500 focus:outline-none';

export default function ApprovalsPage() {
  const queryClient = useQueryClient();
  const { data, isLoading, error } = useQuery({
    queryKey: ['outreach-approvals'],
    queryFn: () =>
      apiFetch<Outreach[] | { items: Outreach[] }>('/outreach/approvals'),
  });

  const items: Outreach[] = Array.isArray(data) ? data : data?.items ?? [];

  function invalidateAll() {
    queryClient.invalidateQueries({ queryKey: ['outreach-approvals'] });
    queryClient.invalidateQueries({ queryKey: ['outreach'] });
  }

  const actionMutation = useMutation({
    mutationFn: async ({
      id,
      action,
      subject,
      body,
    }: {
      id: string;
      action: 'approve' | 'reject' | 'save';
      subject?: string;
      body?: string;
    }) => {
      if (action === 'save') {
        return apiFetch(`/outreach/${id}`, {
          method: 'PATCH',
          body: JSON.stringify({ subject, body }),
        });
      }
      return apiFetch(`/outreach/${id}/${action}`, { method: 'POST' });
    },
    onSuccess: () => invalidateAll(),
  });

  const [exporting, setExporting] = useState(false);
  const [exportError, setExportError] = useState('');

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

  return (
    <div className="space-y-4 p-6">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h2 className="text-xl font-semibold text-slate-900">
            HITL Approval Queue
          </h2>
          <p className="text-sm text-slate-600">
            {items.length} pending item{items.length === 1 ? '' : 's'}.
          </p>
        </div>
        <Button onClick={handleExport} loading={exporting}>
          Export Approved CSV
        </Button>
      </div>
      {exportError && (
        <div className="rounded-md border border-rose-200 bg-rose-50 p-2 text-xs text-rose-700">
          {exportError}
        </div>
      )}

      {isLoading ? (
        <div className="py-8 text-center text-sm text-slate-400">Loading…</div>
      ) : error ? (
        <div className="py-4 text-center text-sm text-rose-600">
          {String((error as Error).message)}
        </div>
      ) : items.length === 0 ? (
        <Card>
          <div className="py-8 text-center text-sm text-slate-400">
            Nothing pending approval.
          </div>
        </Card>
      ) : (
        <div className="space-y-3">
          {items.map((o) => (
            <ApprovalCard
              key={o.id}
              outreach={o}
              onAction={(action, subject, body) =>
                actionMutation.mutate({ id: o.id, action, subject, body })
              }
              pending={actionMutation.isPending}
            />
          ))}
        </div>
      )}
    </div>
  );
}

function ApprovalCard({
  outreach,
  onAction,
  pending,
}: {
  outreach: Outreach;
  onAction: (
    action: 'approve' | 'reject' | 'save',
    subject?: string,
    body?: string,
  ) => void;
  pending: boolean;
}) {
  const [subject, setSubject] = useState(outreach.subject || '');
  const [body, setBody] = useState(outreach.body || '');

  return (
    <Card
      title={outreach.property_address || outreach.property_id}
      subtitle={`Owner: ${outreach.owner_name || '—'} · Channel: ${outreach.channel}`}
    >
      <div className="space-y-3">
        <label className="block text-xs text-slate-600">
          Subject
          <input
            className={inputCls}
            value={subject}
            onChange={(e) => setSubject(e.target.value)}
          />
        </label>
        <label className="block text-xs text-slate-600">
          Body
          <textarea
            className={inputCls}
            rows={6}
            value={body}
            onChange={(e) => setBody(e.target.value)}
          />
        </label>
        <div className="flex flex-wrap gap-2">
          <Button
            variant="primary"
            loading={pending}
            onClick={() => onAction('approve')}
          >
            Approve
          </Button>
          <Button
            variant="danger"
            loading={pending}
            onClick={() => onAction('reject')}
          >
            Reject
          </Button>
          <Button
            variant="secondary"
            loading={pending}
            onClick={() => onAction('save', subject, body)}
          >
            Save Draft
          </Button>
        </div>
      </div>
    </Card>
  );
}
