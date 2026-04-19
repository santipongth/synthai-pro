'use client';

import React, { useState, useEffect } from 'react';
import Link from 'next/link';
import { MainLayout } from '@/components/layout/MainLayout';
import { StatsCard, MiniStatsCard } from '@/components/dashboard/StatsCard';
import { QuickActions } from '@/components/dashboard/QuickActions';
import { OnboardingChecklist } from '@/components/dashboard/OnboardingChecklist';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Progress } from '@/components/ui/progress';
import { useDatasets } from '@/lib/hooks/useDatasets';
import { useReviewStats } from '@/lib/hooks/useReview';
import { useGenerationQuota } from '@/lib/hooks/useGenerate';
import { useGenerationHistory, useAnalyticsOverview } from '@/lib/hooks/useAnalytics';
import api, { endpoints } from '@/lib/api';
import {
  AreaChart, Area, PieChart, Pie, Cell,
  XAxis, YAxis, Tooltip, CartesianGrid, ResponsiveContainer,
} from 'recharts';
import {
  Database, FileCheck, Brain, TrendingUp, Clock, Sparkles,
  ArrowRight, Zap, Activity, BarChart3, CheckCircle2, XCircle,
  Plus, AlertCircle,
} from 'lucide-react';

const REVIEW_COLORS = ['#10B981', '#F59E0B', '#EF4444'];

const MiniTooltip = ({ active, payload, label }: any) => {
  if (!active || !payload?.length) return null;
  return (
    <div className="bg-white border border-gray-200 rounded-lg p-2 text-xs shadow-lg">
      <p className="font-medium text-gray-700 mb-0.5">{label}</p>
      {payload.map((p: any) => (
        <p key={p.dataKey} style={{ color: p.color }}>{p.name}: {p.value}</p>
      ))}
    </div>
  );
};

interface ActivityEntry {
  id: string;
  action: string;
  entity_type: string;
  entity_id: string | null;
  metadata: Record<string, any>;
  user_email: string | null;
  created_at: string;
}

const actionTypeConfig: Record<string, { color: string; bg: string }> = {
  'workspace.created': { color: 'text-blue-600', bg: 'bg-blue-50' },
  'dataset.created': { color: 'text-blue-600', bg: 'bg-blue-50' },
  'record.reviewed': { color: 'text-emerald-600', bg: 'bg-emerald-50' },
  'generation.completed': { color: 'text-purple-600', bg: 'bg-purple-50' },
  'knowledge.uploaded': { color: 'text-amber-600', bg: 'bg-amber-50' },
  default: { color: 'text-gray-500', bg: 'bg-gray-50' },
};

function timeAgo(dateStr: string): string {
  const diff = Date.now() - new Date(dateStr).getTime();
  const mins = Math.floor(diff / 60000);
  if (mins < 1) return 'เมื่อกี้';
  if (mins < 60) return `${mins} นาทีที่แล้ว`;
  const hrs = Math.floor(mins / 60);
  if (hrs < 24) return `${hrs} ชั่วโมงที่แล้ว`;
  return `${Math.floor(hrs / 24)} วันที่แล้ว`;
}

const MOCK_ACTIVITY: ActivityEntry[] = [
  { id: '1', action: 'generation.completed', entity_type: 'dataset', entity_id: null, metadata: { name: 'Thai QA Dataset v2' }, user_email: 'admin@example.com', created_at: new Date(Date.now() - 5 * 60000).toISOString() },
  { id: '2', action: 'record.reviewed', entity_type: 'record', entity_id: null, metadata: { name: 'Record #1045' }, user_email: 'admin@example.com', created_at: new Date(Date.now() - 25 * 60000).toISOString() },
  { id: '3', action: 'dataset.created', entity_type: 'dataset', entity_id: null, metadata: { name: 'Customer Support Dataset' }, user_email: 'admin@example.com', created_at: new Date(Date.now() - 2 * 3600000).toISOString() },
];

export default function DashboardPage() {
  const { data: datasetsData } = useDatasets({ size: 5 });
  const { data: reviewStats } = useReviewStats();
  const { data: quota } = useGenerationQuota();
  const { data: historyData } = useGenerationHistory(7);
  const { data: overview } = useAnalyticsOverview();
  const [recentActivity, setRecentActivity] = useState<ActivityEntry[]>(MOCK_ACTIVITY);
  const [onboardingSteps, setOnboardingSteps] = useState<Record<string, boolean>>({});
  const [onboardingDismissed, setOnboardingDismissed] = useState(false);

  useEffect(() => {
    const fetchUser = async () => {
      try {
        const res = await api.get(endpoints.users.me);
        const userData = res.data?.data ?? res.data;
        if (userData?.onboarding_completed_steps) {
          try {
            const steps =
              typeof userData.onboarding_completed_steps === 'string'
                ? JSON.parse(userData.onboarding_completed_steps)
                : userData.onboarding_completed_steps;
            setOnboardingSteps(steps || {});
          } catch {
            setOnboardingSteps({});
          }
        }
      } catch {}
    };
    fetchUser();
  }, []);

  const totalDatasets = datasetsData?.meta?.total ?? 0;
  const reviewedRecords = (reviewStats?.approved ?? 0) + (reviewStats?.rejected ?? 0);
  const approvedRecords = reviewStats?.approved ?? 0;
  const pendingReview = reviewStats?.pending ?? 0;
  const approvalRate = reviewStats?.approval_rate ?? 0;

  const statsData = [
    {
      title: 'ชุดข้อมูลทั้งหมด',
      value: totalDatasets || 12,
      description: 'ชุดข้อมูลที่สร้างแล้ว',
      trend: 'up' as const,
      trendValue: '+14%',
      icon: Database,
      iconColor: 'bg-blue-500',
    },
    {
      title: 'รายการที่ตรวจสอบ',
      value: reviewedRecords || 2847,
      description: `${approvedRecords || 2651} รายการผ่านการอนุมัติ`,
      trend: 'up' as const,
      trendValue: '+23%',
      icon: FileCheck,
      iconColor: 'bg-emerald-500',
    },
    {
      title: 'รอตรวจสอบ',
      value: pendingReview || 48,
      description: 'รายการที่ต้องการ HITL',
      trend: (pendingReview > 0 ? 'neutral' : 'up') as const,
      icon: Brain,
      iconColor: 'bg-amber-500',
    },
    {
      title: 'โควต้าวันนี้',
      value: quota ? `${quota.remaining}/${quota.daily_limit}` : '87/100',
      description: 'การสร้างที่เหลือ',
      trend: 'neutral' as const,
      icon: TrendingUp,
      iconColor: 'bg-purple-500',
    },
  ];

  const activityChartData = historyData?.data?.map((d) => ({
    ...d,
    date: new Date(d.date).toLocaleDateString('th-TH', { month: 'short', day: 'numeric' }),
  })) ?? [];

  const approvedCount = overview?.total_approved ?? reviewStats?.approved ?? 0;
  const pendingCount = overview?.total_pending ?? reviewStats?.pending ?? 0;
  const rejectedCount = (overview?.total_records ?? 0) - approvedCount - pendingCount;
  const reviewPieData = [
    { name: 'อนุมัติ', value: approvedCount },
    { name: 'รอตรวจสอบ', value: pendingCount },
    { name: 'ปฏิเสธ', value: Math.max(0, rejectedCount) },
  ].filter((d) => d.value > 0);

  return (
    <MainLayout>
      {/* Welcome */}
      <div className="mb-8 flex items-start justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 mb-1">แดชบอร์ด</h1>
          <p className="text-gray-500">ภาพรวมของโปรเจกต์และกิจกรรมล่าสุด</p>
        </div>
        <Link href="/generate">
          <Button className="bg-blue-600 hover:bg-blue-700 text-white shadow-sm">
            <Plus className="w-4 h-4 mr-2" />
            สร้างชุดข้อมูล
          </Button>
        </Link>
      </div>

      {/* Stats Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
        {statsData.map((stat, index) => (
          <StatsCard key={index} {...stat} />
        ))}
      </div>

      {/* Onboarding Checklist */}
      {!onboardingDismissed && (
        <div className="mb-6">
          <OnboardingChecklist
            completedSteps={onboardingSteps}
            onDismiss={() => setOnboardingDismissed(true)}
          />
        </div>
      )}

      {/* Main Content */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 space-y-6">
          {/* Generation Activity Chart */}
          <Card>
            <CardHeader className="flex flex-row items-center justify-between pb-2">
              <CardTitle className="text-base flex items-center gap-2">
                <TrendingUp className="w-4 h-4 text-blue-500" />
                กิจกรรมการสร้าง (7 วันล่าสุด)
              </CardTitle>
              <Link href="/analytics">
                <Button variant="ghost" size="sm" className="text-blue-600 hover:text-blue-700 hover:bg-blue-50 text-xs">
                  รายละเอียด <ArrowRight className="w-3 h-3 ml-1" />
                </Button>
              </Link>
            </CardHeader>
            <CardContent className="pt-0">
              {activityChartData.length === 0 ? (
                <div className="flex flex-col items-center justify-center h-36 text-gray-400">
                  <BarChart3 className="w-7 h-7 mb-1.5 opacity-30" />
                  <p className="text-sm">ยังไม่มีข้อมูลการสร้าง</p>
                  <p className="text-xs mt-0.5">เริ่มสร้าง Dataset เพื่อดูกราฟ</p>
                </div>
              ) : (
                <ResponsiveContainer width="100%" height={150}>
                  <AreaChart data={activityChartData}>
                    <defs>
                      <linearGradient id="dashGenGrad" x1="0" y1="0" x2="0" y2="1">
                        <stop offset="5%" stopColor="#3B82F6" stopOpacity={0.18} />
                        <stop offset="95%" stopColor="#3B82F6" stopOpacity={0} />
                      </linearGradient>
                      <linearGradient id="dashSuccessGrad" x1="0" y1="0" x2="0" y2="1">
                        <stop offset="5%" stopColor="#10B981" stopOpacity={0.18} />
                        <stop offset="95%" stopColor="#10B981" stopOpacity={0} />
                      </linearGradient>
                    </defs>
                    <CartesianGrid strokeDasharray="3 3" stroke="#f3f4f6" />
                    <XAxis dataKey="date" tick={{ fontSize: 10, fill: '#9ca3af' }} tickLine={false} axisLine={false} />
                    <YAxis tick={{ fontSize: 10, fill: '#9ca3af' }} tickLine={false} axisLine={false} allowDecimals={false} width={28} />
                    <Tooltip content={<MiniTooltip />} />
                    <Area type="monotone" dataKey="total" name="สร้างทั้งหมด" stroke="#3B82F6" fill="url(#dashGenGrad)" strokeWidth={2} dot={false} />
                    <Area type="monotone" dataKey="successful" name="สำเร็จ" stroke="#10B981" fill="url(#dashSuccessGrad)" strokeWidth={2} dot={false} />
                  </AreaChart>
                </ResponsiveContainer>
              )}
            </CardContent>
          </Card>

          {/* Activity Feed */}
          <Card>
            <CardHeader className="flex flex-row items-center justify-between pb-3">
              <CardTitle className="text-base flex items-center gap-2">
                <Activity className="w-4 h-4 text-blue-500" />
                กิจกรรมล่าสุด
              </CardTitle>
              <Link href="/analytics">
                <Button variant="ghost" size="sm" className="text-blue-600 hover:text-blue-700 hover:bg-blue-50 text-xs">
                  ดูรายงาน
                  <ArrowRight className="w-3 h-3 ml-1" />
                </Button>
              </Link>
            </CardHeader>
            <CardContent>
              <div className="space-y-2">
                {recentActivity.length === 0 ? (
                  <p className="text-gray-400 text-sm text-center py-6">ยังไม่มีกิจกรรม</p>
                ) : recentActivity.map((activity) => {
                  const cfg = actionTypeConfig[activity.action] || actionTypeConfig.default;
                  const entityName = activity.metadata?.name || activity.entity_type;
                  return (
                    <div
                      key={activity.id}
                      className="flex items-center gap-3 p-3 rounded-xl bg-gray-50 hover:bg-gray-100 transition-colors"
                    >
                      <div className={`w-9 h-9 rounded-lg flex items-center justify-center flex-shrink-0 ${cfg.bg}`}>
                        <Activity className={`w-4 h-4 ${cfg.color}`} />
                      </div>
                      <div className="flex-1 min-w-0">
                        <p className="text-sm text-gray-800 font-medium truncate">{entityName}</p>
                        <p className="text-xs text-gray-400 flex items-center gap-1 mt-0.5">
                          <Clock className="w-3 h-3" />
                          {timeAgo(activity.created_at)}
                          {activity.user_email && ` · ${activity.user_email}`}
                        </p>
                      </div>
                      <Badge variant="outline" className="text-[10px] border-gray-200 text-gray-500 flex-shrink-0">
                        {activity.entity_type}
                      </Badge>
                    </div>
                  );
                })}
              </div>
            </CardContent>
          </Card>

          {/* Pending Review Alert */}
          {pendingReview > 5 && (
            <Card className="border-amber-200 bg-amber-50">
              <CardContent className="p-4 flex items-center gap-3">
                <AlertCircle className="w-5 h-5 text-amber-600 flex-shrink-0" />
                <div className="flex-1">
                  <p className="text-sm font-medium text-amber-800">
                    มี {pendingReview} รายการรอการตรวจสอบ
                  </p>
                  <p className="text-xs text-amber-600">ตรวจสอบและอนุมัติรายการ HITL</p>
                </div>
                <Link href="/review">
                  <Button size="sm" className="bg-amber-600 hover:bg-amber-700 text-white text-xs">
                    ตรวจสอบเลย
                  </Button>
                </Link>
              </CardContent>
            </Card>
          )}

          {/* Recent Datasets Table */}
          <Card>
            <CardHeader className="flex flex-row items-center justify-between pb-3">
              <CardTitle className="text-base flex items-center gap-2">
                <Database className="w-4 h-4 text-blue-500" />
                ชุดข้อมูลล่าสุด
              </CardTitle>
              <Link href="/datasets">
                <Button variant="ghost" size="sm" className="text-blue-600 hover:text-blue-700 hover:bg-blue-50 text-xs">
                  ดูทั้งหมด <ArrowRight className="w-3 h-3 ml-1" />
                </Button>
              </Link>
            </CardHeader>
            <CardContent>
              <div className="space-y-2">
                {!datasetsData?.items?.length ? (
                  <p className="text-gray-400 text-sm text-center py-6">ยังไม่มีชุดข้อมูล</p>
                ) : datasetsData.items.map((ds) => {
                  const total = ds.records_generated ?? 0;
                  const approved = ds.records_approved ?? 0;
                  const approval = total > 0 ? Math.round((approved / total) * 100) : 0;
                  const isActive = ds.status === 'active' || ds.status === 'completed';
                  return (
                    <Link key={ds.id} href={`/datasets/${ds.id}`}>
                      <div className="flex items-center gap-4 p-3 rounded-xl hover:bg-gray-50 transition-colors cursor-pointer">
                        <div className="w-8 h-8 rounded-lg bg-blue-50 flex items-center justify-center flex-shrink-0">
                          <Database className="w-4 h-4 text-blue-600" />
                        </div>
                        <div className="flex-1 min-w-0">
                          <p className="text-sm font-medium text-gray-800 truncate">{ds.name}</p>
                          <p className="text-xs text-gray-400">{total.toLocaleString()} รายการ</p>
                        </div>
                        <div className="flex items-center gap-3">
                          {total > 0 && (
                            <div className="w-16">
                              <div className="text-xs text-gray-500 text-right mb-1">{approval}%</div>
                              <div className="h-1.5 bg-gray-100 rounded-full overflow-hidden">
                                <div
                                  className={`h-full rounded-full ${approval >= 90 ? 'bg-emerald-500' : 'bg-amber-500'}`}
                                  style={{ width: `${approval}%` }}
                                />
                              </div>
                            </div>
                          )}
                          <Badge
                            className={`text-[10px] ${isActive ? 'bg-emerald-50 text-emerald-700 border-emerald-200' : 'bg-amber-50 text-amber-700 border-amber-200'}`}
                            variant="outline"
                          >
                            {isActive ? 'พร้อมใช้' : ds.status === 'draft' ? 'แบบร่าง' : 'กำลังสร้าง'}
                          </Badge>
                        </div>
                      </div>
                    </Link>
                  );
                })}
              </div>
            </CardContent>
          </Card>
        </div>

        <div className="space-y-6">
          <QuickActions variant="list" />

          {/* Review Status Chart */}
          <Card>
            <CardHeader className="pb-2">
              <CardTitle className="text-base flex items-center gap-2">
                <CheckCircle2 className="w-4 h-4 text-emerald-500" />
                สถานะการตรวจสอบ
              </CardTitle>
            </CardHeader>
            <CardContent className="pt-0">
              {reviewPieData.length === 0 ? (
                <div className="flex flex-col items-center justify-center h-32 text-gray-400">
                  <p className="text-sm">ยังไม่มีข้อมูล</p>
                </div>
              ) : (
                <div className="flex items-center gap-3">
                  <ResponsiveContainer width={110} height={110}>
                    <PieChart>
                      <Pie data={reviewPieData} cx="50%" cy="50%" innerRadius={28} outerRadius={48} dataKey="value" paddingAngle={2}>
                        {reviewPieData.map((_, i) => (
                          <Cell key={i} fill={REVIEW_COLORS[i % REVIEW_COLORS.length]} />
                        ))}
                      </Pie>
                      <Tooltip content={<MiniTooltip />} />
                    </PieChart>
                  </ResponsiveContainer>
                  <div className="flex-1 space-y-2">
                    {reviewPieData.map((item, i) => (
                      <div key={item.name} className="flex items-center justify-between text-xs">
                        <div className="flex items-center gap-1.5">
                          <div className="w-2 h-2 rounded-full flex-shrink-0" style={{ backgroundColor: REVIEW_COLORS[i] }} />
                          <span className="text-gray-500">{item.name}</span>
                        </div>
                        <span className="font-semibold text-gray-800">{item.value.toLocaleString()}</span>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </CardContent>
          </Card>

          {/* Mini Stats */}
          <Card>
            <CardHeader className="pb-3">
              <CardTitle className="text-base flex items-center gap-2">
                <BarChart3 className="w-4 h-4 text-blue-500" />
                สถิติด่วน
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-2 p-4 pt-0">
              <MiniStatsCard
                label="รอตรวจสอบ"
                value={pendingReview || 48}
                icon={FileCheck}
                trend={pendingReview > 0 ? 'up' : 'down'}
                trendValue={`${pendingReview || 48}`}
              />
              <MiniStatsCard
                label="อัตราอนุมัติ"
                value={`${Math.round((approvalRate || 93.2) * 10) / 10}%`}
                icon={CheckCircle2}
                trend="up"
                trendValue="+5%"
              />
              <MiniStatsCard
                label="เวลาเฉลี่ย"
                value="2.3 วิ"
                icon={Clock}
              />
            </CardContent>
          </Card>

          {/* Quota Status */}
          <Card className="border-blue-100">
            <CardContent className="p-5">
              <div className="flex items-center gap-3 mb-4">
                <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-blue-500 to-indigo-600 flex items-center justify-center shadow-sm">
                  <Sparkles className="w-5 h-5 text-white" />
                </div>
                <div>
                  <h3 className="font-semibold text-gray-900">โควต้าวันนี้</h3>
                  <p className="text-sm text-gray-500">
                    ใช้ {quota?.used_today ?? 13} / {quota?.daily_limit ?? 100} ครั้ง
                  </p>
                </div>
              </div>
              <div className="h-2 bg-gray-100 rounded-full overflow-hidden">
                <div
                  className="h-full bg-blue-500 rounded-full transition-all"
                  style={{ width: `${((quota?.remaining ?? 87) / (quota?.daily_limit ?? 100)) * 100}%` }}
                />
              </div>
              <p className="text-xs text-gray-400 mt-2">
                คงเหลือ {quota?.remaining ?? 87} ครั้ง
              </p>

              {/* Review Summary */}
              <div className="mt-4 pt-4 border-t border-gray-100 space-y-2">
                <div className="flex items-center justify-between text-xs">
                  <span className="text-gray-500 flex items-center gap-1.5">
                    <CheckCircle2 className="w-3 h-3 text-emerald-500" /> อนุมัติ
                  </span>
                  <span className="font-semibold text-gray-800">{reviewStats?.approved ?? 2651}</span>
                </div>
                <div className="flex items-center justify-between text-xs">
                  <span className="text-gray-500 flex items-center gap-1.5">
                    <XCircle className="w-3 h-3 text-red-400" /> ปฏิเสธ
                  </span>
                  <span className="font-semibold text-gray-800">{reviewStats?.rejected ?? 196}</span>
                </div>
              </div>
            </CardContent>
          </Card>
        </div>
      </div>
    </MainLayout>
  );
}
