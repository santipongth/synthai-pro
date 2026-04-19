'use client';

import React, { useState } from 'react';
import { useRouter } from 'next/navigation';
import { MainLayout } from '@/components/layout/MainLayout';
import { SchemaBuilder } from '@/components/generate/SchemaBuilder';
import { PromptEnhancer } from '@/components/generate/PromptEnhancer';
import { KnowledgeUploader } from '@/components/generate/KnowledgeUploader';
import { ModelSelector } from '@/components/generate/ModelSelector';
import { PipelineFlowChart } from '@/components/generate/PipelineFlowChart';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Textarea } from '@/components/ui/textarea';
import { Badge } from '@/components/ui/badge';
import { Progress, StepProgress } from '@/components/ui/progress';
import { useStartGeneration, useGenerationQuota } from '@/lib/hooks/useGenerate';
import { useCreateDataset } from '@/lib/hooks/useDatasets';
import { getApiErrorMessage } from '@/lib/api';
import {
  Sparkles, ArrowRight, ArrowLeft, Settings, Database,
  Brain, Play, ChevronDown, ChevronUp, Zap, AlertCircle,
  CheckCircle2,
} from 'lucide-react';

const steps = [
  'ตั้งค่าพื้นฐาน',
  'สร้าง Schema',
  'ปรับปรุง Prompt',
  'เลือกโมเดล',
  'ยืนยัน',
];

type PipelineStage = 'council' | 'consensus' | 'judge' | 'decision' | null;

export default function GeneratePage() {
  const router = useRouter();
  const [currentStep, setCurrentStep] = useState(0);
  const [showPipeline, setShowPipeline] = useState(false);
  const [pipelineStage, setPipelineStage] = useState<PipelineStage>(null);
  const [generationError, setGenerationError] = useState<string | null>(null);

  const [config, setConfig] = useState({
    name: '',
    description: '',
    prompt: '',
    recordCount: 100,
    temperature: 0.7,
    maxTokens: 2048,
    useKnowledgeBase: true,
    enableHITL: true,
    models: ['gpt-4o'] as string[],
  });

  const { data: quota } = useGenerationQuota();
  const startGeneration = useStartGeneration();
  const createDataset = useCreateDataset();

  const handleNext = () => {
    if (currentStep < steps.length - 1) setCurrentStep(currentStep + 1);
  };

  const handleBack = () => {
    if (currentStep > 0) setCurrentStep(currentStep - 1);
  };

  const handleGenerate = async () => {
    setGenerationError(null);
    setPipelineStage('council');
    try {
      // Step 1: Create dataset if name is given
      let datasetId: string | undefined;
      if (config.name) {
        const ds = await createDataset.mutateAsync({
          name: config.name,
          description: config.description || undefined,
          target_record_count: config.recordCount,
          quality_level: 'medium',
        });
        datasetId = ds?.id ?? undefined;
      }

      setPipelineStage('consensus');

      // Step 2: Start generation (runs the real backend pipeline)
      await startGeneration.mutateAsync({
        prompt: config.prompt || config.name,
        dataset_id: datasetId,
        models: config.models.length ? config.models : undefined,
        temperature: config.temperature,
        max_tokens: config.maxTokens,
      });

      setPipelineStage('decision');
      // Brief pause so the user sees the final stage flash before nav
      await new Promise((r) => setTimeout(r, 250));

      setPipelineStage(null);
      router.push(datasetId ? `/datasets/${datasetId}` : '/datasets');
    } catch (err) {
      setPipelineStage(null);
      setGenerationError(getApiErrorMessage(err));
    }
  };

  const renderStepContent = () => {
    switch (currentStep) {
      case 0:
        return (
          <div className="space-y-6">
            <Card>
              <CardHeader>
                <CardTitle className="text-base flex items-center gap-2">
                  <Settings className="w-4 h-4 text-blue-500" />
                  ตั้งค่าพื้นฐาน
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1.5">
                    ชื่อชุดข้อมูล <span className="text-red-500">*</span>
                  </label>
                  <Input
                    placeholder="เช่น ชุดข้อมูลฝึกอบรม AI"
                    value={config.name}
                    onChange={(e) => setConfig({ ...config, name: e.target.value })}
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1.5">คำอธิบาย</label>
                  <Textarea
                    placeholder="อธิบายวัตถุประสงค์ของชุดข้อมูล..."
                    value={config.description}
                    onChange={(e) => setConfig({ ...config, description: e.target.value })}
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1.5">Prompt หลัก</label>
                  <Textarea
                    placeholder="อธิบายประเภทข้อมูลที่ต้องการสร้าง..."
                    value={config.prompt}
                    onChange={(e) => setConfig({ ...config, prompt: e.target.value })}
                    rows={4}
                  />
                </div>
                <div className="grid grid-cols-2 gap-6">
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-2">
                      จำนวนรายการ: <span className="text-blue-600 font-bold">{config.recordCount}</span>
                    </label>
                    <input
                      type="range" min="10" max="10000" step="10"
                      value={config.recordCount}
                      onChange={(e) => setConfig({ ...config, recordCount: parseInt(e.target.value) })}
                      className="w-full accent-blue-600"
                    />
                  </div>
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-2">
                      Temperature: <span className="text-blue-600 font-bold">{config.temperature}</span>
                    </label>
                    <input
                      type="range" min="0" max="2" step="0.1"
                      value={config.temperature}
                      onChange={(e) => setConfig({ ...config, temperature: parseFloat(e.target.value) })}
                      className="w-full accent-blue-600"
                    />
                  </div>
                </div>
                <div className="flex items-center gap-6 pt-2">
                  <label className="flex items-center gap-2 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={config.useKnowledgeBase}
                      onChange={(e) => setConfig({ ...config, useKnowledgeBase: e.target.checked })}
                      className="accent-blue-600 w-4 h-4"
                    />
                    <span className="text-sm text-gray-700">ใช้ Knowledge Base (RAG)</span>
                  </label>
                  <label className="flex items-center gap-2 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={config.enableHITL}
                      onChange={(e) => setConfig({ ...config, enableHITL: e.target.checked })}
                      className="accent-blue-600 w-4 h-4"
                    />
                    <span className="text-sm text-gray-700">เปิด HITL Review</span>
                  </label>
                </div>
              </CardContent>
            </Card>
            <KnowledgeUploader />
          </div>
        );
      case 1:
        return <SchemaBuilder />;
      case 2:
        return <PromptEnhancer />;
      case 3:
        return (
          <ModelSelector
            selectedModels={config.models}
            onSelect={(models) => setConfig((prev) => ({ ...prev, models }))}
          />
        );
      case 4:
        return (
          <div className="space-y-6">
            {/* Quota status */}
            {quota && quota.remaining <= 0 && (
              <Card className="border-red-200 bg-red-50">
                <CardContent className="p-4 flex items-center gap-3">
                  <AlertCircle className="w-5 h-5 text-red-500 flex-shrink-0" />
                  <div>
                    <p className="text-red-800 font-medium">โควต้ารายวันหมดแล้ว</p>
                    <p className="text-sm text-red-600">ใช้ {quota.used_today}/{quota.daily_limit} ครั้งแล้ว รีเซ็ตใหม่พรุ่งนี้</p>
                  </div>
                </CardContent>
              </Card>
            )}
            {quota && quota.remaining > 0 && (
              <Card className="border-emerald-200 bg-emerald-50">
                <CardContent className="p-4">
                  <div className="flex justify-between items-center mb-2">
                    <span className="text-sm text-emerald-700 font-medium">โควต้าคงเหลือวันนี้</span>
                    <span className="text-sm font-bold text-emerald-700">{quota.remaining}/{quota.daily_limit} ครั้ง</span>
                  </div>
                  <div className="h-2 bg-emerald-100 rounded-full overflow-hidden">
                    <div className="h-full bg-emerald-500 rounded-full" style={{ width: `${(quota.remaining / quota.daily_limit) * 100}%` }} />
                  </div>
                </CardContent>
              </Card>
            )}

            {/* Summary */}
            <Card className="border-blue-100 bg-blue-50/50">
              <CardContent className="p-6">
                <div className="flex items-center gap-4 mb-6">
                  <div className="w-14 h-14 rounded-2xl bg-gradient-to-br from-blue-500 to-indigo-600 flex items-center justify-center shadow-sm">
                    <Sparkles className="w-7 h-7 text-white" />
                  </div>
                  <div>
                    <h3 className="text-xl font-bold text-gray-900">พร้อมสร้างชุดข้อมูล</h3>
                    <p className="text-gray-500 text-sm">ตรวจสอบการตั้งค่าก่อนเริ่มสร้าง</p>
                  </div>
                </div>
                <div className="space-y-2">
                  {[
                    { label: 'ชื่อชุดข้อมูล', value: config.name || 'ไม่ระบุ' },
                    { label: 'จำนวนรายการ', value: config.recordCount.toLocaleString() },
                    { label: 'Temperature', value: config.temperature.toString() },
                    { label: 'HITL Review', value: config.enableHITL ? 'เปิด' : 'ปิด' },
                    { label: 'Knowledge Base', value: config.useKnowledgeBase ? 'ใช้งาน' : 'ไม่ใช้' },
                  ].map(({ label, value }) => (
                    <div key={label} className="flex justify-between items-center p-3 rounded-xl bg-white border border-blue-100">
                      <span className="text-sm text-gray-500">{label}</span>
                      <span className="text-sm text-gray-900 font-semibold">{value}</span>
                    </div>
                  ))}

                  {/* Selected models */}
                  <div className="p-3 rounded-xl bg-white border border-blue-100">
                    <div className="flex justify-between items-start">
                      <span className="text-sm text-gray-500">โมเดล Council</span>
                      <div className="flex flex-col items-end gap-1">
                        {config.models.length === 0 ? (
                          <span className="text-sm text-gray-400 italic">อัตโนมัติ</span>
                        ) : (
                          config.models.map((m) => (
                            <span key={m} className="text-xs bg-blue-100 text-blue-700 rounded-full px-2 py-0.5 font-medium">
                              {m}
                            </span>
                          ))
                        )}
                      </div>
                    </div>
                  </div>
                </div>

                {generationError && (
                  <div className="mt-4 p-3 rounded-xl bg-red-50 border border-red-200 text-red-700 text-sm flex items-start gap-2">
                    <AlertCircle className="w-4 h-4 mt-0.5 flex-shrink-0" />
                    {generationError}
                  </div>
                )}

                {startGeneration.isPending ? (
                  <div className="mt-6 space-y-3">
                    <div className="h-2 bg-gray-200 rounded-full overflow-hidden">
                      <div
                        className="h-full bg-blue-500 rounded-full transition-all duration-1000"
                        style={{ width: `${pipelineStage === 'council' ? 25 : pipelineStage === 'consensus' ? 50 : pipelineStage === 'judge' ? 75 : pipelineStage === 'decision' ? 90 : 100}%` }}
                      />
                    </div>
                    <p className="text-sm text-center text-gray-600">
                      {pipelineStage === 'council' ? 'LLM Council กำลังสร้างข้อมูล...'
                        : pipelineStage === 'consensus' ? 'Consensus Engine กำลังวิเคราะห์...'
                        : pipelineStage === 'judge' ? 'LLM Judge กำลังตรวจสอบคุณภาพ...'
                        : pipelineStage === 'decision' ? 'กำลังตัดสินผล...'
                        : 'เสร็จสิ้น!'}
                    </p>
                  </div>
                ) : (
                  <Button
                    onClick={handleGenerate}
                    className="w-full mt-6 bg-blue-600 hover:bg-blue-700 h-12 text-base"
                    disabled={!config.name || (quota?.remaining === 0)}
                  >
                    <Play className="w-5 h-5 mr-2" />
                    เริ่มสร้างชุดข้อมูล
                  </Button>
                )}
              </CardContent>
            </Card>

            <div className="grid grid-cols-2 gap-4">
              <Card>
                <CardContent className="p-4 flex items-center gap-3">
                  <div className="w-10 h-10 rounded-xl bg-blue-50 flex items-center justify-center">
                    <Database className="w-5 h-5 text-blue-600" />
                  </div>
                  <div>
                    <p className="text-xs text-gray-500">ประมาณการ Token</p>
                    <p className="text-lg font-bold text-gray-900">~{Math.round(config.recordCount * 500).toLocaleString()}</p>
                  </div>
                </CardContent>
              </Card>
              <Card>
                <CardContent className="p-4 flex items-center gap-3">
                  <div className="w-10 h-10 rounded-xl bg-amber-50 flex items-center justify-center">
                    <Zap className="w-5 h-5 text-amber-600" />
                  </div>
                  <div>
                    <p className="text-xs text-gray-500">ประมาณการเวลา</p>
                    <p className="text-lg font-bold text-gray-900">~{Math.max(1, Math.round(config.recordCount / 10))} นาที</p>
                  </div>
                </CardContent>
              </Card>
            </div>
          </div>
        );
      default:
        return null;
    }
  };

  return (
    <MainLayout title="สร้างชุดข้อมูล" subtitle="สร้างชุดข้อมูล AI คุณภาพสูงด้วยวิซาร์ด">
      {quota?.demo_mode && (
        <Card className="mb-6 border-amber-200 bg-amber-50">
          <CardContent className="p-4 flex items-start gap-3">
            <AlertCircle className="w-5 h-5 text-amber-600 flex-shrink-0 mt-0.5" />
            <div className="flex-1">
              <p className="text-sm font-semibold text-amber-900">โหมดสาธิต (Demo Mode)</p>
              <p className="text-xs text-amber-800 mt-0.5">
                ยังไม่ได้ตั้งค่า LLM API key — ระบบจะสร้างข้อมูลตัวอย่างจาก stub provider
                ให้คุณทดสอบ flow ได้ครบถ้วน หากต้องการสร้างข้อมูลจริง กรุณาตั้งค่า{' '}
                <code className="px-1 py-0.5 rounded bg-amber-100 text-amber-900">OPENAI_API_KEY</code>
                {' '}หรือ{' '}
                <code className="px-1 py-0.5 rounded bg-amber-100 text-amber-900">ANTHROPIC_API_KEY</code>
                {' '}ใน <code className="px-1 py-0.5 rounded bg-amber-100 text-amber-900">.env</code>
              </p>
            </div>
          </CardContent>
        </Card>
      )}

      {/* Pipeline Overview */}
      <Card className="mb-8">
        <CardHeader
          className="pb-3 cursor-pointer flex flex-row items-center justify-between"
          onClick={() => setShowPipeline(!showPipeline)}
        >
          <CardTitle className="text-base flex items-center gap-2">
            <Brain className="w-4 h-4 text-indigo-500" />
            ภาพรวม Pipeline
            {pipelineStage && (
              <Badge variant="info" className="ml-2 text-[10px] animate-pulse">
                กำลังทำงาน
              </Badge>
            )}
          </CardTitle>
          <Button variant="ghost" size="icon" className="h-7 w-7">
            {showPipeline ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
          </Button>
        </CardHeader>
        {showPipeline && (
          <CardContent className="pt-0">
            <PipelineFlowChart activeStage={pipelineStage} selectedModels={config.models} />
          </CardContent>
        )}
      </Card>

      {/* Step Progress */}
      <div className="mb-8">
        <StepProgress steps={steps} currentStep={currentStep} />
      </div>

      {/* Step Content */}
      <div className="max-w-4xl mx-auto">
        {renderStepContent()}

        <div className="flex justify-between mt-8">
          <Button variant="outline" onClick={handleBack} disabled={currentStep === 0}>
            <ArrowLeft className="w-4 h-4 mr-2" />
            ย้อนกลับ
          </Button>
          {currentStep < steps.length - 1 && (
            <Button onClick={handleNext} className="bg-blue-600 hover:bg-blue-700">
              ถัดไป
              <ArrowRight className="w-4 h-4 ml-2" />
            </Button>
          )}
        </div>
      </div>
    </MainLayout>
  );
}
