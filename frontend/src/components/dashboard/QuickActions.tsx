'use client';

import React from 'react';
import { useRouter } from 'next/navigation';
import { cn } from '@/lib/utils';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import {
  Sparkles,
  Upload,
  Database,
  FileText,
  Zap,
  LayoutTemplate,
} from 'lucide-react';

interface QuickAction {
  id: string;
  label: string;
  description: string;
  icon: React.ElementType;
  href: string;
  iconBg: string;
  iconColor: string;
}

const quickActions: QuickAction[] = [
  {
    id: 'generate',
    label: 'สร้างชุดข้อมูล',
    description: 'สร้างชุดข้อมูล AI ใหม่',
    icon: Sparkles,
    href: '/generate',
    iconBg: 'bg-blue-50',
    iconColor: 'text-blue-600',
  },
  {
    id: 'review',
    label: 'ตรวจสอบ HITL',
    description: 'รายการรอตรวจสอบ',
    icon: FileText,
    href: '/review',
    iconBg: 'bg-amber-50',
    iconColor: 'text-amber-600',
  },
  {
    id: 'datasets',
    label: 'ชุดข้อมูล',
    description: 'เรียกดูชุดข้อมูล',
    icon: Database,
    href: '/datasets',
    iconBg: 'bg-indigo-50',
    iconColor: 'text-indigo-600',
  },
  {
    id: 'templates',
    label: 'Templates',
    description: 'จัดการเทมเพลต',
    icon: LayoutTemplate,
    href: '/templates',
    iconBg: 'bg-emerald-50',
    iconColor: 'text-emerald-600',
  },
  {
    id: 'upload',
    label: 'อัปโหลดไฟล์',
    description: 'อัปโหลดชุดข้อมูล',
    icon: Upload,
    href: '/datasets',
    iconBg: 'bg-purple-50',
    iconColor: 'text-purple-600',
  },
];

interface QuickActionsProps {
  className?: string;
  variant?: 'grid' | 'list';
}

export function QuickActions({ className, variant = 'list' }: QuickActionsProps) {
  const router = useRouter();

  if (variant === 'grid') {
    return (
      <Card className={cn('overflow-hidden', className)}>
        <CardHeader className="pb-3">
          <CardTitle className="text-base flex items-center gap-2">
            <Zap className="w-4 h-4 text-blue-500" />
            การดำเนินการด่วน
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-3 gap-2">
            {quickActions.map((action) => (
              <button
                key={action.id}
                onClick={() => router.push(action.href)}
                className="flex flex-col items-center gap-2 p-3 rounded-xl hover:bg-gray-50 transition-all group border border-transparent hover:border-gray-200 text-center"
              >
                <div className={cn('w-10 h-10 rounded-xl flex items-center justify-center', action.iconBg)}>
                  <action.icon className={cn('w-5 h-5', action.iconColor)} />
                </div>
                <span className="text-xs font-medium text-gray-700 group-hover:text-blue-600 transition-colors">
                  {action.label}
                </span>
              </button>
            ))}
          </div>
        </CardContent>
      </Card>
    );
  }

  return (
    <Card className={cn('overflow-hidden', className)}>
      <CardHeader className="pb-3">
        <CardTitle className="text-base flex items-center gap-2">
          <Zap className="w-4 h-4 text-blue-500" />
          การดำเนินการด่วน
        </CardTitle>
      </CardHeader>
      <CardContent className="space-y-1 p-4 pt-0">
        {quickActions.slice(0, 5).map((action) => (
          <button
            key={action.id}
            onClick={() => router.push(action.href)}
            className="w-full flex items-center gap-3 p-2.5 rounded-xl hover:bg-gray-50 transition-colors group text-left"
          >
            <div className={cn('w-8 h-8 rounded-lg flex items-center justify-center flex-shrink-0', action.iconBg)}>
              <action.icon className={cn('w-4 h-4', action.iconColor)} />
            </div>
            <div className="flex-1 min-w-0">
              <p className="text-sm font-medium text-gray-800 group-hover:text-blue-600 transition-colors">
                {action.label}
              </p>
              <p className="text-xs text-gray-400">{action.description}</p>
            </div>
          </button>
        ))}
      </CardContent>
    </Card>
  );
}
