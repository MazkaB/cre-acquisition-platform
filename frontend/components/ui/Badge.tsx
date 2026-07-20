import clsx from 'clsx';

const COLORS: Record<string, string> = {
  gray: 'bg-slate-100 text-slate-700',
  blue: 'bg-blue-100 text-blue-700',
  green: 'bg-emerald-100 text-emerald-700',
  amber: 'bg-amber-100 text-amber-700',
  red: 'bg-rose-100 text-rose-700',
  brand: 'bg-brand-50 text-brand-700',
};

export default function Badge({
  children,
  color = 'gray',
}: {
  children: React.ReactNode;
  color?: keyof typeof COLORS;
}) {
  return (
    <span
      className={clsx(
        'inline-flex items-center rounded-full px-2 py-0.5 text-xs font-medium',
        COLORS[color],
      )}
    >
      {children}
    </span>
  );
}

export function ScoreBadge({ score }: { score?: number }) {
  if (score == null) return <span className="text-slate-400">—</span>;
  const color: keyof typeof COLORS =
    score >= 75 ? 'green' : score >= 60 ? 'blue' : score >= 40 ? 'amber' : 'red';
  return <Badge color={color}>{score.toFixed(0)}</Badge>;
}
