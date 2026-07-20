'use client';

import Link from 'next/link';
import { usePathname } from 'next/navigation';
import clsx from 'clsx';

interface NavItem {
  href: string;
  label: string;
  icon: string;
  group?: string;
}

const NAV: NavItem[] = [
  { href: '/', label: 'Executive Dashboard', icon: '🏠', group: 'Overview' },
  { href: '/map', label: 'Interactive Map', icon: '🗺️', group: 'Overview' },
  { href: '/properties', label: 'Property Explorer', icon: '📋', group: 'Overview' },
  { href: '/ranking', label: 'AI Ranking', icon: '🏆', group: 'Overview' },
  { href: '/compare', label: 'Compare', icon: '⚖️', group: 'Overview' },
  { href: '/outreach', label: 'Campaign Manager', icon: '✉️', group: 'Outreach' },
  { href: '/outreach/approvals', label: 'Approval Queue', icon: '✅', group: 'Outreach' },
  { href: '/campaigns', label: 'Campaigns', icon: '📅', group: 'Outreach' },
  { href: '/crm', label: 'CRM Pipeline', icon: '📊', group: 'CRM' },
  { href: '/activity', label: 'Activity Feed', icon: '📜', group: 'CRM' },
  { href: '/agents', label: 'Agent Console', icon: '🤖', group: 'System' },
  { href: '/reports', label: 'Reports', icon: '📈', group: 'System' },
  { href: '/settings', label: 'Settings', icon: '⚙️', group: 'System' },
];

export default function Sidebar() {
  const pathname = usePathname();
  let lastGroup = '';

  return (
    <aside className="flex h-screen w-64 flex-shrink-0 flex-col border-r border-slate-200 bg-white">
      <div className="flex h-16 items-center gap-2 border-b border-slate-200 px-4">
        <div className="flex h-9 w-9 items-center justify-center rounded-md bg-brand-600 text-white font-bold">
          CR
        </div>
        <div>
          <div className="text-sm font-semibold text-slate-900">
            CRE Platform
          </div>
          <div className="text-xs text-slate-500">v1 · Local</div>
        </div>
      </div>
      <nav className="flex-1 overflow-y-auto p-2">
        {NAV.map((item) => {
          const showGroup = item.group !== lastGroup;
          lastGroup = item.group || '';
          const active =
            item.href === '/'
              ? pathname === '/'
              : pathname.startsWith(item.href);
          return (
            <div key={item.href}>
              {showGroup && (
                <div className="mt-3 mb-1 px-2 text-[10px] font-semibold uppercase tracking-wide text-slate-400">
                  {item.group}
                </div>
              )}
              <Link
                href={item.href}
                className={clsx(
                  'flex items-center gap-2 rounded-md px-2 py-2 text-sm',
                  active
                    ? 'bg-brand-50 font-medium text-brand-700'
                    : 'text-slate-700 hover:bg-slate-100',
                )}
              >
                <span className="text-base">{item.icon}</span>
                <span>{item.label}</span>
              </Link>
            </div>
          );
        })}
      </nav>
      <div className="border-t border-slate-200 p-3 text-xs text-slate-500">
        <div>🟢 Local Dev</div>
        <div>Gemini · PostgreSQL+PostGIS</div>
      </div>
    </aside>
  );
}
