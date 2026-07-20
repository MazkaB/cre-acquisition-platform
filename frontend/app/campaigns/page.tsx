'use client';

import { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { apiFetch } from '@/lib/api';
import { Campaign } from '@/lib/types';
import Card from '@/components/ui/Card';
import Badge from '@/components/ui/Badge';
import Button from '@/components/ui/Button';

const inputCls =
  'w-full rounded-md border border-slate-300 px-2 py-1 text-sm focus:border-brand-500 focus:outline-none';

type SequenceStep = {
  day?: number;
  channel?: string;
  template?: string;
};

export default function CampaignsPage() {
  const queryClient = useQueryClient();
  const { data, isLoading, error } = useQuery({
    queryKey: ['campaigns'],
    queryFn: () =>
      apiFetch<Campaign[] | { items: Campaign[] }>('/campaigns'),
  });

  const campaigns: Campaign[] = Array.isArray(data) ? data : data?.items ?? [];

  const [name, setName] = useState('');
  const [description, setDescription] = useState('');
  const [sequenceJson, setSequenceJson] = useState(
    '[{"day":1,"channel":"email","template":"initial"}]',
  );
  const [formError, setFormError] = useState('');

  const createMutation = useMutation({
    mutationFn: (payload: {
      name: string;
      description: string;
      sequence: SequenceStep[];
    }) =>
      apiFetch('/campaigns', {
        method: 'POST',
        body: JSON.stringify(payload),
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['campaigns'] });
      setName('');
      setDescription('');
      setSequenceJson('[{"day":1,"channel":"email","template":"initial"}]');
      setFormError('');
    },
    onError: (e) => setFormError(String((e as Error).message)),
  });

  function handleCreate(e: React.FormEvent) {
    e.preventDefault();
    setFormError('');
    let seq: SequenceStep[];
    try {
      seq = JSON.parse(sequenceJson);
      if (!Array.isArray(seq)) throw new Error('Sequence must be an array');
    } catch (err) {
      setFormError(`Invalid JSON: ${(err as Error).message}`);
      return;
    }
    createMutation.mutate({ name, description, sequence: seq });
  }

  return (
    <div className="space-y-4 p-6">
      <div>
        <h2 className="text-xl font-semibold text-slate-900">Campaigns</h2>
        <p className="text-sm text-slate-600">
          {campaigns.length} campaign{campaigns.length === 1 ? '' : 's'}.
        </p>
      </div>

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
        <Card title="Create Campaign" className="lg:col-span-1">
          <form onSubmit={handleCreate} className="space-y-3">
            <label className="block text-xs text-slate-600">
              Name
              <input
                className={inputCls}
                value={name}
                onChange={(e) => setName(e.target.value)}
                required
              />
            </label>
            <label className="block text-xs text-slate-600">
              Description
              <textarea
                className={inputCls}
                rows={3}
                value={description}
                onChange={(e) => setDescription(e.target.value)}
              />
            </label>
            <label className="block text-xs text-slate-600">
              Sequence (JSON)
              <textarea
                className={`${inputCls} font-mono text-xs`}
                rows={5}
                value={sequenceJson}
                onChange={(e) => setSequenceJson(e.target.value)}
              />
            </label>
            {formError && (
              <div className="text-xs text-rose-600">{formError}</div>
            )}
            <Button type="submit" loading={createMutation.isPending} className="w-full">
              Create
            </Button>
          </form>
        </Card>

        <Card title="Existing Campaigns" className="lg:col-span-2">
          {isLoading ? (
            <div className="py-8 text-center text-sm text-slate-400">
              Loading…
            </div>
          ) : error ? (
            <div className="py-4 text-center text-sm text-rose-600">
              {String((error as Error).message)}
            </div>
          ) : campaigns.length === 0 ? (
            <div className="py-8 text-center text-sm text-slate-400">
              No campaigns yet.
            </div>
          ) : (
            <div className="space-y-3">
              {campaigns.map((c) => (
                <div
                  key={c.id}
                  className="rounded-md border border-slate-200 p-3"
                >
                  <div className="flex items-center justify-between">
                    <div className="font-semibold text-slate-900">{c.name}</div>
                    <Badge color="blue">{c.status}</Badge>
                  </div>
                  {c.description && (
                    <p className="mt-1 text-xs text-slate-600">
                      {c.description}
                    </p>
                  )}
                  <div className="mt-2">
                    <div className="mb-1 text-[10px] uppercase tracking-wide text-slate-500">
                      Sequence
                    </div>
                    <ol className="list-decimal space-y-0.5 pl-5 text-xs text-slate-700">
                      {(c.sequence || []).map((step, i) => {
                        const s = step as SequenceStep;
                        return (
                          <li key={i}>
                            Day {s.day ?? '?'} · {s.channel ?? '—'} ·{' '}
                            <span className="font-mono">
                              {s.template ?? '—'}
                            </span>
                          </li>
                        );
                      })}
                    </ol>
                  </div>
                </div>
              ))}
            </div>
          )}
        </Card>
      </div>
    </div>
  );
}
