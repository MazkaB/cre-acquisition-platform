'use client';

import Link from 'next/link';
import { usePathname } from 'next/navigation';
import clsx from 'clsx';
import Icon, { IconName } from '@/components/ui/Icon';

interface NavItem {
  href: string;
  label: string;
  icon: IconName;
  group?: string;
}

const NAV: NavItem[] = [
  { href: '/', label: 'Executive Dashboard', icon: 'dashboard', group: 'Overview' },
  { href: '/map', label: 'Interactive Map', icon: 'map', group: 'Overview' },
  { href: '/properties', label: 'Property Explorer', icon: 'list', group: 'Overview' },
  { href: '/ranking', label: 'AI Ranking', icon: 'trophy', group: 'Overview' },
  { href: '/compare', label: 'Compare', icon: 'compare', group: 'Overview' },
  { href: '/outreach', label: 'Campaign Manager', icon: 'mail', group: 'Outreach' },
  { href: '/outreach/approvals', label: 'Approval Queue', icon: 'check', group: 'Outreach' },
  { href: '/campaigns', label: 'Campaigns', icon: 'calendar', group: 'Outreach' },
  { href: '/crm', label: 'CRM Pipeline', icon: 'kanban', group: 'CRM' },
  { href: '/activity', label: 'Activity Feed', icon: 'activity', group: 'CRM' },
  { href: '/agents', label: 'Agent Console', icon: 'cpu', group: 'System' },
  { href: '/reports', label: 'Reports', icon: 'chart', group: 'System' },
  { href: '/settings', label: 'Settings', icon: 'settings', group: 'System' },
];

export default function Sidebar() {
  const pathname = usePathname();
  let lastGroup = '';

  return (
    <aside className="flex h-screen w-64 flex-shrink-0 flex-col border-r border-slate-200 bg-white">
      <div className="flex h-16 items-center gap-2.5 border-b border-slate-200 px-4">
        <div className="flex h-9 w-9 items-center justify-center rounded-md bg-brand-600 text-white">
          <Icon name="building" size={20} />
        </div>
        <div>
          <div className="text-sm font-semibold text-slate-900">
            CRE Platform
          </div>
          <div className="text-xs text-slate-500">Acquisition OS</div>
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
                  'flex items-center gap-2.5 rounded-md px-2 py-2 text-sm',
                  active
                    ? 'bg-brand-50 font-medium text-brand-700'
                    : 'text-slate-700 hover:bg-slate-100',
                )}
              >
                <Icon name={item.icon} className="w-[18px] h-[18px]" />
                <span>{item.label}</span>
              </Link>
            </div>
          );
        })}
      </nav>
      <div className="border-t border-slate-200 p-3 text-xs text-slate-500">
        <div className="flex items-center gap-1.5">
          <span className="inline-block h-2 w-2 rounded-full bg-emerald-500" />
          <span>Local Dev</span>
        </div>
        <div className="mt-1 text-slate-400">PostgreSQL + PostGIS</div>
      </div>
    </aside>
  );
}
