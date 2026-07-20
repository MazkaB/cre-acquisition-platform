'use client';

import { MapContainer, TileLayer, CircleMarker, Tooltip, useMap } from 'react-leaflet';
import { useEffect, useMemo, useState } from 'react';
import { apiFetch } from '@/lib/api';

interface HeatPoint {
  type: 'Feature';
  geometry: { type: 'Point'; coordinates: [number, number] };
  properties: {
    id: string;
    parcel_id: string;
    address?: string;
    acquisition_score: number | null;
    confidence: number | null;
  };
}

interface HeatCollection {
  type: 'FeatureCollection';
  features: HeatPoint[];
}

const TEMPE_CENTER: [number, number] = [33.371, -111.939];

function FitBounds({ points }: { points: HeatPoint[] }) {
  const map = useMap();
  useEffect(() => {
    if (points.length > 0) {
      const lats = points.map((p) => p.geometry.coordinates[1]);
      const lngs = points.map((p) => p.geometry.coordinates[0]);
      const south = Math.min(...lats) - 0.005;
      const north = Math.max(...lats) + 0.005;
      const west = Math.min(...lngs) - 0.005;
      const east = Math.max(...lngs) + 0.005;
      // @ts-ignore leaflet types are vendored via react-leaflet
      import('leaflet').then((L) => {
        map.fitBounds([
          [south, west],
          [north, east],
        ]);
      });
    }
  }, [points, map]);
  return null;
}

function colorFor(score: number | null): string {
  if (score == null) return '#94a3b8';
  if (score >= 75) return '#10b981';
  if (score >= 60) return '#3b82f6';
  if (score >= 40) return '#f59e0b';
  return '#ef4444';
}

export default function MapView({
  onSelect,
}: {
  onSelect?: (id: string) => void;
}) {
  const [data, setData] = useState<HeatCollection | null>(null);

  useEffect(() => {
    apiFetch<HeatCollection>('/maps/heatmap?limit=1000')
      .then(setData)
      .catch(() => setData({ type: 'FeatureCollection', features: [] }));
  }, []);

  const points = useMemo(() => data?.features || [], [data]);

  return (
    <MapContainer
      center={TEMPE_CENTER}
      zoom={14}
      scrollWheelZoom
      className="h-full w-full"
    >
      <TileLayer
        url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
      />
      <FitBounds points={points} />
      {points.map((p) => {
        const [lng, lat] = p.geometry.coordinates;
        const score = p.properties.acquisition_score;
        return (
          <CircleMarker
            key={p.properties.id}
            center={[lat, lng]}
            radius={9}
            pathOptions={{
              color: colorFor(score),
              fillColor: colorFor(score),
              fillOpacity: 0.75,
              weight: 1,
            }}
            eventHandlers={{
              click: () => onSelect?.(p.properties.id),
            }}
          >
            <Tooltip direction="top">
              <div className="text-xs">
                <div className="font-semibold">
                  {p.properties.address || p.properties.parcel_id}
                </div>
                <div>Score: {score != null ? score.toFixed(1) : '—'}</div>
              </div>
            </Tooltip>
          </CircleMarker>
        );
      })}
    </MapContainer>
  );
}
