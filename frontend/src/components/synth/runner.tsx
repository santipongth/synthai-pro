'use client';

import React, { ReactNode, useState } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Input } from '@/components/ui/input';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import {
  AlertCircle,
  CheckCircle2,
  ChevronDown,
  Code2,
  Play,
} from 'lucide-react';
import api from '@/lib/api';
import { useDatasets } from '@/lib/hooks/useDatasets';
import { useKnowledgeSources } from '@/lib/hooks/useKnowledge';

// ----------------------------------------------------------- RunnerCard

export interface RunnerCardProps {
  title: string;
  description?: string;
  endpoint: string;
  method?: 'POST' | 'GET';
  /** Build the body for the request from current form state. Throw to abort. */
  buildBody: () => any;
  onSuccess?: (data: any) => void;
  /** Disable run button when true */
  disabled?: boolean;
  children: ReactNode;
  /** Render the result; called with the unwrapped `data` field of ResponseBase. */
  renderResult?: (data: any, raw: any) => ReactNode;
  submitLabel?: string;
}

export function RunnerCard({
  title,
  description,
  endpoint,
  method = 'POST',
  buildBody,
  onSuccess,
  disabled,
  children,
  renderResult,
  submitLabel = 'Run',
}: RunnerCardProps) {
  const [pending, setPending] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [raw, setRaw] = useState<any>(null);
  const [showRaw, setShowRaw] = useState(false);

  async function handleRun() {
    setError(null);
    setRaw(null);
    let body: any;
    try {
      body = buildBody();
    } catch (e: any) {
      setError(e.message || 'Invalid input');
      return;
    }
    setPending(true);
    try {
      const res =
        method === 'GET'
          ? await api.get(endpoint, { params: body })
          : await api.post(endpoint, body);
      setRaw(res.data);
      onSuccess?.(res.data?.data ?? res.data);
    } catch (e: any) {
      const msg =
        e?.response?.data?.detail ||
        e?.response?.data?.message ||
        e?.message ||
        'Request failed';
      setError(typeof msg === 'string' ? msg : JSON.stringify(msg));
      setRaw(e?.response?.data ?? null);
    } finally {
      setPending(false);
    }
  }

  const data = raw?.data ?? raw;

  return (
    <Card>
      <CardHeader>
        <div className="flex items-start justify-between gap-3">
          <div className="space-y-1">
            <CardTitle>{title}</CardTitle>
            {description && (
              <p className="text-sm text-gray-500">{description}</p>
            )}
          </div>
          <code className="text-[11px] font-mono text-gray-400 whitespace-nowrap pt-1">
            {method} {endpoint}
          </code>
        </div>
      </CardHeader>
      <CardContent className="space-y-5">
        <div className="space-y-4">{children}</div>

        <div className="flex items-center gap-3 pt-2 border-t border-gray-100">
          <Button onClick={handleRun} loading={pending} disabled={disabled}>
            <Play className="w-4 h-4" /> {submitLabel}
          </Button>
          {raw && !error && (
            <Badge variant="success" className="gap-1">
              <CheckCircle2 className="w-3 h-3" /> ok
            </Badge>
          )}
          {error && (
            <Badge variant="destructive" className="gap-1">
              <AlertCircle className="w-3 h-3" /> error
            </Badge>
          )}
          {raw && (
            <button
              type="button"
              onClick={() => setShowRaw((v) => !v)}
              className="ml-auto inline-flex items-center gap-1 text-xs text-gray-500 hover:text-gray-700"
            >
              <Code2 className="w-3 h-3" />
              {showRaw ? 'Hide raw JSON' : 'Show raw JSON'}
              <ChevronDown
                className={`w-3 h-3 transition-transform ${showRaw ? 'rotate-180' : ''}`}
              />
            </button>
          )}
        </div>

        {error && (
          <div className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
            {error}
          </div>
        )}

        {raw && !error && renderResult && (
          <div className="rounded-xl border border-gray-200 bg-gray-50/50 p-4">
            {renderResult(data, raw)}
          </div>
        )}

        {showRaw && raw && (
          <pre className="rounded-xl border border-gray-200 bg-gray-900 text-gray-100 p-3 text-xs font-mono overflow-auto max-h-[320px] whitespace-pre-wrap break-words">
            {JSON.stringify(raw, null, 2)}
          </pre>
        )}
      </CardContent>
    </Card>
  );
}

// ----------------------------------------------------------- Field

export function Field({
  label,
  hint,
  children,
  required,
}: {
  label: string;
  hint?: string;
  required?: boolean;
  children: ReactNode;
}) {
  return (
    <div className="space-y-1.5">
      <label className="block text-sm font-medium text-gray-700">
        {label}
        {required && <span className="text-red-500 ml-1">*</span>}
      </label>
      {children}
      {hint && <p className="text-xs text-gray-400">{hint}</p>}
    </div>
  );
}

// ----------------------------------------------------------- StringListInput

export function StringListInput({
  value,
  onChange,
  placeholder,
  rows = 4,
}: {
  value: string[];
  onChange: (next: string[]) => void;
  placeholder?: string;
  rows?: number;
}) {
  return (
    <textarea
      className="w-full rounded-xl border border-gray-300 bg-white px-3 py-2 text-sm text-gray-900 placeholder:text-gray-400 focus:outline-none focus:ring-2 focus:ring-blue-500/30 focus:border-blue-400 font-mono"
      rows={rows}
      placeholder={placeholder ?? 'One item per line'}
      value={value.join('\n')}
      onChange={(e) =>
        onChange(
          e.target.value
            .split('\n')
            .map((s) => s.trim())
            .filter(Boolean)
        )
      }
    />
  );
}

// ----------------------------------------------------------- JsonInput

export function JsonInput({
  value,
  onChange,
  rows = 8,
  placeholder,
}: {
  value: string;
  onChange: (next: string) => void;
  rows?: number;
  placeholder?: string;
}) {
  return (
    <textarea
      className="w-full rounded-xl border border-gray-300 bg-white px-3 py-2 text-xs font-mono text-gray-900 placeholder:text-gray-400 focus:outline-none focus:ring-2 focus:ring-blue-500/30 focus:border-blue-400"
      rows={rows}
      placeholder={placeholder}
      spellCheck={false}
      value={value}
      onChange={(e) => onChange(e.target.value)}
    />
  );
}

export function parseJsonOrThrow<T = any>(text: string, fieldName: string): T {
  try {
    return JSON.parse(text);
  } catch (e: any) {
    throw new Error(`${fieldName}: invalid JSON — ${e.message}`);
  }
}

// ----------------------------------------------------------- DatasetPicker

export function DatasetPicker({
  value,
  onChange,
  multiple,
}: {
  value: string | string[];
  onChange: (id: string | string[]) => void;
  multiple?: boolean;
}) {
  const { data, isLoading } = useDatasets({ size: 100 });
  const items = data?.items ?? [];

  if (multiple) {
    const selected = Array.isArray(value) ? value : [];
    return (
      <div className="space-y-1 max-h-48 overflow-auto rounded-xl border border-gray-200 bg-white p-2">
        {isLoading && <p className="text-xs text-gray-400 px-2 py-1">Loading…</p>}
        {!isLoading && items.length === 0 && (
          <p className="text-xs text-gray-400 px-2 py-1">No datasets yet.</p>
        )}
        {items.map((d: any) => (
          <label
            key={d.id}
            className="flex items-center gap-2 px-2 py-1 rounded-lg hover:bg-gray-50 cursor-pointer"
          >
            <input
              type="checkbox"
              checked={selected.includes(d.id)}
              onChange={(e) => {
                const next = e.target.checked
                  ? [...selected, d.id]
                  : selected.filter((x) => x !== d.id);
                onChange(next);
              }}
            />
            <span className="text-sm text-gray-800 truncate">{d.name}</span>
            <span className="ml-auto text-[10px] font-mono text-gray-400 truncate">
              {String(d.id).slice(0, 8)}
            </span>
          </label>
        ))}
      </div>
    );
  }

  return (
    <Select value={typeof value === 'string' ? value : ''} onValueChange={(v) => onChange(v)}>
      <SelectTrigger>
        <SelectValue placeholder={isLoading ? 'Loading…' : 'Select a dataset'} />
      </SelectTrigger>
      <SelectContent>
        {items.map((d: any) => (
          <SelectItem key={d.id} value={d.id}>
            {d.name}
          </SelectItem>
        ))}
      </SelectContent>
    </Select>
  );
}

// ----------------------------------------------------------- KnowledgePicker

export function KnowledgePicker({
  value,
  onChange,
}: {
  value: string;
  onChange: (id: string) => void;
}) {
  const { data, isLoading } = useKnowledgeSources();
  const items = data ?? [];
  return (
    <Select value={value} onValueChange={(v) => onChange(v)}>
      <SelectTrigger>
        <SelectValue placeholder={isLoading ? 'Loading…' : 'Select a knowledge source'} />
      </SelectTrigger>
      <SelectContent>
        {items.map((k: any) => (
          <SelectItem key={k.id} value={k.id}>
            {k.name}
          </SelectItem>
        ))}
      </SelectContent>
    </Select>
  );
}

// ----------------------------------------------------------- Number inputs

export function NumberField({
  label,
  value,
  onChange,
  min,
  max,
  step,
  hint,
}: {
  label: string;
  value: number;
  onChange: (n: number) => void;
  min?: number;
  max?: number;
  step?: number;
  hint?: string;
}) {
  return (
    <Field label={label} hint={hint}>
      <Input
        type="number"
        min={min}
        max={max}
        step={step}
        value={Number.isFinite(value) ? value : ''}
        onChange={(e) => onChange(Number(e.target.value))}
      />
    </Field>
  );
}

// ----------------------------------------------------------- Result widgets

export function MetricGrid({
  metrics,
}: {
  metrics: Record<string, number | string | null | undefined>;
}) {
  const entries = Object.entries(metrics).filter(([, v]) => v !== undefined && v !== null);
  if (entries.length === 0) return null;
  return (
    <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 gap-3">
      {entries.map(([k, v]) => (
        <div
          key={k}
          className="rounded-xl border border-gray-200 bg-white p-3 shadow-sm"
        >
          <p className="text-[11px] font-medium uppercase tracking-wide text-gray-400">
            {k}
          </p>
          <p className="text-lg font-semibold text-gray-900 mt-0.5 truncate">
            {typeof v === 'number' ? formatNumber(v) : String(v)}
          </p>
        </div>
      ))}
    </div>
  );
}

export function formatNumber(n: number, digits = 4): string {
  if (Number.isInteger(n)) return n.toLocaleString();
  if (Math.abs(n) < 0.0001 && n !== 0) return n.toExponential(2);
  return n.toFixed(digits);
}

export function RecordsPreview({
  records,
  max = 5,
}: {
  records: any[];
  max?: number;
}) {
  if (!Array.isArray(records) || records.length === 0)
    return <p className="text-sm text-gray-500">No records returned.</p>;
  const head = records.slice(0, max);
  return (
    <div className="space-y-3">
      <p className="text-xs text-gray-500">
        Showing {head.length} of {records.length}
      </p>
      <div className="space-y-2">
        {head.map((r, i) => (
          <pre
            key={i}
            className="rounded-lg border border-gray-200 bg-white p-3 text-xs font-mono text-gray-800 overflow-auto max-h-48"
          >
            {JSON.stringify(r, null, 2)}
          </pre>
        ))}
      </div>
    </div>
  );
}

export function RowsTable({ rows, max = 20 }: { rows: any[]; max?: number }) {
  if (!Array.isArray(rows) || rows.length === 0)
    return <p className="text-sm text-gray-500">No rows.</p>;
  const head = rows.slice(0, max);
  const cols = Array.from(
    head.reduce<Set<string>>((set, r) => {
      Object.keys(r ?? {}).forEach((k) => set.add(k));
      return set;
    }, new Set<string>())
  );
  return (
    <div className="space-y-2">
      <p className="text-xs text-gray-500">
        Showing {head.length} of {rows.length} rows
      </p>
      <div className="overflow-auto rounded-xl border border-gray-200 bg-white max-h-[420px]">
        <table className="min-w-full text-xs">
          <thead className="bg-gray-50">
            <tr>
              {cols.map((c) => (
                <th
                  key={c}
                  className="px-3 py-2 text-left font-semibold text-gray-600 border-b border-gray-200 sticky top-0 bg-gray-50"
                >
                  {c}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {head.map((r, i) => (
              <tr key={i} className="even:bg-gray-50/50">
                {cols.map((c) => (
                  <td
                    key={c}
                    className="px-3 py-2 text-gray-800 border-b border-gray-100 whitespace-nowrap max-w-[240px] truncate"
                    title={typeof r[c] === 'object' ? JSON.stringify(r[c]) : String(r[c] ?? '')}
                  >
                    {typeof r[c] === 'object'
                      ? JSON.stringify(r[c])
                      : String(r[c] ?? '')}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

export function PassFail({ passed, label }: { passed: boolean; label?: string }) {
  return passed ? (
    <Badge variant="success" className="gap-1">
      <CheckCircle2 className="w-3 h-3" /> {label ?? 'Passed'}
    </Badge>
  ) : (
    <Badge variant="destructive" className="gap-1">
      <AlertCircle className="w-3 h-3" /> {label ?? 'Failed'}
    </Badge>
  );
}
