'use client';

import React, { useState } from 'react';
import { useParams, useRouter } from 'next/navigation';
import { MainLayout } from '@/components/layout/MainLayout';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Progress } from '@/components/ui/progress';
import { useDataset } from '@/lib/hooks/useDatasets';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import api, { endpoints } from '@/lib/api';
import {
  Download, Trash2, Database, ArrowLeft, CheckCircle2,
  Clock, BarChart3, Eye, RotateCcw, Loader2, AlertCircle,
  Sparkles, CalendarDays, Scale, ScanSearch,
} from 'lucide-react';

export default function DatasetDetailPage() {
  const params = useParams();
  const router = useRouter();
  const queryClient = useQueryClient();
  const id = params.id as string;
  const [activeTab, setActiveTab] = useState('overview');
  const [augmentMethod, setAugmentMethod] = useState('paraphrase');
  const [augmentFactor, setAugmentFactor] = useState(2);
  const [scheduleDialog, setScheduleDialog] = useState(false);
  const [cronExpr, setCronExpr] = useState('0 9 * * 1');

  const { data: dataset, isLoading, isError } = useDataset(id);

  // Dedup report
  const { data: dedupData, isLoading: dedupLoading, refetch: runDedup } = useQuery({
    queryKey: ['dedup-report', id],
    queryFn: async () => {
      const res = await api.get(`/datasets/${id}/dedup-report`);
      return res.data?.data ?? res.data;
    },
    enabled: activeTab === 'dedup',
    staleTime: 60_000,
  });

  // Bias report
  const { data: biasData, isLoading: biasLoading } = useQuery({
    queryKey: ['bias-report', id],
    queryFn: async () => {
      const res = await api.get(`/datasets/${id}/bias-report`);
      return res.data?.data ?? res.data;
    },
    enabled: activeTab === 'fairness',
    staleTime: 120_000,
  });

  const deduplicateMutation = useMutation({
    mutationFn: async () => api.post(`/datasets/${id}/deduplicate`),
    onSuccess: () => { queryClient.invalidateQueries({ queryKey: ['dedup-report', id] }); },
  });

  const augmentMutation = useMutation({
    mutationFn: async () => api.post(`/datasets/${id}/augment`, { method: augmentMethod, factor: augmentFactor }),
    onSuccess: () => { queryClient.invalidateQueries({ queryKey: ['dataset', id] }); },
  });

  const biasTriggerMutation = useMutation({
    mutationFn: async () => api.post(`/datasets/${id}/bias-report`),
    onSuccess: () => { queryClient.invalidateQueries({ queryKey: ['bias-report', id] }); },
  });

  const scheduleJobMutation = useMutation({
    mutationFn: async () => api.post('/scheduled-jobs', {
      name: `Auto-generate ${id}`,
      dataset_id: id,
      cron_expression: cronExpr,
      record_count: 10,
    }),
    onSuccess: () => setScheduleDialog(false),
  });

  const { data: recordsData, isLoading: recordsLoading } = useQuery({
    queryKey: ['dataset-records', id],
    queryFn: async () => {
      const res = await api.get(endpoints.datasets.records(id));
      const inner = res.data?.data ?? res.data;
      return { items: inner?.items ?? [], meta: inner?.meta ?? {} };
    },
    enabled: !!id && activeTab === 'records',
    staleTime: 30_000,
  });

  const handleDownload = async () => {
    try {
      const res = await api.post(endpoints.export.start, {
        dataset_id: id,
        format: 'jsonl',
      });
      const inner = res.data?.data ?? res.data;
      if (inner?.download_url) {
        window.open(inner.download_url, '_blank');
      } else {
        alert('ไฟล์พร้อมดาวน์โหลดแล้ว กรุณาตรวจสอบที่หน้า Export');
      }
    } catch {
      alert('เกิดข้อผิดพลาดในการดาวน์โหลด');
    }
  };

  if (isLoading) {
    return (
      <MainLayout>
        <div className="flex items-center justify-center py-20">
          <Loader2 className="w-8 h-8 text-blue-500 animate-spin" />
        </div>
      </MainLayout>
    );
  }

  if (isError || !dataset) {
    return (
      <MainLayout>
        <div className="flex flex-col items-center justify-center py-20 text-center">
          <AlertCircle className="w-12 h-12 text-red-400 mb-4" />
          <h3 className="text-lg font-semibold text-gray-900 mb-2">ไม่พบ Dataset</h3>
          <p className="text-gray-500 mb-4">Dataset นี้อาจถูกลบหรือคุณไม่มีสิทธิ์เข้าถึง</p>
          <Button variant="outline" onClick={() => router.push('/datasets')}>
            <ArrowLeft className="w-4 h-4 mr-2" /> กลับไปรายการ
          </Button>
        </div>
      </MainLayout>
    );
  }

  const totalRecords = dataset.records_generated ?? 0;
  const approvedRecords = dataset.records_approved ?? 0;
  const rejectedRecords = dataset.records_rejected ?? 0;
  const pendingRecords = Math.max(0, totalRecords - approvedRecords - rejectedRecords);
  const approvalRate = totalRecords > 0 ? (approvedRecords / totalRecords) * 100 : 0;

  const statusColorMap: Record<string, string> = {
    draft: 'bg-gray-100 text-gray-600',
    active: 'bg-emerald-100 text-emerald-700',
    processing: 'bg-amber-100 text-amber-700',
    completed: 'bg-blue-100 text-blue-700',
    error: 'bg-red-100 text-red-600',
  };

  return (
    <MainLayout
      title={dataset.name}
      subtitle={dataset.description || 'ไม่มีคำอธิบาย'}
      actions={
        <>
          <Button variant="outline" size="sm" onClick={() => router.push('/datasets')}>
            <ArrowLeft className="w-4 h-4 mr-2" />
            กลับ
          </Button>
          <Button size="sm" className="bg-blue-600 hover:bg-blue-700 text-white" onClick={handleDownload}>
            <Download className="w-4 h-4 mr-2" />
            ดาวน์โหลด
          </Button>
        </>
      }
    >
      <Tabs value={activeTab} onValueChange={setActiveTab}>
        <TabsList className="mb-6 flex-wrap gap-1">
          <TabsTrigger value="overview">ภาพรวม</TabsTrigger>
          <TabsTrigger value="records">รายการ ({totalRecords.toLocaleString()})</TabsTrigger>
          <TabsTrigger value="dedup">
            <ScanSearch className="w-3.5 h-3.5 mr-1.5" />
            ซ้ำซ้อน
          </TabsTrigger>
          <TabsTrigger value="augment">
            <Sparkles className="w-3.5 h-3.5 mr-1.5" />
            เพิ่มข้อมูล
          </TabsTrigger>
          <TabsTrigger value="schedule">
            <CalendarDays className="w-3.5 h-3.5 mr-1.5" />
            ตั้งเวลา
          </TabsTrigger>
          <TabsTrigger value="fairness">
            <Scale className="w-3.5 h-3.5 mr-1.5" />
            ความยุติธรรม
          </TabsTrigger>
          <TabsTrigger value="config">การตั้งค่า</TabsTrigger>
        </TabsList>

        <TabsContent value="overview" className="space-y-6">
          {/* Stats Cards */}
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            <Card>
              <CardContent className="p-4">
                <p className="text-sm text-gray-500 mb-1">รายการทั้งหมด</p>
                <p className="text-2xl font-bold text-gray-900">{totalRecords.toLocaleString()}</p>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="p-4">
                <p className="text-sm text-gray-500 mb-1">อนุมัติแล้ว</p>
                <p className="text-2xl font-bold text-emerald-600">{approvedRecords.toLocaleString()}</p>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="p-4">
                <p className="text-sm text-gray-500 mb-1">รอตรวจสอบ</p>
                <p className="text-2xl font-bold text-amber-600">{pendingRecords.toLocaleString()}</p>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="p-4">
                <p className="text-sm text-gray-500 mb-1">ปฏิเสธ</p>
                <p className="text-2xl font-bold text-red-500">{rejectedRecords.toLocaleString()}</p>
              </CardContent>
            </Card>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            <div className="lg:col-span-2 space-y-6">
              {/* Info Card */}
              <Card>
                <CardHeader>
                  <CardTitle className="text-base">ข้อมูลทั่วไป</CardTitle>
                </CardHeader>
                <CardContent className="space-y-3">
                  <div className="grid grid-cols-2 gap-4">
                    <div>
                      <p className="text-xs text-gray-500">สถานะ</p>
                      <span className={`inline-block mt-1 text-xs font-semibold px-2.5 py-0.5 rounded-full ${statusColorMap[dataset.status] ?? 'bg-gray-100 text-gray-600'}`}>
                        {dataset.status}
                      </span>
                    </div>
                    <div>
                      <p className="text-xs text-gray-500">คุณภาพ</p>
                      <p className="text-sm font-medium text-gray-900 mt-1">{dataset.quality_level}</p>
                    </div>
                    <div>
                      <p className="text-xs text-gray-500">เป้าหมาย</p>
                      <p className="text-sm font-medium text-gray-900 mt-1">{dataset.target_record_count?.toLocaleString()} รายการ</p>
                    </div>
                    <div>
                      <p className="text-xs text-gray-500">สร้างเมื่อ</p>
                      <p className="text-sm font-medium text-gray-900 mt-1">
                        {dataset.created_at ? new Date(dataset.created_at).toLocaleDateString('th-TH') : '-'}
                      </p>
                    </div>
                  </div>
                </CardContent>
              </Card>

              {/* Quality Progress */}
              <Card>
                <CardHeader>
                  <CardTitle className="text-base">ความคืบหน้าการตรวจสอบ</CardTitle>
                </CardHeader>
                <CardContent>
                  <Progress value={approvalRate} showValue label="อัตราการอนุมัติ" variant="success" />
                  <div className="grid grid-cols-3 gap-4 mt-4">
                    <div className="text-center p-3 rounded-xl bg-emerald-50 border border-emerald-100">
                      <p className="text-2xl font-bold text-emerald-600">{approvedRecords.toLocaleString()}</p>
                      <p className="text-xs text-gray-500 mt-1">อนุมัติ</p>
                    </div>
                    <div className="text-center p-3 rounded-xl bg-amber-50 border border-amber-100">
                      <p className="text-2xl font-bold text-amber-600">{pendingRecords.toLocaleString()}</p>
                      <p className="text-xs text-gray-500 mt-1">รอตรวจสอบ</p>
                    </div>
                    <div className="text-center p-3 rounded-xl bg-red-50 border border-red-100">
                      <p className="text-2xl font-bold text-red-500">{rejectedRecords.toLocaleString()}</p>
                      <p className="text-xs text-gray-500 mt-1">ปฏิเสธ</p>
                    </div>
                  </div>
                </CardContent>
              </Card>
            </div>

            {/* Sidebar */}
            <div className="space-y-6">
              <Card>
                <CardHeader>
                  <CardTitle className="text-base">การดำเนินการ</CardTitle>
                </CardHeader>
                <CardContent className="space-y-2">
                  <Button className="w-full" variant="outline" onClick={() => router.push(`/review?dataset_id=${id}`)}>
                    <Eye className="w-4 h-4 mr-2" />
                    ตรวจสอบรายการ
                  </Button>
                  <Button className="w-full" variant="outline" onClick={() => router.push('/generate')}>
                    <RotateCcw className="w-4 h-4 mr-2" />
                    สร้างข้อมูลเพิ่ม
                  </Button>
                  <Button className="w-full" variant="outline" onClick={handleDownload}>
                    <Download className="w-4 h-4 mr-2" />
                    ดาวน์โหลด JSONL
                  </Button>
                </CardContent>
              </Card>
            </div>
          </div>
        </TabsContent>

        <TabsContent value="records">
          <Card>
            <CardHeader className="flex flex-row items-center justify-between">
              <CardTitle className="text-base flex items-center gap-2">
                <Database className="w-4 h-4 text-blue-500" />
                รายการที่สร้างแล้ว
              </CardTitle>
            </CardHeader>
            <CardContent>
              {recordsLoading ? (
                <div className="flex items-center justify-center py-12">
                  <Loader2 className="w-6 h-6 text-blue-500 animate-spin" />
                </div>
              ) : !recordsData?.items?.length ? (
                <div className="text-center py-12">
                  <Database className="w-12 h-12 text-gray-300 mx-auto mb-3" />
                  <p className="text-gray-500">ยังไม่มีรายการที่สร้าง</p>
                </div>
              ) : (
                <div className="space-y-3">
                  {recordsData.items.map((record: any, i: number) => (
                    <div key={record.id ?? i} className="p-4 rounded-xl border border-gray-200 bg-gray-50 space-y-2">
                      <div className="flex items-center justify-between">
                        <span className={`text-xs font-semibold px-2 py-0.5 rounded-full ${
                          record.review_status === 'approved' ? 'bg-emerald-100 text-emerald-700'
                          : record.review_status === 'rejected' ? 'bg-red-100 text-red-600'
                          : 'bg-amber-100 text-amber-700'
                        }`}>
                          {record.review_status === 'approved' ? 'ผ่าน'
                            : record.review_status === 'rejected' ? 'ไม่ผ่าน' : 'รอตรวจสอบ'}
                        </span>
                        {record.quality_score != null && (
                          <span className="text-xs text-gray-500">
                            คะแนน: <span className="font-bold text-blue-600">{Math.round(record.quality_score * 100)}%</span>
                          </span>
                        )}
                      </div>
                      {record.data && (
                        <pre className="text-xs text-gray-700 whitespace-pre-wrap overflow-auto max-h-40 bg-white border border-gray-200 rounded-lg p-3">
                          {typeof record.data === 'string' ? record.data : JSON.stringify(record.data, null, 2)}
                        </pre>
                      )}
                    </div>
                  ))}
                  {recordsData.meta?.total > recordsData.items.length && (
                    <p className="text-center text-sm text-gray-400 py-2">
                      แสดง {recordsData.items.length} จาก {recordsData.meta.total} รายการ
                    </p>
                  )}
                </div>
              )}
            </CardContent>
          </Card>
        </TabsContent>

        {/* Deduplication Tab */}
        <TabsContent value="dedup">
          <Card>
            <CardHeader className="flex flex-row items-center justify-between">
              <CardTitle className="text-base flex items-center gap-2">
                <ScanSearch className="w-4 h-4 text-purple-500" />
                ตรวจสอบรายการซ้ำซ้อน
              </CardTitle>
              <Button size="sm" onClick={() => deduplicateMutation.mutate()} disabled={deduplicateMutation.isPending}>
                {deduplicateMutation.isPending ? <Loader2 className="w-4 h-4 animate-spin mr-2" /> : null}
                ตรวจสอบและแท็ก
              </Button>
            </CardHeader>
            <CardContent>
              {dedupLoading ? (
                <div className="flex items-center justify-center py-12"><Loader2 className="w-6 h-6 animate-spin text-blue-500" /></div>
              ) : dedupData ? (
                <div className="space-y-4">
                  <div className="grid grid-cols-3 gap-4">
                    <div className="p-4 rounded-xl bg-purple-50 border border-purple-100 text-center">
                      <p className="text-2xl font-bold text-purple-600">{dedupData.total_records ?? 0}</p>
                      <p className="text-xs text-gray-500 mt-1">รายการทั้งหมด</p>
                    </div>
                    <div className="p-4 rounded-xl bg-red-50 border border-red-100 text-center">
                      <p className="text-2xl font-bold text-red-500">{dedupData.duplicate_count ?? 0}</p>
                      <p className="text-xs text-gray-500 mt-1">รายการซ้ำ</p>
                    </div>
                    <div className="p-4 rounded-xl bg-emerald-50 border border-emerald-100 text-center">
                      <p className="text-2xl font-bold text-emerald-600">{dedupData.unique_count ?? (dedupData.total_records - (dedupData.duplicate_count ?? 0))}</p>
                      <p className="text-xs text-gray-500 mt-1">รายการไม่ซ้ำ</p>
                    </div>
                  </div>
                  {(dedupData.duplicate_count ?? 0) > 0 && (
                    <Button variant="outline" className="text-red-600 border-red-200 hover:bg-red-50" onClick={async () => {
                      await api.delete(`/datasets/${id}/duplicates`);
                      queryClient.invalidateQueries({ queryKey: ['dataset', id] });
                      queryClient.invalidateQueries({ queryKey: ['dedup-report', id] });
                    }}>
                      ลบรายการซ้ำ ({dedupData.duplicate_count})
                    </Button>
                  )}
                </div>
              ) : (
                <div className="text-center py-12 text-gray-500">
                  <ScanSearch className="w-12 h-12 text-gray-300 mx-auto mb-3" />
                  <p>กด "ตรวจสอบและแท็ก" เพื่อวิเคราะห์รายการซ้ำซ้อน</p>
                </div>
              )}
            </CardContent>
          </Card>
        </TabsContent>

        {/* Augmentation Tab */}
        <TabsContent value="augment">
          <Card>
            <CardHeader>
              <CardTitle className="text-base flex items-center gap-2">
                <Sparkles className="w-4 h-4 text-amber-500" />
                เพิ่มข้อมูลด้วย Augmentation
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">วิธีการเพิ่มข้อมูล</label>
                <div className="grid grid-cols-2 gap-2">
                  {[
                    { value: 'paraphrase', label: 'Paraphrase', desc: 'เขียนใหม่ด้วยความหมายเดิม' },
                    { value: 'formality_formal', label: 'เป็นทางการ', desc: 'ปรับโทนเป็นภาษาทางการ' },
                    { value: 'formality_informal', label: 'ไม่เป็นทางการ', desc: 'ปรับโทนเป็นภาษาทั่วไป' },
                    { value: 'backtranslation', label: 'Back-translation', desc: 'แปลแล้วแปลกลับ' },
                  ].map((m) => (
                    <button
                      key={m.value}
                      onClick={() => setAugmentMethod(m.value)}
                      className={`p-3 text-left rounded-xl border transition-all ${augmentMethod === m.value ? 'border-amber-400 bg-amber-50' : 'border-gray-200 hover:border-gray-300'}`}
                    >
                      <p className="text-sm font-medium">{m.label}</p>
                      <p className="text-xs text-gray-500 mt-0.5">{m.desc}</p>
                    </button>
                  ))}
                </div>
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">จำนวนเท่า: {augmentFactor}x</label>
                <input
                  type="range" min={1} max={10} value={augmentFactor}
                  onChange={(e) => setAugmentFactor(Number(e.target.value))}
                  className="w-full"
                />
              </div>
              <Button
                className="w-full bg-amber-500 hover:bg-amber-600 text-white"
                onClick={() => augmentMutation.mutate()}
                disabled={augmentMutation.isPending}
              >
                {augmentMutation.isPending ? <Loader2 className="w-4 h-4 animate-spin mr-2" /> : <Sparkles className="w-4 h-4 mr-2" />}
                เริ่ม Augmentation
              </Button>
              {augmentMutation.isSuccess && (
                <p className="text-sm text-emerald-600 text-center">เริ่มสร้างข้อมูลเพิ่มเติมแล้ว</p>
              )}
            </CardContent>
          </Card>
        </TabsContent>

        {/* Schedule Tab */}
        <TabsContent value="schedule">
          <Card>
            <CardHeader>
              <CardTitle className="text-base flex items-center gap-2">
                <CalendarDays className="w-4 h-4 text-blue-500" />
                ตั้งเวลาสร้างข้อมูลอัตโนมัติ
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="grid grid-cols-3 gap-3">
                {[
                  { label: 'ทุกวัน 9 โมง', value: '0 9 * * *' },
                  { label: 'ทุกสัปดาห์ (จันทร์)', value: '0 9 * * 1' },
                  { label: 'ทุกเดือน (วันที่ 1)', value: '0 9 1 * *' },
                ].map((preset) => (
                  <button
                    key={preset.value}
                    onClick={() => setCronExpr(preset.value)}
                    className={`p-3 text-sm rounded-xl border transition-all text-left ${cronExpr === preset.value ? 'border-blue-400 bg-blue-50 text-blue-700' : 'border-gray-200 hover:border-gray-300'}`}
                  >
                    {preset.label}
                  </button>
                ))}
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1.5">Cron expression</label>
                <input
                  type="text"
                  value={cronExpr}
                  onChange={(e) => setCronExpr(e.target.value)}
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm font-mono"
                  placeholder="0 9 * * 1"
                />
                <p className="text-xs text-gray-400 mt-1">รูปแบบ: นาที ชั่วโมง วันที่ เดือน วันในสัปดาห์</p>
              </div>
              <Button
                className="w-full"
                onClick={() => scheduleJobMutation.mutate()}
                disabled={scheduleJobMutation.isPending}
              >
                {scheduleJobMutation.isPending ? <Loader2 className="w-4 h-4 animate-spin mr-2" /> : <CalendarDays className="w-4 h-4 mr-2" />}
                บันทึกตารางเวลา
              </Button>
              {scheduleJobMutation.isSuccess && (
                <p className="text-sm text-emerald-600 text-center">ตั้งเวลาสำเร็จแล้ว!</p>
              )}
            </CardContent>
          </Card>
        </TabsContent>

        {/* Fairness / Bias Tab */}
        <TabsContent value="fairness">
          <Card>
            <CardHeader className="flex flex-row items-center justify-between">
              <CardTitle className="text-base flex items-center gap-2">
                <Scale className="w-4 h-4 text-indigo-500" />
                รายงาน Bias และความยุติธรรม
              </CardTitle>
              <Button size="sm" variant="outline" onClick={() => biasTriggerMutation.mutate()} disabled={biasTriggerMutation.isPending}>
                {biasTriggerMutation.isPending ? <Loader2 className="w-3.5 h-3.5 animate-spin mr-1.5" /> : null}
                วิเคราะห์ใหม่
              </Button>
            </CardHeader>
            <CardContent>
              {biasLoading ? (
                <div className="flex items-center justify-center py-12"><Loader2 className="w-6 h-6 animate-spin text-blue-500" /></div>
              ) : biasData ? (
                <div className="space-y-4">
                  {biasData.overall_fairness_score != null && (
                    <div className="p-4 rounded-xl bg-indigo-50 border border-indigo-100">
                      <p className="text-sm text-gray-600 mb-1">คะแนนความยุติธรรมรวม</p>
                      <div className="flex items-center gap-3">
                        <p className="text-3xl font-bold text-indigo-600">{Math.round(biasData.overall_fairness_score)}</p>
                        <span className="text-gray-400">/ 100</span>
                      </div>
                      <Progress value={biasData.overall_fairness_score} className="mt-2" />
                    </div>
                  )}
                  {biasData.gender_bias && (
                    <div className="p-4 rounded-xl border border-gray-200">
                      <p className="text-sm font-medium text-gray-700 mb-2">สัดส่วนเพศ</p>
                      <div className="flex gap-4 text-sm">
                        <span className="text-blue-600">ชาย: {biasData.gender_bias.male_ratio != null ? `${Math.round(biasData.gender_bias.male_ratio * 100)}%` : '-'}</span>
                        <span className="text-pink-600">หญิง: {biasData.gender_bias.female_ratio != null ? `${Math.round(biasData.gender_bias.female_ratio * 100)}%` : '-'}</span>
                        <span className={`font-medium ${biasData.gender_bias.is_balanced ? 'text-emerald-600' : 'text-red-500'}`}>
                          {biasData.gender_bias.is_balanced ? 'สมดุล' : 'ไม่สมดุล'}
                        </span>
                      </div>
                    </div>
                  )}
                  {biasData.toxicity && (
                    <div className="p-4 rounded-xl border border-gray-200">
                      <p className="text-sm font-medium text-gray-700 mb-1">Toxicity</p>
                      <p className="text-sm text-gray-600">
                        พบ {biasData.toxicity.toxic_count ?? 0} รายการที่อาจมีเนื้อหาไม่เหมาะสม
                        ({biasData.toxicity.rate != null ? `${Math.round(biasData.toxicity.rate * 100)}%` : '-'})
                      </p>
                    </div>
                  )}
                </div>
              ) : (
                <div className="text-center py-12 text-gray-500">
                  <Scale className="w-12 h-12 text-gray-300 mx-auto mb-3" />
                  <p>กด "วิเคราะห์ใหม่" เพื่อเริ่มการวิเคราะห์ Bias</p>
                </div>
              )}
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="config">
          <Card>
            <CardHeader>
              <CardTitle className="text-base">การตั้งค่าการสร้าง</CardTitle>
            </CardHeader>
            <CardContent>
              {dataset.generation_config && Object.keys(dataset.generation_config).length > 0 ? (
                <pre className="p-4 rounded-xl bg-gray-50 border border-gray-200 text-sm text-blue-700 overflow-auto">
                  {JSON.stringify(dataset.generation_config, null, 2)}
                </pre>
              ) : (
                <p className="text-gray-500 text-sm">ไม่มีการตั้งค่าพิเศษ</p>
              )}
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>
    </MainLayout>
  );
}
