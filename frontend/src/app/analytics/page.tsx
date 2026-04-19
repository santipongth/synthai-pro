'use client';

import React, { useState } from 'react';
import { MainLayout } from '@/components/layout/MainLayout';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import {
  useAnalyticsOverview,
  useGenerationHistory,
  useQualityDistribution,
  useQuotaStatus,
} from '@/lib/hooks/useAnalytics';
import {
  AreaChart, Area, BarChart, Bar, PieChart, Pie, Cell,
  XAxis, YAxis, CartesianGrid, Tooltip,
  Legend, ResponsiveContainer,
} from 'recharts';
import {
  TrendingUp, Database, Zap, CheckCircle2,
  Loader2, BarChart3, RefreshCw, Activity,
} from 'lucide-react';

const TIME_RANGES = [
  { label: '7 วัน', days: 7 },
  { label: '30 วัน', days: 30 },
  { label: '90 วัน', days: 90 },
];

const QUALITY_COLORS = ['#3B82F6', '#6366F1', '#10B981', '#F59E0B', '#EF4444'];

const CustomTooltip = ({ active, payload, label }: any) => {
  if (!active || !payload?.length) return null;
  return (
    <div className="bg-white border border-gray-200 rounded-xl p-3 text-xs shadow-lg">
      <p className="font-semibold text-gray-800 mb-1">{label}</p>
      {payload.map((p: any) => (
        <p key={p.dataKey} style={{ color: p.color }}>
          {p.name}: {p.value?.toLocaleString()}
        </p>
      ))}
    </div>
  );
};

export default function AnalyticsPage() {
  const [selectedDays, setSelectedDays] = useState(7);

  const { data: overview, isLoading: overviewLoading, refetch: refetchOverview } = useAnalyticsOverview();
  const { data: historyData, isLoading: historyLoading } = useGenerationHistory(selectedDays);
  const { data: qualityData } = useQualityDistribution();
  const { data: quota } = useQuotaStatus();

  const chartData = historyData?.data?.map((d) => ({
    ...d,
    date: new Date(d.date).toLocaleDateString('th-TH', { month: 'short', day: 'numeric' }),
  })) ?? [];

  const qualityDist = qualityData?.distribution?.map((b) => ({
    name: b.label,
    value: b.count,
  })) ?? [];

  return (
    <MainLayout title="วิเคราะห์" subtitle="ภาพรวมประสิทธิภาพและสถิติการใช้งานจริง">
      {/* Header Row */}
      <div className="flex items-center justify-between mb-6">
        <div className="flex gap-2">
          {TIME_RANGES.map(({ label, days }) => (
            <Button
              key={days}
              variant={selectedDays === days ? 'default' : 'outline'}
              size="sm"
              onClick={() => setSelectedDays(days)}
              className={selectedDays === days ? 'bg-blue-600 hover:bg-blue-700' : ''}
            >
              {label}
            </Button>
          ))}
        </div>
        <Button
          variant="outline"
          size="sm"
          onClick={() => refetchOverview()}
          className="gap-1.5"
        >
          <RefreshCw className="w-3.5 h-3.5" />
          รีเฟรช
        </Button>
      </div>

      {/* Summary Stats from real API */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
        {overviewLoading ? (
          Array.from({ length: 4 }).map((_, i) => (
            <Card key={i}><CardContent className="p-5"><div className="h-16 animate-pulse bg-gray-100 rounded-xl" /></CardContent></Card>
          ))
        ) : (
          <>
            <Card>
              <CardContent className="p-5">
                <div className="flex items-center gap-3 mb-3">
                  <div className="w-9 h-9 rounded-xl bg-blue-50 flex items-center justify-center">
                    <Zap className="w-4 h-4 text-blue-600" />
                  </div>
                  <span className="text-sm text-gray-500">การสร้างทั้งหมด</span>
                </div>
                <p className="text-2xl font-bold text-gray-900">{(overview?.total_generations ?? 0).toLocaleString()}</p>
                <p className="text-xs text-gray-400 mt-1">อัตราสำเร็จ {overview?.success_rate ?? 0}%</p>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="p-5">
                <div className="flex items-center gap-3 mb-3">
                  <div className="w-9 h-9 rounded-xl bg-purple-50 flex items-center justify-center">
                    <Database className="w-4 h-4 text-purple-600" />
                  </div>
                  <span className="text-sm text-gray-500">Dataset ทั้งหมด</span>
                </div>
                <p className="text-2xl font-bold text-gray-900">{overview?.total_datasets ?? 0}</p>
                <p className="text-xs text-gray-400 mt-1">{overview?.total_records ?? 0} records รวม</p>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="p-5">
                <div className="flex items-center gap-3 mb-3">
                  <div className="w-9 h-9 rounded-xl bg-emerald-50 flex items-center justify-center">
                    <CheckCircle2 className="w-4 h-4 text-emerald-600" />
                  </div>
                  <span className="text-sm text-gray-500">อนุมัติแล้ว</span>
                </div>
                <p className="text-2xl font-bold text-gray-900">{overview?.total_approved ?? 0}</p>
                <p className="text-xs text-gray-400 mt-1">อัตราอนุมัติ {overview?.approval_rate ?? 0}%</p>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="p-5">
                <div className="flex items-center gap-3 mb-3">
                  <div className="w-9 h-9 rounded-xl bg-amber-50 flex items-center justify-center">
                    <Activity className="w-4 h-4 text-amber-600" />
                  </div>
                  <span className="text-sm text-gray-500">คุณภาพเฉลี่ย</span>
                </div>
                <p className="text-2xl font-bold text-gray-900">{overview?.avg_quality_score ?? 0}%</p>
                <p className="text-xs text-gray-400 mt-1">รอตรวจสอบ {overview?.total_pending ?? 0} รายการ</p>
              </CardContent>
            </Card>
          </>
        )}
      </div>

      {/* Quota Bar */}
      {quota && (
        <Card className="mb-6">
          <CardContent className="p-4">
            <div className="flex items-center justify-between text-sm mb-2">
              <span className="text-gray-600 font-medium">โควต้าวันนี้</span>
              <span className="text-gray-800 font-semibold">
                {quota.daily_used ?? 0} / {quota.daily_limit ?? 100} ครั้ง
              </span>
            </div>
            <div className="h-2 bg-gray-100 rounded-full overflow-hidden">
              <div
                className="h-full bg-blue-500 rounded-full transition-all"
                style={{ width: `${Math.min(100, ((quota.daily_used ?? 0) / (quota.daily_limit ?? 100)) * 100)}%` }}
              />
            </div>
            <p className="text-xs text-gray-400 mt-1">เหลือ {quota.daily_remaining ?? quota.daily_limit ?? 100} ครั้ง</p>
          </CardContent>
        </Card>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-6">
        {/* Generation Volume - Real Data */}
        <Card className="lg:col-span-2">
          <CardHeader className="pb-3">
            <CardTitle className="text-base flex items-center gap-2">
              <TrendingUp className="w-4 h-4 text-blue-500" />
              ปริมาณการสร้างข้อมูล ({selectedDays} วันล่าสุด)
              {historyLoading && <Loader2 className="w-3.5 h-3.5 animate-spin text-gray-400" />}
            </CardTitle>
          </CardHeader>
          <CardContent>
            {chartData.length === 0 && !historyLoading ? (
              <div className="flex flex-col items-center justify-center h-52 text-gray-400">
                <BarChart3 className="w-8 h-8 mb-2 opacity-40" />
                <p className="text-sm">ยังไม่มีข้อมูลการสร้างในช่วงนี้</p>
                <p className="text-xs mt-1">เริ่มสร้างข้อมูลเพื่อดูกราฟ</p>
              </div>
            ) : (
              <ResponsiveContainer width="100%" height={220}>
                <AreaChart data={chartData}>
                  <defs>
                    <linearGradient id="genGradient" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#3B82F6" stopOpacity={0.2} />
                      <stop offset="95%" stopColor="#3B82F6" stopOpacity={0} />
                    </linearGradient>
                    <linearGradient id="successGradient" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#10B981" stopOpacity={0.2} />
                      <stop offset="95%" stopColor="#10B981" stopOpacity={0} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
                  <XAxis dataKey="date" tick={{ fontSize: 10, fill: '#9ca3af' }} />
                  <YAxis tick={{ fontSize: 10, fill: '#9ca3af' }} allowDecimals={false} />
                  <Tooltip content={<CustomTooltip />} />
                  <Legend wrapperStyle={{ fontSize: 11 }} />
                  <Area type="monotone" dataKey="total" name="สร้างทั้งหมด" stroke="#3B82F6" fill="url(#genGradient)" strokeWidth={2} />
                  <Area type="monotone" dataKey="successful" name="สำเร็จ" stroke="#10B981" fill="url(#successGradient)" strokeWidth={2} />
                </AreaChart>
              </ResponsiveContainer>
            )}
          </CardContent>
        </Card>

        {/* Quality Distribution - Real Data */}
        <Card>
          <CardHeader className="pb-3">
            <CardTitle className="text-base flex items-center gap-2">
              <CheckCircle2 className="w-4 h-4 text-emerald-500" />
              การกระจายคะแนนคุณภาพ
            </CardTitle>
          </CardHeader>
          <CardContent>
            {qualityDist.length === 0 ? (
              <div className="flex flex-col items-center justify-center h-40 text-gray-400">
                <p className="text-sm">ยังไม่มีข้อมูลคะแนนคุณภาพ</p>
              </div>
            ) : (
              <div className="flex items-center gap-4">
                <ResponsiveContainer width="50%" height={160}>
                  <PieChart>
                    <Pie data={qualityDist} cx="50%" cy="50%" innerRadius={40} outerRadius={65} dataKey="value" paddingAngle={3}>
                      {qualityDist.map((_, i) => (
                        <Cell key={i} fill={QUALITY_COLORS[i % QUALITY_COLORS.length]} />
                      ))}
                    </Pie>
                    <Tooltip content={<CustomTooltip />} />
                  </PieChart>
                </ResponsiveContainer>
                <div className="flex-1 space-y-2">
                  {qualityDist.map((item, i) => (
                    <div key={item.name} className="flex items-center justify-between text-xs">
                      <div className="flex items-center gap-1.5">
                        <div className="w-2 h-2 rounded-full" style={{ backgroundColor: QUALITY_COLORS[i] }} />
                        <span className="text-gray-500 text-[10px]">{item.name}</span>
                      </div>
                      <span className="text-gray-800 font-semibold">{item.value}</span>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </CardContent>
        </Card>

        {/* Generation Success/Fail Bar Chart */}
        <Card>
          <CardHeader className="pb-3">
            <CardTitle className="text-base flex items-center gap-2">
              <BarChart3 className="w-4 h-4 text-indigo-500" />
              สำเร็จ vs ล้มเหลว
            </CardTitle>
          </CardHeader>
          <CardContent>
            {chartData.length === 0 ? (
              <div className="flex flex-col items-center justify-center h-44 text-gray-400">
                <p className="text-sm">ยังไม่มีข้อมูล</p>
              </div>
            ) : (
              <ResponsiveContainer width="100%" height={200}>
                <BarChart data={chartData.slice(-7)}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
                  <XAxis dataKey="date" tick={{ fontSize: 9, fill: '#9ca3af' }} />
                  <YAxis tick={{ fontSize: 10, fill: '#9ca3af' }} allowDecimals={false} />
                  <Tooltip content={<CustomTooltip />} />
                  <Legend wrapperStyle={{ fontSize: 11 }} />
                  <Bar dataKey="successful" name="สำเร็จ" fill="#10B981" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="failed" name="ล้มเหลว" fill="#EF4444" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            )}
          </CardContent>
        </Card>
      </div>

      {/* Quick Stats Summary */}
      <Card>
        <CardHeader className="pb-3">
          <CardTitle className="text-base">สรุปสถิติรวม</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            {[
              { label: 'Dataset', value: overview?.total_datasets ?? 0, color: 'text-blue-600', bg: 'bg-blue-50' },
              { label: 'Records', value: overview?.total_records ?? 0, color: 'text-indigo-600', bg: 'bg-indigo-50' },
              { label: 'อนุมัติ', value: overview?.total_approved ?? 0, color: 'text-emerald-600', bg: 'bg-emerald-50' },
              { label: 'รอตรวจสอบ', value: overview?.total_pending ?? 0, color: 'text-amber-600', bg: 'bg-amber-50' },
            ].map(({ label, value, color, bg }) => (
              <div key={label} className={`${bg} rounded-2xl p-4 text-center`}>
                <p className={`text-2xl font-bold ${color}`}>{value.toLocaleString()}</p>
                <p className="text-xs text-gray-500 mt-1">{label}</p>
              </div>
            ))}
          </div>
        </CardContent>
      </Card>
    </MainLayout>
  );
}
