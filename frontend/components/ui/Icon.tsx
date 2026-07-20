/**
 * Lightweight inline SVG icon set.
 * No external library, no emoji. Each icon inherits `currentColor` and
 * accepts size/className props for consistent sizing.
 *
 * Usage:
 *   <Icon name="dashboard" />
 *   <Icon name="map" className="w-5 h-5 text-brand-600" />
 */
import clsx from 'clsx';
import { SVGProps } from 'react';

export type IconName =
  | 'dashboard'
  | 'map'
  | 'list'
  | 'trophy'
  | 'compare'
  | 'mail'
  | 'check'
  | 'calendar'
  | 'kanban'
  | 'activity'
  | 'cpu'
  | 'chart'
  | 'settings'
  | 'star'
  | 'starFilled'
  | 'trash'
  | 'plus'
  | 'x'
  | 'warning'
  | 'search'
  | 'chevronDown'
  | 'chevronRight'
  | 'building'
  | 'phone'
  | 'edit'
  | 'download'
  | 'play'
  | 'refresh'
  | 'filter'
  | 'send';

interface IconProps extends SVGProps<SVGSVGElement> {
  name: IconName;
  /** Tailwind size classes; defaults to 18px square via w-[18px] h-[18px]. */
  className?: string;
  /** Square pixel size — alternative to className. */
  size?: number;
}

const PATHS: Record<IconName, JSX.Element> = {
  dashboard: (
    <>
      <rect x="3" y="3" width="7" height="9" rx="1" />
      <rect x="14" y="3" width="7" height="5" rx="1" />
      <rect x="14" y="12" width="7" height="9" rx="1" />
      <rect x="3" y="16" width="7" height="5" rx="1" />
    </>
  ),
  map: (
    <>
      <path d="M9 3L3 5v16l6-2 6 2 6-2V3l-6 2-6-2z" />
      <path d="M9 3v16" />
      <path d="M15 5v16" />
    </>
  ),
  list: (
    <>
      <path d="M8 6h13" />
      <path d="M8 12h13" />
      <path d="M8 18h13" />
      <circle cx="3.5" cy="6" r="1" />
      <circle cx="3.5" cy="12" r="1" />
      <circle cx="3.5" cy="18" r="1" />
    </>
  ),
  trophy: (
    <>
      <path d="M6 4h12v3a6 6 0 01-12 0V4z" />
      <path d="M6 6H3v1a3 3 0 003 3" />
      <path d="M18 6h3v1a3 3 0 01-3 3" />
      <path d="M9 16h6" />
      <path d="M12 13v3" />
      <path d="M8 20h8" />
    </>
  ),
  compare: (
    <>
      <path d="M12 3v18" />
      <path d="M5 8l-2 4 2 4" />
      <path d="M3 12h7" />
      <path d="M19 8l2 4-2 4" />
      <path d="M21 12h-7" />
    </>
  ),
  mail: (
    <>
      <rect x="3" y="5" width="18" height="14" rx="2" />
      <path d="M3 7l9 6 9-6" />
    </>
  ),
  check: <path d="M5 12l5 5L20 7" />,
  calendar: (
    <>
      <rect x="3" y="4" width="18" height="17" rx="2" />
      <path d="M3 9h18" />
      <path d="M8 2v4" />
      <path d="M16 2v4" />
    </>
  ),
  kanban: (
    <>
      <rect x="3" y="3" width="18" height="18" rx="2" />
      <path d="M9 3v8" />
      <path d="M15 3v5" />
    </>
  ),
  activity: <path d="M3 12h4l3-9 4 18 3-9h4" />,
  cpu: (
    <>
      <rect x="6" y="6" width="12" height="12" rx="1" />
      <rect x="9" y="9" width="6" height="6" rx="1" />
      <path d="M9 2v3M15 2v3M9 19v3M15 19v3M2 9h3M2 15h3M19 9h3M19 15h3" />
    </>
  ),
  chart: (
    <>
      <path d="M3 3v18h18" />
      <path d="M7 15l4-5 3 3 5-7" />
    </>
  ),
  settings: (
    <>
      <circle cx="12" cy="12" r="3" />
      <path d="M19.4 15a1.6 1.6 0 00.3 1.7l.1.1a2 2 0 01-2.8 2.8l-.1-.1a1.6 1.6 0 00-1.7-.3 1.6 1.6 0 00-1 1.5V21a2 2 0 11-4 0v-.1a1.6 1.6 0 00-1-1.5 1.6 1.6 0 00-1.7.3l-.1.1a2 2 0 11-2.8-2.8l.1-.1a1.6 1.6 0 00.3-1.7 1.6 1.6 0 00-1.5-1H3a2 2 0 110-4h.1a1.6 1.6 0 001.5-1 1.6 1.6 0 00-.3-1.7l-.1-.1a2 2 0 112.8-2.8l.1.1a1.6 1.6 0 001.7.3H9a1.6 1.6 0 001-1.5V3a2 2 0 114 0v.1a1.6 1.6 0 001 1.5 1.6 1.6 0 001.7-.3l.1-.1a2 2 0 112.8 2.8l-.1.1a1.6 1.6 0 00-.3 1.7V9a1.6 1.6 0 001.5 1H21a2 2 0 110 4h-.1a1.6 1.6 0 00-1.5 1z" />
    </>
  ),
  star: <path d="M12 3l2.7 5.5 6 0.9-4.4 4.2 1 6L12 17l-5.4 2.8 1-6L3.3 9.4l6-0.9L12 3z" />,
  starFilled: (
    <path
      d="M12 3l2.7 5.5 6 0.9-4.4 4.2 1 6L12 17l-5.4 2.8 1-6L3.3 9.4l6-0.9L12 3z"
      fill="currentColor"
      stroke="none"
    />
  ),
  trash: (
    <>
      <path d="M3 6h18" />
      <path d="M8 6V4a2 2 0 012-2h4a2 2 0 012 2v2" />
      <path d="M5 6l1 14a2 2 0 002 2h8a2 2 0 002-2l1-14" />
      <path d="M10 11v6" />
      <path d="M14 11v6" />
    </>
  ),
  plus: (
    <>
      <path d="M12 5v14" />
      <path d="M5 12h14" />
    </>
  ),
  x: (
    <>
      <path d="M6 6l12 12" />
      <path d="M18 6L6 18" />
    </>
  ),
  warning: (
    <>
      <path d="M10.3 3.9L1.8 18a2 2 0 001.7 3h17a2 2 0 001.7-3L13.7 3.9a2 2 0 00-3.4 0z" />
      <path d="M12 9v4" />
      <path d="M12 17h.01" />
    </>
  ),
  search: (
    <>
      <circle cx="11" cy="11" r="7" />
      <path d="M21 21l-5-5" />
    </>
  ),
  chevronDown: <path d="M6 9l6 6 6-6" />,
  chevronRight: <path d="M9 6l6 6-6 6" />,
  building: (
    <>
      <rect x="4" y="3" width="16" height="18" rx="1" />
      <path d="M9 7h2M13 7h2M9 11h2M13 11h2M9 15h2M13 15h2" />
      <path d="M10 21v-3h4v3" />
    </>
  ),
  phone: (
    <path d="M22 16.9v3a2 2 0 01-2.2 2 19.8 19.8 0 01-8.6-3 19.5 19.5 0 01-6-6 19.8 19.8 0 01-3-8.6A2 2 0 014.1 2h3a2 2 0 012 1.7c.1 1 .4 1.9.7 2.8a2 2 0 01-.5 2.1L8.1 9.9a16 16 0 006 6l1.3-1.3a2 2 0 012.1-.5c.9.3 1.8.6 2.8.7a2 2 0 011.7 2z" />
  ),
  edit: (
    <>
      <path d="M11 4H4a2 2 0 00-2 2v14a2 2 0 002 2h14a2 2 0 002-2v-7" />
      <path d="M18.5 2.5a2.1 2.1 0 013 3L12 15l-4 1 1-4 9.5-9.5z" />
    </>
  ),
  download: (
    <>
      <path d="M21 15v4a2 2 0 01-2 2H5a2 2 0 01-2-2v-4" />
      <path d="M7 10l5 5 5-5" />
      <path d="M12 15V3" />
    </>
  ),
  play: <path d="M5 3l16 9-16 9V3z" fill="currentColor" stroke="none" />,
  refresh: (
    <>
      <path d="M21 2v6h-6" />
      <path d="M3 12a9 9 0 0115-6.7L21 8" />
      <path d="M3 22v-6h6" />
      <path d="M21 12a9 9 0 01-15 6.7L3 16" />
    </>
  ),
  filter: <path d="M22 3H2l8 9.5V19l4 2v-8.5L22 3z" />,
  send: (
    <>
      <path d="M22 2L11 13" />
      <path d="M22 2l-7 20-4-9-9-4 20-7z" />
    </>
  ),
};

export default function Icon({ name, className, size, ...rest }: IconProps) {
  const cls = clsx(
    'inline-block shrink-0',
    size ? `w-[${size}px] h-[${size}px]` : 'w-[18px] h-[18px]',
    className,
  );
  return (
    <svg
      xmlns="http://www.w3.org/2000/svg"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth={1.75}
      strokeLinecap="round"
      strokeLinejoin="round"
      className={cls}
      aria-hidden="true"
      {...rest}
    >
      {PATHS[name]}
    </svg>
  );
}
