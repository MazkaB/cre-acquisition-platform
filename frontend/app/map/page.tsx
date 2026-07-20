'use client';

import dynamic from 'next/dynamic';
import { useRouter } from 'next/navigation';
import Card from '@/components/ui/Card';

const MapView = dynamic(() => import('@/components/map/MapView'), {
  ssr: false,
  loading: () => (
    <div className="flex h-full items-center justify-center text-slate-500">
      Loading map…
    </div>
  ),
});

export default function MapPage() {
  const router = useRouter();
  return (
    <div className="flex h-full flex-col p-4">
      <Card
        title="Interactive GIS Map"
        subtitle="OpenStreetMap · color-coded by acquisition score (green=high, red=low)"
        className="mb-3"
      >
        <div className="flex gap-4 text-xs text-slate-600">
          <Legend color="#10b981" label="≥ 75" />
          <Legend color="#3b82f6" label="60-74" />
          <Legend color="#f59e0b" label="40-59" />
          <Legend color="#ef4444" label="< 40" />
          <Legend color="#94a3b8" label="Unscored" />
        </div>
      </Card>
      <div className="flex-1 overflow-hidden rounded-lg border border-slate-200 bg-white shadow-sm">
        <MapView onSelect={(id) => router.push(`/properties/${id}`)} />
      </div>
    </div>
  );
}

function Legend({ color, label }: { color: string; label: string }) {
  return (
    <div className="flex items-center gap-1">
      <span
        className="inline-block h-3 w-3 rounded-full"
        style={{ backgroundColor: color }}
      />
      <span>{label}</span>
    </div>
  );
}
