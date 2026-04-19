'use client';

import React, { useState, useCallback, useEffect } from 'react';
import { MainLayout } from '@/components/layout/MainLayout';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import {
  useReviewList,
  useReviewStats,
  useApproveRecord,
  useRejectRecord,
  type ReviewRecord,
} from '@/lib/hooks/useReview';
import {
  ClipboardCheck, CheckCircle2, XCircle, Clock, ChevronLeft,
  ChevronRight, Sparkles, Loader2, BarChart3, ThumbsUp,
  ThumbsDown, SkipForward, Brain,
} from 'lucide-react';

type FilterType = 'pending' | 'approved' | 'rejected' | 'all';

// Derive display fields from ReviewRecord (backend shape)
function getInstruction(r: ReviewRecord): string {
  return r.prompt ?? '(ไม่มีคำสั่ง)';
}

function getOutput(r: ReviewRecord): string {
  const idx = r.selected_response ?? 0;
  const resp = r.responses?.[idx];
  return resp?.content ?? resp?.text ?? '(ยังไม่มีคำตอบ)';
}

function getModels(r: ReviewRecord): string[] {
  return (r.responses ?? []).map((resp) => resp.model ?? resp.provider ?? '').filter(Boolean);
}

export default function ReviewPage() {
  const [currentIndex, setCurrentIndex] = useState(0);
  const [filter, setFilter] = useState<FilterType>('pending');
  const [isSubmitting, setIsSubmitting] = useState(false);

  const { data: statsData } = useReviewStats();
  const { data: reviewData, isLoading: recordsLoading, refetch } = useReviewList({
    status: filter === 'all' ? undefined : filter,
    size: 50,
  });

  const approveMutation = useApproveRecord();
  const rejectMutation = useRejectRecord();

  const records: ReviewRecord[] = reviewData?.items ?? [];
  const currentItem = records[currentIndex];

  // Reset index when filter changes
  useEffect(() => {
    setCurrentIndex(0);
  }, [filter]);

  const stats = {
    pending: statsData?.pending ?? 0,
    approved: statsData?.approved ?? 0,
    rejected: statsData?.rejected ?? 0,
    accuracy: statsData ? Math.round((statsData.approval_rate ?? 0) * 10) / 10 : 0,
  };

  const handleApprove = useCallback(async () => {
    if (!currentItem) return;
    setIsSubmitting(true);
    try {
      await approveMutation.mutateAsync({ id: currentItem.id });
      await refetch();
      if (currentIndex < records.length - 1) setCurrentIndex((i) => i + 1);
    } catch {}
    setIsSubmitting(false);
  }, [currentItem, currentIndex, records.length, approveMutation, refetch]);

  const handleReject = useCallback(async () => {
    if (!currentItem) return;
    setIsSubmitting(true);
    try {
      await rejectMutation.mutateAsync({ id: currentItem.id });
      await refetch();
      if (currentIndex < records.length - 1) setCurrentIndex((i) => i + 1);
    } catch {}
    setIsSubmitting(false);
  }, [currentItem, currentIndex, records.length, rejectMutation, refetch]);

  const handleSkip = () => {
    if (currentIndex < records.length - 1) setCurrentIndex((i) => i + 1);
    else setCurrentIndex(0);
  };

  // Keyboard shortcuts
  useEffect(() => {
    const handler = (e: KeyboardEvent) => {
      if (e.target instanceof HTMLInputElement || e.target instanceof HTMLTextAreaElement) return;
      if (e.key === 'a' || e.key === 'A') handleApprove();
      if (e.key === 'r' || e.key === 'R') handleReject();
      if (e.key === 's' || e.key === 'S') handleSkip();
    };
    window.addEventListener('keydown', handler);
    return () => window.removeEventListener('keydown', handler);
  }, [handleApprove, handleReject]);

  const filterOptions: { label: string; key: FilterType; color: string; count: number }[] = [
    { label: 'รอตรวจสอบ', key: 'pending', color: 'amber', count: stats.pending },
    { label: 'อนุมัติแล้ว', key: 'approved', color: 'emerald', count: stats.approved },
    { label: 'ปฏิเสธแล้ว', key: 'rejected', color: 'red', count: stats.rejected },
    { label: 'ทั้งหมด', key: 'all', color: 'blue', count: stats.pending + stats.approved + stats.rejected },
  ];

  return (
    <MainLayout title="ตรวจสอบ HITL" subtitle="Human-in-the-Loop Review Interface">
      {/* Stats Bar */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
        {[
          { icon: Clock, label: 'รอตรวจสอบ', value: stats.pending, color: 'text-amber-600', bg: 'bg-amber-50' },
          { icon: CheckCircle2, label: 'อนุมัติแล้ว', value: stats.approved.toLocaleString(), color: 'text-emerald-600', bg: 'bg-emerald-50' },
          { icon: XCircle, label: 'ปฏิเสธแล้ว', value: stats.rejected.toLocaleString(), color: 'text-red-500', bg: 'bg-red-50' },
          { icon: BarChart3, label: 'อัตราอนุมัติ', value: `${stats.accuracy}%`, color: 'text-blue-600', bg: 'bg-blue-50' },
        ].map((s) => (
          <div key={s.label} className="bg-white border border-gray-200 rounded-2xl p-4 flex items-center gap-3" style={{ boxShadow: '0 1px 3px rgba(0,0,0,0.05)' }}>
            <div className={`w-10 h-10 rounded-xl ${s.bg} flex items-center justify-center flex-shrink-0`}>
              <s.icon className={`w-5 h-5 ${s.color}`} />
            </div>
            <div>
              <p className="text-xl font-bold text-gray-900">{s.value}</p>
              <p className="text-xs text-gray-500">{s.label}</p>
            </div>
          </div>
        ))}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
        {/* Left sidebar */}
        <div className="lg:col-span-1 space-y-3">
          {/* Filter */}
          <Card>
            <CardContent className="p-3 space-y-1">
              {filterOptions.map((opt) => (
                <button
                  key={opt.key}
                  onClick={() => setFilter(opt.key)}
                  className={`w-full flex items-center justify-between px-3 py-2.5 rounded-xl text-sm font-medium transition-colors ${
                    filter === opt.key ? 'bg-blue-50 text-blue-700' : 'text-gray-600 hover:bg-gray-50'
                  }`}
                >
                  <span>{opt.label}</span>
                  <span className={`text-xs px-2 py-0.5 rounded-full font-semibold ${
                    filter === opt.key ? 'bg-blue-100 text-blue-700' : 'bg-gray-100 text-gray-500'
                  }`}>{opt.count}</span>
                </button>
              ))}
            </CardContent>
          </Card>

          {/* Record list */}
          <Card>
            <CardHeader className="pb-2">
              <CardTitle className="text-sm flex items-center gap-2">
                <ClipboardCheck className="w-4 h-4 text-blue-500" />
                รายการ ({records.length})
              </CardTitle>
            </CardHeader>
            <CardContent className="p-2">
              {recordsLoading ? (
                <div className="flex items-center justify-center py-8">
                  <Loader2 className="w-5 h-5 text-gray-400 animate-spin" />
                </div>
              ) : records.length === 0 ? (
                <p className="text-gray-400 text-xs text-center py-6">ไม่มีรายการ</p>
              ) : (
                <div className="space-y-1 max-h-80 overflow-y-auto">
                  {records.map((r, i) => (
                    <button
                      key={r.id}
                      onClick={() => setCurrentIndex(i)}
                      className={`w-full text-left p-2.5 rounded-xl transition-colors ${
                        i === currentIndex ? 'bg-blue-50 border border-blue-200' : 'hover:bg-gray-50'
                      }`}
                    >
                      <p className="text-xs font-medium text-gray-800 line-clamp-2">{getInstruction(r)}</p>
                      <div className="flex items-center gap-2 mt-1">
                        <span className={`text-[10px] px-1.5 py-0.5 rounded-full ${
                          r.status === 'approved' ? 'bg-emerald-50 text-emerald-600'
                          : r.status === 'rejected' ? 'bg-red-50 text-red-600'
                          : 'bg-amber-50 text-amber-600'
                        }`}>
                          {r.status === 'approved' ? 'ผ่าน' : r.status === 'rejected' ? 'ไม่ผ่าน' : 'รอ'}
                        </span>
                      </div>
                    </button>
                  ))}
                </div>
              )}
            </CardContent>
          </Card>
        </div>

        {/* Main review area */}
        <div className="lg:col-span-3 space-y-4">
          {!currentItem ? (
            <Card>
              <CardContent className="flex flex-col items-center justify-center py-20">
                <CheckCircle2 className="w-16 h-16 text-emerald-400 mb-4" />
                <h3 className="text-xl font-semibold text-gray-900 mb-2">
                  {recordsLoading ? 'กำลังโหลด...' : 'ตรวจสอบครบแล้ว!'}
                </h3>
                <p className="text-gray-500">
                  {recordsLoading ? '' : 'ไม่มีรายการที่รอตรวจสอบ'}
                </p>
              </CardContent>
            </Card>
          ) : (
            <>
              {/* Navigation */}
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <Button
                    variant="outline"
                    size="icon"
                    className="h-9 w-9"
                    onClick={() => setCurrentIndex((i) => Math.max(0, i - 1))}
                    disabled={currentIndex === 0}
                  >
                    <ChevronLeft className="w-4 h-4" />
                  </Button>
                  <span className="text-sm text-gray-600 font-medium px-2">
                    {currentIndex + 1} / {records.length}
                  </span>
                  <Button
                    variant="outline"
                    size="icon"
                    className="h-9 w-9"
                    onClick={() => setCurrentIndex((i) => Math.min(records.length - 1, i + 1))}
                    disabled={currentIndex === records.length - 1}
                  >
                    <ChevronRight className="w-4 h-4" />
                  </Button>
                </div>
                {getModels(currentItem).length > 0 && (
                  <Badge variant="outline" className="text-xs gap-1.5">
                    <Brain className="w-3 h-3" />
                    {getModels(currentItem).join(', ')}
                  </Badge>
                )}
              </div>

              {/* Prompt / Instruction */}
              <Card>
                <CardHeader className="pb-3">
                  <CardTitle className="text-sm flex items-center gap-2 text-gray-600">
                    <Sparkles className="w-4 h-4 text-blue-500" />
                    Prompt
                  </CardTitle>
                </CardHeader>
                <CardContent className="pt-0">
                  <p className="text-gray-900 font-medium whitespace-pre-wrap">{getInstruction(currentItem)}</p>
                </CardContent>
              </Card>

              {/* Responses */}
              {currentItem.responses?.length > 0 ? (
                currentItem.responses.map((resp, i) => (
                  <Card key={i}>
                    <CardHeader className="pb-3">
                      <CardTitle className="text-sm flex items-center gap-2 text-gray-600">
                        <ClipboardCheck className="w-4 h-4 text-emerald-500" />
                        คำตอบจาก {resp.model ?? resp.provider ?? `โมเดล ${i + 1}`}
                        {i === (currentItem.selected_response ?? 0) && (
                          <Badge className="text-[10px] bg-blue-100 text-blue-700 border-blue-200">เลือกแล้ว</Badge>
                        )}
                      </CardTitle>
                    </CardHeader>
                    <CardContent className="pt-0">
                      <div className="p-4 bg-gray-50 rounded-xl border border-gray-200">
                        <pre className="text-sm text-gray-800 whitespace-pre-wrap font-sans leading-relaxed">
                          {resp.content ?? resp.text ?? '(ว่าง)'}
                        </pre>
                      </div>
                    </CardContent>
                  </Card>
                ))
              ) : (
                <Card>
                  <CardHeader className="pb-3">
                    <CardTitle className="text-sm flex items-center gap-2 text-gray-600">
                      <ClipboardCheck className="w-4 h-4 text-emerald-500" />
                      Output ที่สร้างโดย AI
                    </CardTitle>
                  </CardHeader>
                  <CardContent className="pt-0">
                    <div className="p-4 bg-gray-50 rounded-xl border border-gray-200">
                      <p className="text-sm text-gray-500">(ไม่มีคำตอบ)</p>
                    </div>
                  </CardContent>
                </Card>
              )}

              {/* Action Buttons */}
              <Card>
                <CardContent className="p-4">
                  <div className="flex items-center justify-between gap-4">
                    <Button
                      variant="outline"
                      className="flex-1 border-gray-300 text-gray-600 hover:bg-gray-50 h-12"
                      onClick={handleSkip}
                      disabled={isSubmitting}
                    >
                      <SkipForward className="w-4 h-4 mr-2" />
                      ข้าม (S)
                    </Button>
                    <Button
                      className="flex-1 bg-red-500 hover:bg-red-600 text-white h-12"
                      onClick={handleReject}
                      disabled={isSubmitting || currentItem.status === 'rejected'}
                    >
                      {isSubmitting ? <Loader2 className="w-4 h-4 animate-spin" /> : <ThumbsDown className="w-4 h-4 mr-2" />}
                      ปฏิเสธ (R)
                    </Button>
                    <Button
                      className="flex-1 bg-emerald-600 hover:bg-emerald-700 text-white h-12"
                      onClick={handleApprove}
                      disabled={isSubmitting || currentItem.status === 'approved'}
                    >
                      {isSubmitting ? <Loader2 className="w-4 h-4 animate-spin" /> : <ThumbsUp className="w-4 h-4 mr-2" />}
                      อนุมัติ (A)
                    </Button>
                  </div>
                  <p className="text-center text-xs text-gray-400 mt-2">
                    กด A เพื่ออนุมัติ • R เพื่อปฏิเสธ • S เพื่อข้าม
                  </p>
                  {currentItem.notes && (
                    <p className="text-center text-xs text-gray-500 mt-1 italic">
                      หมายเหตุ: {currentItem.notes}
                    </p>
                  )}
                </CardContent>
              </Card>
            </>
          )}
        </div>
      </div>
    </MainLayout>
  );
}
