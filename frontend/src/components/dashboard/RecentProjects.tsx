'use client';

import React from 'react';
import { useRouter } from 'next/navigation';
import { cn } from '@/lib/utils';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Progress } from '@/components/ui/progress';
import {
  FolderOpen,
  MoreHorizontal,
  Clock,
  CheckCircle2,
  AlertCircle,
  Loader2,
  ArrowRight,
} from 'lucide-react';
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu';

interface Project {
  id: string;
  name: string;
  description: string;
  status: 'generating' | 'reviewing' | 'completed' | 'failed';
  progress: number;
  recordsCount: number;
  lastUpdated: string;
  type: string;
}

const mockProjects: Project[] = [
  {
    id: '1',
    name: 'ชุดข้อมูลฝึกอบรม AI',
    description: 'ชุดข้อมูลสำหรับ fine-tune โมเดลภาษาไทย',
    status: 'generating',
    progress: 65,
    recordsCount: 6500,
    lastUpdated: '2 นาทีที่แล้ว',
    type: 'Fine-tune',
  },
  {
    id: '2',
    name: 'ชุดข้อมูลคำถาม-คำตอบ',
    description: 'Q&A dataset สำหรับการสนทนา',
    status: 'reviewing',
    progress: 80,
    recordsCount: 2400,
    lastUpdated: '1 ชั่วโมงที่แล้ว',
    type: 'Q&A',
  },
  {
    id: '3',
    name: 'ชุดข้อมูลวิเคราะห์ความรู้สึก',
    description: 'Sentiment analysis ภาษาไทย',
    status: 'completed',
    progress: 100,
    recordsCount: 10000,
    lastUpdated: '2 วันที่แล้ว',
    type: 'Classification',
  },
  {
    id: '4',
    name: 'ชุดข้อมูลสรุปเอกสาร',
    description: 'Document summarization dataset',
    status: 'failed',
    progress: 30,
    recordsCount: 0,
    lastUpdated: '3 วันที่แล้ว',
    type: 'Summarization',
  },
];

const statusConfig = {
  generating: {
    label: 'กำลังสร้าง',
    color: 'info' as const,
    icon: Loader2,
    iconClass: 'animate-spin',
  },
  reviewing: {
    label: 'รอตรวจสอบ',
    color: 'warning' as const,
    icon: AlertCircle,
    iconClass: '',
  },
  completed: {
    label: 'เสร็จสมบูรณ์',
    color: 'success' as const,
    icon: CheckCircle2,
    iconClass: '',
  },
  failed: {
    label: 'ล้มเหลว',
    color: 'destructive' as const,
    icon: AlertCircle,
    iconClass: '',
  },
};

interface RecentProjectsProps {
  className?: string;
  projects?: Project[];
  limit?: number;
}

export function RecentProjects({
  className,
  projects = mockProjects,
  limit = 4,
}: RecentProjectsProps) {
  const router = useRouter();
  const displayProjects = projects.slice(0, limit);

  return (
    <Card className={cn('overflow-hidden', className)}>
      <CardHeader className="flex flex-row items-center justify-between pb-3">
        <CardTitle className="text-lg flex items-center gap-2">
          <FolderOpen className="w-5 h-5 text-blue-500" />
          โปรเจกต์ล่าสุด
        </CardTitle>
        <Button
          variant="ghost"
          size="sm"
          className="text-blue-600 hover:text-blue-700 hover:bg-blue-50"
          onClick={() => router.push('/datasets')}
        >
          ดูทั้งหมด
          <ArrowRight className="w-4 h-4 ml-1" />
        </Button>
      </CardHeader>
      <CardContent className="space-y-3">
        {displayProjects.map((project) => {
          const status = statusConfig[project.status];
          const StatusIcon = status.icon;

          return (
            <div
              key={project.id}
              className="group p-4 rounded-xl bg-gray-50 border border-gray-100 hover:border-blue-200 hover:bg-blue-50/30 transition-all cursor-pointer"
              onClick={() => router.push(`/datasets/${project.id}`)}
            >
              <div className="flex items-start justify-between gap-4">
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2 mb-1">
                    <h4 className="font-medium text-gray-900 group-hover:text-blue-700 transition-colors truncate">
                      {project.name}
                    </h4>
                    <Badge variant={status.color} className="text-[10px] flex-shrink-0">
                      <StatusIcon className={cn('w-3 h-3 mr-1', status.iconClass)} />
                      {status.label}
                    </Badge>
                  </div>
                  <p className="text-sm text-gray-500 truncate mb-2">
                    {project.description}
                  </p>
                  <div className="flex items-center gap-4 text-xs text-gray-400">
                    <span className="flex items-center gap-1">
                      <Clock className="w-3 h-3" />
                      {project.lastUpdated}
                    </span>
                    <span>{project.recordsCount.toLocaleString()} รายการ</span>
                    <span className="px-2 py-0.5 rounded-full bg-white border border-gray-200 text-gray-500">
                      {project.type}
                    </span>
                  </div>
                </div>
                <DropdownMenu>
                  <DropdownMenuTrigger asChild>
                    <Button
                      variant="ghost"
                      size="icon"
                      className="opacity-0 group-hover:opacity-100 transition-opacity text-gray-400 hover:text-gray-700"
                      onClick={(e) => e.stopPropagation()}
                    >
                      <MoreHorizontal className="w-4 h-4" />
                    </Button>
                  </DropdownMenuTrigger>
                  <DropdownMenuContent align="end" className="bg-white border-gray-200">
                    <DropdownMenuItem className="text-gray-700">
                      ดูรายละเอียด
                    </DropdownMenuItem>
                    <DropdownMenuItem className="text-gray-700">
                      แก้ไข
                    </DropdownMenuItem>
                    <DropdownMenuItem className="text-red-600">
                      ลบ
                    </DropdownMenuItem>
                  </DropdownMenuContent>
                </DropdownMenu>
              </div>
              {project.status === 'generating' && (
                <div className="mt-3">
                  <Progress
                    value={project.progress}
                    size="sm"
                    showValue
                    label="ความคืบหน้า"
                  />
                </div>
              )}
            </div>
          );
        })}
      </CardContent>
    </Card>
  );
}
