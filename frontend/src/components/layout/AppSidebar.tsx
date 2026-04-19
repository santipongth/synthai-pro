'use client';

import React from 'react';
import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { cn } from '@/lib/utils';
import {
  LayoutDashboard,
  Sparkles,
  ClipboardCheck,
  Database,
  BarChart3,
  Settings,
  BookOpen,
  ChevronLeft,
  ChevronRight,
  LayoutTemplate,
} from 'lucide-react';

interface NavItem {
  href: string;
  label: string;
  icon: React.ElementType;
  badge?: number;
}

const mainNavItems: NavItem[] = [
  { href: '/', label: 'แดชบอร์ด', icon: LayoutDashboard },
  { href: '/generate', label: 'สร้างชุดข้อมูล', icon: Sparkles },
  { href: '/review', label: 'ตรวจสอบ HITL', icon: ClipboardCheck },
  { href: '/datasets', label: 'ชุดข้อมูล', icon: Database },
  { href: '/templates', label: 'Templates', icon: LayoutTemplate },
  { href: '/analytics', label: 'วิเคราะห์', icon: BarChart3 },
];

const secondaryNavItems: NavItem[] = [
  { href: '/settings', label: 'ตั้งค่า', icon: Settings },
  { href: '/docs', label: 'เอกสาร', icon: BookOpen },
];

interface AppSidebarProps {
  collapsed: boolean;
  onToggle: () => void;
}

export function AppSidebar({ collapsed, onToggle }: AppSidebarProps) {
  const pathname = usePathname();

  const NavLink = ({ item }: { item: NavItem }) => {
    const isActive = pathname === item.href || (item.href !== '/' && pathname.startsWith(`${item.href}/`));
    const Icon = item.icon;

    return (
      <Link
        href={item.href}
        title={collapsed ? item.label : undefined}
        className={cn(
          'flex items-center gap-3 px-3 py-2.5 rounded-xl transition-all duration-150 group relative',
          isActive
            ? 'bg-blue-50 text-blue-700'
            : 'text-gray-600 hover:bg-gray-100 hover:text-gray-900'
        )}
      >
        <Icon className={cn(
          'w-5 h-5 flex-shrink-0',
          isActive ? 'text-blue-600' : 'text-gray-400 group-hover:text-gray-600'
        )} />
        {!collapsed && (
          <>
            <span className="text-sm font-medium truncate">{item.label}</span>
            {item.badge && (
              <span className="ml-auto bg-blue-600 text-white text-xs font-bold px-2 py-0.5 rounded-full">
                {item.badge}
              </span>
            )}
          </>
        )}
        {collapsed && item.badge && (
          <span className="absolute -top-1 -right-1 w-4 h-4 bg-blue-600 rounded-full text-[10px] flex items-center justify-center text-white font-bold">
            {item.badge}
          </span>
        )}
      </Link>
    );
  };

  return (
    <aside
      className={cn(
        'fixed left-0 top-0 h-screen z-40 transition-all duration-300 ease-in-out',
        'bg-white border-r border-gray-200',
        collapsed ? 'w-16' : 'w-64'
      )}
    >
      {/* Logo */}
      <div className="h-16 flex items-center px-4 border-b border-gray-200">
        <Link href="/" className="flex items-center gap-3">
          <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-blue-500 to-indigo-600 flex items-center justify-center flex-shrink-0 shadow-sm">
            <Sparkles className="w-4 h-4 text-white" />
          </div>
          {!collapsed && (
            <span className="font-bold text-lg bg-gradient-to-r from-blue-600 to-indigo-600 bg-clip-text text-transparent">
              SynthAI Pro
            </span>
          )}
        </Link>
      </div>

      {/* Toggle Button */}
      <button
        onClick={onToggle}
        className="absolute -right-3 top-20 w-6 h-6 bg-white border border-gray-200 rounded-full flex items-center justify-center text-gray-400 hover:text-gray-700 hover:border-gray-300 shadow-sm transition-colors"
      >
        {collapsed ? <ChevronRight className="w-3 h-3" /> : <ChevronLeft className="w-3 h-3" />}
      </button>

      {/* Navigation */}
      <nav className="p-3 space-y-1 overflow-y-auto h-[calc(100vh-4rem)] scrollbar-hide">
        {/* Main Nav */}
        <div className="space-y-0.5">
          {!collapsed && (
            <p className="px-3 py-2 text-[11px] font-semibold text-gray-400 uppercase tracking-wider">
              เมนูหลัก
            </p>
          )}
          {mainNavItems.map((item) => (
            <NavLink key={item.href} item={item} />
          ))}
        </div>

        {/* Divider */}
        <div className="my-3 border-t border-gray-100" />

        {/* Secondary Nav */}
        <div className="space-y-0.5">
          {!collapsed && (
            <p className="px-3 py-2 text-[11px] font-semibold text-gray-400 uppercase tracking-wider">
              จัดการ
            </p>
          )}
          {secondaryNavItems.map((item) => (
            <NavLink key={item.href} item={item} />
          ))}
        </div>
      </nav>
    </aside>
  );
}
