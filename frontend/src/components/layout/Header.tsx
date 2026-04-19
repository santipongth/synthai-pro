'use client';

import React, { useEffect, useState, useCallback } from 'react';
import { useRouter } from 'next/navigation';
import { cn } from '@/lib/utils';
import { Button } from '@/components/ui/button';
import { Avatar, AvatarFallback, AvatarImage } from '@/components/ui/avatar';
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu';
import {
  Bell,
  Search,
  Settings,
  LogOut,
  User,
  HelpCircle,
  CheckCheck,
  Trash2,
} from 'lucide-react';
import { Input } from '@/components/ui/input';
import { clearAuth } from '@/lib/auth';
import api, { endpoints } from '@/lib/api';

interface HeaderProps {
  title?: string;
  subtitle?: string;
  actions?: React.ReactNode;
}

interface NotificationItem {
  id: string;
  type: string;
  severity: 'info' | 'success' | 'warning' | 'error';
  title: string;
  message: string | null;
  link_url: string | null;
  payload: Record<string, unknown>;
  read: boolean;
  read_at: string | null;
  created_at: string;
}

const SEVERITY_DOT: Record<string, string> = {
  info: 'bg-blue-500',
  success: 'bg-emerald-500',
  warning: 'bg-amber-500',
  error: 'bg-red-500',
};

function timeAgo(iso: string): string {
  const then = new Date(iso).getTime();
  const diff = Math.max(0, Date.now() - then);
  const m = Math.floor(diff / 60000);
  if (m < 1) return 'เมื่อสักครู่';
  if (m < 60) return `${m} นาทีที่แล้ว`;
  const h = Math.floor(m / 60);
  if (h < 24) return `${h} ชั่วโมงที่แล้ว`;
  const d = Math.floor(h / 24);
  return `${d} วันที่แล้ว`;
}

export function Header({ title, subtitle, actions }: HeaderProps) {
  const router = useRouter();
  const [notifications, setNotifications] = useState<NotificationItem[]>([]);
  const [unreadCount, setUnreadCount] = useState(0);

  const fetchNotifications = useCallback(async () => {
    try {
      const res = await api.get(endpoints.notifications.list, {
        params: { page: 1, size: 10 },
      });
      const payload = res.data?.data ?? res.data;
      setNotifications(payload?.items ?? []);
      setUnreadCount(payload?.meta?.unread_count ?? 0);
    } catch {
      // silent — stale state is fine for the bell
    }
  }, []);

  const fetchUnread = useCallback(async () => {
    try {
      const res = await api.get(endpoints.notifications.unreadCount);
      const payload = res.data?.data ?? res.data;
      setUnreadCount(payload?.unread_count ?? 0);
    } catch {
      /* ignore */
    }
  }, []);

  useEffect(() => {
    fetchNotifications();
    const id = setInterval(fetchUnread, 30000);
    return () => clearInterval(id);
  }, [fetchNotifications, fetchUnread]);

  const handleMarkRead = async (n: NotificationItem) => {
    if (!n.read) {
      try {
        await api.post(endpoints.notifications.markRead(n.id));
      } catch {
        /* ignore */
      }
    }
    if (n.link_url) router.push(n.link_url);
    fetchNotifications();
  };

  const handleMarkAllRead = async (e: React.MouseEvent) => {
    e.stopPropagation();
    try {
      await api.post(endpoints.notifications.markAllRead);
      fetchNotifications();
    } catch {
      /* ignore */
    }
  };

  const handleClearRead = async (e: React.MouseEvent) => {
    e.stopPropagation();
    try {
      await api.delete(endpoints.notifications.clear, { params: { only_read: true } });
      fetchNotifications();
    } catch {
      /* ignore */
    }
  };

  const handleLogout = () => {
    clearAuth();
    router.push('/auth');
  };

  return (
    <header className="h-16 bg-white border-b border-gray-200 sticky top-0 z-30">
      <div className="h-full px-6 flex items-center justify-between">
        {/* Left: Title & Search */}
        <div className="flex items-center gap-6 flex-1">
          {title ? (
            <div>
              <h1 className="text-xl font-bold text-gray-900">{title}</h1>
              {subtitle && <p className="text-sm text-gray-500">{subtitle}</p>}
            </div>
          ) : (
            <div className="relative w-72">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" />
              <Input
                type="search"
                placeholder="ค้นหาชุดข้อมูล โมเดล หรือโปรเจกต์..."
                className="pl-10 bg-gray-50 border-gray-200 text-gray-900 placeholder:text-gray-400 focus:bg-white"
              />
            </div>
          )}
        </div>

        {/* Right: Actions & User */}
        <div className="flex items-center gap-2">
          {actions && <div className="flex items-center gap-2 mr-2">{actions}</div>}

          {/* Notifications */}
          <DropdownMenu onOpenChange={(open) => open && fetchNotifications()}>
            <DropdownMenuTrigger asChild>
              <Button
                variant="ghost"
                size="icon"
                className="relative text-gray-500 hover:text-gray-700 hover:bg-gray-100"
                aria-label="Notifications"
              >
                <Bell className="w-5 h-5" />
                {unreadCount > 0 && (
                  <span className="absolute -top-0.5 -right-0.5 min-w-[16px] h-4 px-1 bg-blue-600 rounded-full text-[10px] flex items-center justify-center text-white font-bold">
                    {unreadCount > 99 ? '99+' : unreadCount}
                  </span>
                )}
              </Button>
            </DropdownMenuTrigger>
            <DropdownMenuContent align="end" className="w-96 bg-white border-gray-200 shadow-lg max-h-[480px] overflow-y-auto">
              <div className="flex items-center justify-between px-2 py-1.5">
                <DropdownMenuLabel className="text-gray-900 font-semibold p-0">
                  การแจ้งเตือน{unreadCount > 0 ? ` (${unreadCount})` : ''}
                </DropdownMenuLabel>
                <div className="flex items-center gap-1">
                  {unreadCount > 0 && (
                    <Button variant="ghost" size="sm" className="h-7 px-2 text-xs text-blue-600 hover:bg-blue-50" onClick={handleMarkAllRead}>
                      <CheckCheck className="w-3 h-3 mr-1" />
                      อ่านทั้งหมด
                    </Button>
                  )}
                  {notifications.some(n => n.read) && (
                    <Button variant="ghost" size="sm" className="h-7 px-2 text-xs text-gray-500 hover:bg-gray-50" onClick={handleClearRead}>
                      <Trash2 className="w-3 h-3 mr-1" />
                      ล้าง
                    </Button>
                  )}
                </div>
              </div>
              <DropdownMenuSeparator className="bg-gray-100" />
              {notifications.length === 0 ? (
                <div className="p-6 text-center text-sm text-gray-400">
                  ยังไม่มีการแจ้งเตือน
                </div>
              ) : (
                notifications.map((n) => (
                  <DropdownMenuItem
                    key={n.id}
                    className={cn(
                      'flex flex-col items-start p-3 cursor-pointer',
                      !n.read && 'bg-blue-50/60'
                    )}
                    onSelect={() => handleMarkRead(n)}
                  >
                    <div className="flex items-center gap-2 w-full">
                      <span className={cn('w-2 h-2 rounded-full flex-shrink-0', SEVERITY_DOT[n.severity] ?? 'bg-gray-300')} />
                      <span className="text-sm font-medium text-gray-900 truncate flex-1">{n.title}</span>
                      {!n.read && (
                        <span className="w-2 h-2 bg-blue-500 rounded-full flex-shrink-0" />
                      )}
                    </div>
                    {n.message && (
                      <span className="text-xs text-gray-500 mt-0.5 ml-4 line-clamp-2">
                        {n.message}
                      </span>
                    )}
                    <span className="text-xs text-gray-400 mt-1 ml-4">{timeAgo(n.created_at)}</span>
                  </DropdownMenuItem>
                ))
              )}
            </DropdownMenuContent>
          </DropdownMenu>

          {/* User Menu */}
          <DropdownMenu>
            <DropdownMenuTrigger asChild>
              <Button variant="ghost" className="flex items-center gap-2.5 hover:bg-gray-100 px-2">
                <Avatar className="w-8 h-8 border border-gray-200">
                  <AvatarImage src="/avatars/user.png" alt="User" />
                  <AvatarFallback className="bg-gradient-to-br from-blue-500 to-indigo-600 text-white text-sm font-medium">
                    U
                  </AvatarFallback>
                </Avatar>
                <div className="text-left hidden sm:block">
                  <p className="text-sm font-medium text-gray-900 leading-none">ผู้ใช้งาน</p>
                  <p className="text-xs text-gray-500 mt-0.5">Admin</p>
                </div>
              </Button>
            </DropdownMenuTrigger>
            <DropdownMenuContent align="end" className="w-52 bg-white border-gray-200 shadow-lg">
              <DropdownMenuLabel className="text-gray-900 font-medium">บัญชีของฉัน</DropdownMenuLabel>
              <DropdownMenuSeparator className="bg-gray-100" />
              <DropdownMenuItem
                className="text-gray-700 hover:bg-gray-50 cursor-pointer"
                onClick={() => router.push('/settings')}
              >
                <User className="w-4 h-4 mr-2 text-gray-500" />
                โปรไฟล์
              </DropdownMenuItem>
              <DropdownMenuItem
                className="text-gray-700 hover:bg-gray-50 cursor-pointer"
                onClick={() => router.push('/settings')}
              >
                <Settings className="w-4 h-4 mr-2 text-gray-500" />
                ตั้งค่า
              </DropdownMenuItem>
              <DropdownMenuItem className="text-gray-700 hover:bg-gray-50 cursor-pointer">
                <HelpCircle className="w-4 h-4 mr-2 text-gray-500" />
                ช่วยเหลือ
              </DropdownMenuItem>
              <DropdownMenuSeparator className="bg-gray-100" />
              <DropdownMenuItem
                className="text-red-600 hover:bg-red-50 cursor-pointer"
                onClick={handleLogout}
              >
                <LogOut className="w-4 h-4 mr-2" />
                ออกจากระบบ
              </DropdownMenuItem>
            </DropdownMenuContent>
          </DropdownMenu>
        </div>
      </div>
    </header>
  );
}
