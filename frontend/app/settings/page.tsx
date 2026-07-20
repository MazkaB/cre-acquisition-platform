'use client';

import { useMemo, useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { apiFetch } from '@/lib/api';
import { LlmSummary, Setting } from '@/lib/types';
import Badge from '@/components/ui/Badge';
import Button from '@/components/ui/Button';
import Card from '@/components/ui/Card';
import Icon from '@/components/ui/Icon';

const inputCls =
  'rounded-md border border-slate-300 px-2 py-1 text-sm focus:border-brand-500 focus:outline-none w-full';

const PRESETS: Record<string, Record<string, number>> = {
  'Retail Pad': {
    traffic: 0.3, visibility: 0.15, accessibility: 0.15, corner_value: 0.15,
    population: 0.05, income: 0.1, competition: 0.05, development: 0.05,
  },
  QSR: {
    traffic: 0.35, visibility: 0.15, accessibility: 0.15, corner_value: 0.1,
    population: 0.05, income: 0.05, competition: 0.1, development: 0.05,
  },
  Industrial: {
    traffic: 0.1, visibility: 0.05, accessibility: 0.25, corner_value: 0.05,
    population: 0.05, income: 0.05, competition: 0.1, development: 0.35,
  },
  Multifamily: {
    traffic: 0.1, visibility: 0.05, accessibility: 0.1, corner_value: 0.05,
    population: 0.25, income: 0.2, competition: 0.1, development: 0.15,
  },
};

// Rows with a known numeric/string comparison
function valueToString(v: unknown): string {
  if (v == null) return '';
  if (typeof v === 'object') return JSON.stringify(v, null, 2);
  return String(v);
}

export default function SettingsPage() {
  const queryClient = useQueryClient();
  const [edits, setEdits] = useState<Record<string, string>>({});
  const [savedMsg, setSavedMsg] = useState<{ ok: boolean; text: string } | null>(null);

  const settingsQuery = useQuery({
    queryKey: ['settings'],
    queryFn: () =>
      apiFetch<Setting[] | { items: Setting[] }>('/settings'),
  });
  const llmQuery = useQuery({
    queryKey: ['settings', 'summary', 'llm'],
    queryFn: () => apiFetch<LlmSummary>('/settings/summary/llm'),
  });

  const all: Setting[] = Array.isArray(settingsQuery.data)
    ? settingsQuery.data
    : settingsQuery.data?.items ?? [];

  const grouped = useMemo(() => {
    const map: Record<string, Setting[]> = {};
    for (const s of all) {
      (map[s.category] ??= []).push(s);
    }
    for (const k of Object.keys(map)) {
      map[k].sort((a, b) => (a.sort_order ?? 0) - (b.sort_order ?? 0));
    }
    return map;
  }, [all]);

  const saveMutation = useMutation({
    mutationFn: (updates: Record<string, unknown>) =>
      apiFetch('/settings/bulk', {
        method: 'POST',
        body: JSON.stringify({ updates }),
      }),
    onSuccess: (_d, updates) => {
      // For secrets, the response may not echo back the value — clear local edits
      // for keys we just saved. Keep behavior simple: clear all.
      setEdits({});
      setSavedMsg({ ok: true, text: `Saved ${Object.keys(updates).length} setting(s).` });
      queryClient.invalidateQueries({ queryKey: ['settings'] });
      queryClient.invalidateQueries({ queryKey: ['settings', 'summary', 'llm'] });
    },
    onError: (err: Error) => {
      setSavedMsg({ ok: false, text: err.message });
    },
  });

  function currentDisplay(s: Setting): string {
    if (s.key in edits) return edits[s.key];
    if (s.value_type === 'secret' || s.is_secret) {
      return s.value ? '••••••••' : '';
    }
    return valueToString(s.value);
  }

  function handleFieldChange(s: Setting, raw: string) {
    setEdits((e) => ({ ...e, [s.key]: raw }));
  }

  function handleSaveAll() {
    if (Object.keys(edits).length === 0) {
      setSavedMsg({ ok: true, text: 'No changes to save.' });
      return;
    }
    const updates: Record<string, unknown> = {};
    for (const s of all) {
      if (!(s.key in edits)) continue;
      const raw = edits[s.key];
      // For secret fields, an unchanged mask string means "no change"
      if ((s.value_type === 'secret' || s.is_secret) && raw === '••••••••') {
        continue;
      }
      let parsed: unknown = raw;
      if (s.value_type === 'int') parsed = raw === '' ? null : parseInt(raw, 10);
      else if (s.value_type === 'float') parsed = raw === '' ? null : parseFloat(raw);
      else if (s.value_type === 'bool') parsed = raw === 'true';
      else if (s.value_type === 'json') {
        try { parsed = raw ? JSON.parse(raw) : null; } catch { parsed = raw; }
      }
      updates[s.key] = parsed;
    }
    saveMutation.mutate(updates);
  }

  return (
    <div className="space-y-4 p-6">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-xl font-semibold text-slate-900">Settings</h2>
          <p className="text-sm text-slate-600">
            BYOK configuration · {all.length} keys across {Object.keys(grouped).length} categories
          </p>
        </div>
        <div className="flex items-center gap-2">
          <span className="text-xs text-slate-500">
            {Object.keys(edits).length} unsaved
          </span>
          <Button onClick={handleSaveAll} loading={saveMutation.isPending}>
            Save changes
          </Button>
        </div>
      </div>

      {/* LLM Status banner */}
      <Card title="LLM Status">
        {llmQuery.isLoading ? (
          <div className="text-sm text-slate-400">Checking LLM configuration…</div>
        ) : llmQuery.error ? (
          <div className="text-sm text-rose-600">
            {String((llmQuery.error as Error).message)}
          </div>
        ) : (
          <div className="flex flex-wrap items-center gap-4 text-sm">
            <div>
              <span className="text-slate-500">Provider:</span>{' '}
              <span className="font-medium text-slate-900">
                {llmQuery.data?.provider || '—'}
              </span>
            </div>
            <div>
              <span className="text-slate-500">Model:</span>{' '}
              <span className="font-medium text-slate-900">
                {llmQuery.data?.model || '—'}
              </span>
            </div>
            <div>
              <span className="text-slate-500">API Key:</span>{' '}
              {llmQuery.data?.has_key ? (
                <Badge color="green">
                  <span className="inline-flex items-center gap-1">
                    <Icon name="check" className="h-4 w-4 text-emerald-600" />
                    configured
                  </span>
                </Badge>
              ) : (
                <Badge color="red">
                  <span className="inline-flex items-center gap-1">
                    <Icon name="warning" className="h-4 w-4 text-rose-600" />
                    missing
                  </span>
                </Badge>
              )}
            </div>
          </div>
        )}
      </Card>

      {savedMsg && (
        <div
          className={`rounded-md border p-2 text-xs ${
            savedMsg.ok
              ? 'border-emerald-200 bg-emerald-50 text-emerald-700'
              : 'border-rose-200 bg-rose-50 text-rose-700'
          }`}
        >
          {savedMsg.text}
        </div>
      )}

      {settingsQuery.error && (
        <div className="rounded-md border border-rose-200 bg-rose-50 p-2 text-xs text-rose-700">
          {String((settingsQuery.error as Error).message)}
        </div>
      )}

      {/* Preset weights row (Scoring) */}
      <Card
        title="Scoring Presets"
        subtitle="Quick-load weight profiles into the scoring.weights JSON below"
      >
        <div className="flex flex-wrap gap-2">
          {Object.keys(PRESETS).map((name) => (
            <Button
              key={name}
              variant="secondary"
              onClick={() => {
                const jsonStr = JSON.stringify(PRESETS[name], null, 2);
                const key =
                  grouped['Scoring']?.find((s) => s.key === 'scoring.weights')?.key ??
                  'scoring.weights';
                setEdits((e) => ({ ...e, [key]: jsonStr }));
                setSavedMsg(null);
              }}
            >
              {name}
            </Button>
          ))}
        </div>
      </Card>

      {settingsQuery.isLoading && (
        <div className="py-8 text-center text-sm text-slate-400">Loading…</div>
      )}

      {/* One card per category */}
      {Object.entries(grouped).map(([category, items]) => (
        <Card
          key={category}
          title={category}
          subtitle={`${items.length} key${items.length === 1 ? '' : 's'}`}
          actions={
            <Button
              variant="ghost"
              onClick={handleSaveAll}
              loading={saveMutation.isPending}
            >
              Save
            </Button>
          }
        >
          <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
            {items.map((s) => {
              const dirty = s.key in edits;
              return (
                <label key={s.id} className="flex flex-col gap-1">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-medium text-slate-700">
                      {s.label || s.key}
                    </span>
                    <span className="flex items-center gap-1">
                      {s.is_secret && <Badge color="amber">secret</Badge>}
                      {dirty && <Badge color="blue">edited</Badge>}
                    </span>
                  </div>

                  {s.value_type === 'json' ? (
                    <textarea
                      className={`${inputCls} font-mono`}
                      rows={6}
                      value={currentDisplay(s)}
                      placeholder="{}"
                      onChange={(e) => handleFieldChange(s, e.target.value)}
                    />
                  ) : s.value_type === 'bool' ? (
                    <select
                      className={inputCls}
                      value={(() => {
                        const v = s.key in edits ? edits[s.key] : String(s.value);
                        return v === 'true' ? 'true' : 'false';
                      })()}
                      onChange={(e) => handleFieldChange(s, e.target.value)}
                    >
                      <option value="false">false</option>
                      <option value="true">true</option>
                    </select>
                  ) : (
                    <input
                      className={inputCls}
                      type={
                        s.value_type === 'secret' || s.is_secret
                          ? 'password'
                          : s.value_type === 'int' || s.value_type === 'float'
                            ? 'number'
                            : 'text'
                      }
                      value={currentDisplay(s)}
                      placeholder={
                        s.value_type === 'secret' || s.is_secret
                          ? '••••••••'
                          : ''
                      }
                      step={s.value_type === 'float' ? 'any' : undefined}
                      onChange={(e) => handleFieldChange(s, e.target.value)}
                    />
                  )}

                  <div className="flex items-center justify-between text-[11px]">
                    <span className="text-slate-500">
                      {s.help_text || (
                        <span className="font-mono text-slate-400">{s.key}</span>
                      )}
                    </span>
                    {s.updated_at && (
                      <span className="text-slate-400">
                        updated {new Date(s.updated_at).toLocaleDateString()}
                      </span>
                    )}
                  </div>
                </label>
              );
            })}
          </div>
        </Card>
      ))}
    </div>
  );
}
