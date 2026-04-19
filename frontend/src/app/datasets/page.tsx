'use client';

import React, { useState } from 'react';
import { useRouter } from 'next/navigation';
import { MainLayout } from '@/components/layout/MainLayout';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Badge } from '@/components/ui/badge';
import {
  Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter,
} from '@/components/ui/dialog';
import { Textarea } from '@/components/ui/textarea';
import { Label } from '@/components/ui/label';
import {
  DropdownMenu, DropdownMenuContent, DropdownMenuItem,
  DropdownMenuSeparator, DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu';
import { useDatasets, useCreateDataset, useDeleteDataset } from '@/lib/hooks/useDatasets';
import { downloadFile, endpoints } from '@/lib/api';
import type { Dataset, DatasetCreate } from '@/types';
import { toast } from '@/components/ui/toast';
import {
  Database, Plus, Search, MoreVertical, Eye, Download, Pencil,
  Trash2, Loader2, FileJson, CheckCircle2, XCircle, Clock,
  TrendingUp, Filter,
} from 'lucide-react';

const statusConfig = {
  active: { label: 'พร้อมใช้', icon: CheckCircle2, color: 'text-emerald-600', bg: 'bg-emerald-50', border: 'border-emerald-200' },
  processing: { label: 'กำลังสร้าง', icon: Clock, color: 'text-amber-600', bg: 'bg-amber-50', border: 'border-amber-200' },
  draft: { label: 'ร่าง', icon: FileJson, color: 'text-gray-500', bg: 'bg-gray-50', border: 'border-gray-200' },
  error: { label: 'ผิดพลาด', icon: XCircle, color: 'text-red-600', bg: 'bg-red-50', border: 'border-red-200' },
  archived: { label: 'เก็บถาวร', icon: Database, color: 'text-gray-400', bg: 'bg-gray-50', border: 'border-gray-200' },
};

const MOCK_DATASETS: any[] = [
  { id: '1', name: 'Thai QA Dataset v2', description: 'ชุดข้อมูล Q&A ภาษาไทย สำหรับฝึกโมเดลถาม-ตอบ', status: 'active', records_generated: 1240, records_approved: 1168, records_rejected: 72, created_at: '2024-01-15T10:00:00Z' },
  { id: '2', name: 'Customer Support EN-TH', description: 'ชุดข้อมูลสนับสนุนลูกค้าสองภาษา', status: 'processing', records_generated: 856, records_approved: 745, records_rejected: 48, created_at: '2024-01-20T14:00:00Z' },
  { id: '3', name: 'Code Review Dataset', description: 'ชุดข้อมูลตรวจสอบโค้ด Python/JavaScript', status: 'active', records_generated: 420, records_approved: 412, records_rejected: 8, created_at: '2024-01-22T09:00:00Z' },
  { id: '4', name: 'Medical NER Training', description: 'ชุดข้อมูลการรู้จำชื่อเฉพาะทางการแพทย์', status: 'active', records_generated: 2100, records_approved: 1911, records_rejected: 189, created_at: '2024-01-10T08:00:00Z' },
  { id: '5', name: 'Legal Document Summary', description: 'สรุปเอกสารกฎหมาย', status: 'draft', records_generated: 0, records_approved: 0, records_rejected: 0, created_at: '2024-01-25T16:00:00Z' },
];

export default function DatasetsPage() {
  const router = useRouter();
  const [search, setSearch] = useState('');
  const [createOpen, setCreateOpen] = useState(false);
  const [newDs, setNewDs] = useState<DatasetCreate>({ name: '', description: '' });
  const [downloading, setDownloading] = useState<string | null>(null);

  const { data: apiData, isLoading, refetch } = useDatasets({ size: 50 });
  const createMutation = useCreateDataset();
  const deleteMutation = useDeleteDataset();

  const allDatasets = apiData?.items?.length ? apiData.items : MOCK_DATASETS;
  const datasets = search
    ? allDatasets.filter((d: any) => d.name.toLowerCase().includes(search.toLowerCase()) || (d.description || '').toLowerCase().includes(search.toLowerCase()))
    : allDatasets;

  const handleCreate = async () => {
    if (!newDs.name.trim()) {
      toast({ title: 'กรุณากรอกชื่อชุดข้อมูล', variant: 'destructive' });
      return;
    }
    try {
      await createMutation.mutateAsync(newDs);
      toast({ title: 'สร้างชุดข้อมูลสำเร็จ', description: `"${newDs.name}" ถูกสร้างแล้ว` });
      setCreateOpen(false);
      setNewDs({ name: '', description: '' });
      refetch();
    } catch (e: any) {
      toast({ title: e?.response?.data?.detail || 'สร้างไม่สำเร็จ', variant: 'destructive' });
    }
  };

  const handleDelete = async (id: string, name: string) => {
    if (!confirm(`ลบชุดข้อมูล "${name}"?`)) return;
    try {
      await deleteMutation.mutateAsync(id);
      toast({ title: 'ลบชุดข้อมูลสำเร็จ' });
      refetch();
    } catch {
      toast({ title: 'ลบไม่สำเร็จ', variant: 'destructive' });
    }
  };

  const handleDownload = async (id: string, name: string) => {
    setDownloading(id);
    try {
      await downloadFile(
        `${endpoints.export.start}`,
        undefined,
        { method: 'post', data: { dataset_id: id, format: 'jsonl' } } as any
      );
      toast({ title: `กำลังดาวน์โหลด "${name}"` });
    } catch {
      toast({ title: 'ดาวน์โหลดไม่สำเร็จ', variant: 'destructive' });
    } finally {
      setDownloading(null);
    }
  };

  const totalRecords = datasets.reduce((s: number, d: any) => s + (d.records_generated ?? 0), 0);
  const totalApproved = datasets.reduce((s: number, d: any) => s + (d.records_approved ?? 0), 0);
  const activeCount = datasets.filter((d: any) => d.status === 'active').length;

  return (
    <MainLayout title="ชุดข้อมูล" subtitle="จัดการและเรียกดูชุดข้อมูล AI">
      {/* Summary stats */}
      <div className="grid grid-cols-3 gap-4 mb-6">
        {[
          { icon: Database, value: datasets.length, label: 'ชุดข้อมูลทั้งหมด', color: 'text-blue-600', bg: 'bg-blue-50' },
          { icon: CheckCircle2, value: totalApproved.toLocaleString(), label: 'รายการที่อนุมัติ', color: 'text-emerald-600', bg: 'bg-emerald-50' },
          { icon: TrendingUp, value: activeCount, label: 'พร้อมใช้งาน', color: 'text-purple-600', bg: 'bg-purple-50' },
        ].map((s) => (
          <Card key={s.label}>
            <CardContent className="p-4 flex items-center gap-3">
              <div className={`w-10 h-10 rounded-xl ${s.bg} flex items-center justify-center`}>
                <s.icon className={`w-5 h-5 ${s.color}`} />
              </div>
              <div>
                <p className="text-xl font-bold text-gray-900">{s.value}</p>
                <p className="text-xs text-gray-500">{s.label}</p>
              </div>
            </CardContent>
          </Card>
        ))}
      </div>

      {/* Toolbar */}
      <Card className="mb-6">
        <CardContent className="p-4 flex flex-col sm:flex-row items-stretch sm:items-center gap-3">
          <div className="relative flex-1">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" />
            <Input
              placeholder="ค้นหาชุดข้อมูล..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="pl-10"
            />
          </div>
          <div className="flex gap-2">
            <Button variant="outline" size="sm">
              <Filter className="w-4 h-4 mr-1" /> กรอง
            </Button>
            <Button onClick={() => setCreateOpen(true)} className="bg-blue-600 hover:bg-blue-700 text-white">
              <Plus className="w-4 h-4 mr-2" />สร้างชุดข้อมูล
            </Button>
          </div>
        </CardContent>
      </Card>

      {/* Dataset Grid */}
      {isLoading ? (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {[1, 2, 3, 4, 5, 6].map(i => (
            <div key={i} className="h-48 rounded-2xl bg-gray-100 animate-pulse" />
          ))}
        </div>
      ) : datasets.length === 0 ? (
        <Card>
          <CardContent className="flex flex-col items-center justify-center py-20">
            <div className="w-16 h-16 rounded-2xl bg-gray-100 flex items-center justify-center mb-4">
              <Database className="w-8 h-8 text-gray-400" />
            </div>
            <h3 className="text-xl font-semibold text-gray-900 mb-2">ยังไม่มีชุดข้อมูล</h3>
            <p className="text-gray-500 text-center mb-6 max-w-sm">
              {search ? `ไม่พบ "${search}"` : 'สร้างชุดข้อมูลแรกของคุณ'}
            </p>
            {!search && (
              <Button onClick={() => setCreateOpen(true)} className="bg-blue-600 hover:bg-blue-700">
                <Plus className="w-4 h-4 mr-2" /> สร้างชุดข้อมูล
              </Button>
            )}
          </CardContent>
        </Card>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {datasets.map((dataset: any) => {
            const cfg = statusConfig[dataset.status as keyof typeof statusConfig] ?? statusConfig.draft;
            const StatusIcon = cfg.icon;
            const total = dataset.records_generated ?? 0;
            const approved = dataset.records_approved ?? 0;
            const rate = total > 0 ? Math.round((approved / total) * 100) : 0;

            return (
              <Card key={dataset.id} className="hover:shadow-md hover:border-blue-200 transition-all group cursor-pointer" onClick={() => router.push(`/datasets/${dataset.id}`)}>

                <CardHeader className="pb-3">
                  <div className="flex items-start justify-between gap-2">
                    <div className="flex items-start gap-3 flex-1 min-w-0">
                      <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-blue-500 to-indigo-600 flex items-center justify-center flex-shrink-0 shadow-sm">
                        <Database className="w-5 h-5 text-white" />
                      </div>
                      <div className="flex-1 min-w-0">
                        <h3 className="font-semibold text-gray-900 text-sm truncate group-hover:text-blue-600 transition-colors">
                          {dataset.name}
                        </h3>
                        <p className="text-xs text-gray-400 mt-0.5 line-clamp-1">{dataset.description || 'ไม่มีคำอธิบาย'}</p>
                      </div>
                    </div>
                    <DropdownMenu>
                      <DropdownMenuTrigger asChild>
                        <Button variant="ghost" size="icon" className="h-7 w-7 opacity-0 group-hover:opacity-100 transition-opacity">
                          <MoreVertical className="w-3.5 h-3.5" />
                        </Button>
                      </DropdownMenuTrigger>
                      <DropdownMenuContent align="end">
                        <DropdownMenuItem onClick={() => router.push(`/datasets/${dataset.id}`)}>
                          <Eye className="w-4 h-4 mr-2 text-gray-500" />ดูรายละเอียด
                        </DropdownMenuItem>
                        <DropdownMenuItem
                          disabled={downloading === dataset.id}
                          onClick={() => handleDownload(dataset.id, dataset.name)}
                        >
                          {downloading === dataset.id
                            ? <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                            : <Download className="w-4 h-4 mr-2 text-gray-500" />}
                          ดาวน์โหลด JSONL
                        </DropdownMenuItem>
                        <DropdownMenuSeparator />
                        <DropdownMenuItem className="text-red-600" onClick={() => handleDelete(dataset.id, dataset.name)}>
                          <Trash2 className="w-4 h-4 mr-2" />ลบ
                        </DropdownMenuItem>
                      </DropdownMenuContent>
                    </DropdownMenu>
                  </div>
                </CardHeader>
                <CardContent>
                  <span className={`inline-flex items-center gap-1.5 text-xs font-semibold px-2.5 py-0.5 rounded-full border mb-3 ${cfg.color} ${cfg.bg} ${cfg.border}`}>
                    <StatusIcon className="w-3 h-3" />
                    {cfg.label}
                  </span>
                  <div className="grid grid-cols-2 gap-2 mb-3">
                    <div className="bg-gray-50 rounded-lg p-2 text-center">
                      <p className="text-base font-bold text-gray-900">{total.toLocaleString()}</p>
                      <p className="text-[10px] text-gray-400">รายการทั้งหมด</p>
                    </div>
                    <div className="bg-gray-50 rounded-lg p-2 text-center">
                      <p className="text-base font-bold text-gray-900">{approved.toLocaleString()}</p>
                      <p className="text-[10px] text-gray-400">อนุมัติแล้ว</p>
                    </div>
                  </div>
                  {total > 0 && (
                    <div>
                      <div className="flex justify-between text-xs text-gray-500 mb-1">
                        <span>อัตราอนุมัติ</span>
                        <span className="font-semibold text-gray-700">{rate}%</span>
                      </div>
                      <div className="h-1.5 bg-gray-100 rounded-full overflow-hidden">
                        <div
                          className={`h-full rounded-full ${rate >= 90 ? 'bg-emerald-500' : rate >= 70 ? 'bg-amber-500' : 'bg-red-500'}`}
                          style={{ width: `${rate}%` }}
                        />
                      </div>
                    </div>
                  )}
                  {dataset.status === 'processing' && (
                    <div className="mt-3 flex items-center gap-2 text-xs text-amber-600">
                      <Loader2 className="w-3 h-3 animate-spin" />
                      กำลังสร้างชุดข้อมูล...
                    </div>
                  )}
                </CardContent>
              </Card>
            );
          })}
        </div>
      )}

      {/* Create Dialog */}
      <Dialog open={createOpen} onOpenChange={setCreateOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>สร้างชุดข้อมูลใหม่</DialogTitle>
          </DialogHeader>
          <div className="space-y-4">
            <div>
              <Label>ชื่อชุดข้อมูล *</Label>
              <Input className="mt-1.5" placeholder="เช่น Thai QA Dataset" value={newDs.name} onChange={(e) => setNewDs({ ...newDs, name: e.target.value })} />
            </div>
            <div>
              <Label>คำอธิบาย</Label>
              <Textarea className="mt-1.5" placeholder="อธิบายวัตถุประสงค์..." value={newDs.description} onChange={(e) => setNewDs({ ...newDs, description: e.target.value })} />
            </div>
          </div>
          <DialogFooter className="mt-2">
            <Button variant="outline" onClick={() => setCreateOpen(false)}>ยกเลิก</Button>
            <Button onClick={handleCreate} disabled={createMutation.isPending} className="bg-blue-600 hover:bg-blue-700">
              {createMutation.isPending && <Loader2 className="w-4 h-4 mr-2 animate-spin" />}
              สร้างชุดข้อมูล
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </MainLayout>
  );
}
