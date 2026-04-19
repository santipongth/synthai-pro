'use client';

import React, { useState } from 'react';
import { cn } from '@/lib/utils';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Progress } from '@/components/ui/progress';
import {
  Brain,
  CheckSquare,
  Square,
  Sparkles,
  Zap,
  Shield,
  Globe,
  Cpu,
  ChevronDown,
  ChevronUp,
  Info,
} from 'lucide-react';
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from '@/components/ui/tooltip';

interface AIModel {
  id: string;
  name: string;
  provider: string;
  description: string;
  capabilities: string[];
  maxTokens: number;
  pricePer1K: number;
  latency: 'low' | 'medium' | 'high';
  quality: number;
  recommended?: boolean;
  features: {
    multimodal: boolean;
    functionCalling: boolean;
    jsonMode: boolean;
    streaming: boolean;
  };
}

// Model IDs must match what the backend LLM providers accept
const models: AIModel[] = [
  {
    id: 'gpt-4o',
    name: 'GPT-4o',
    provider: 'OpenAI',
    description: 'โมเดลที่ดีที่สุดสำหรับงานซับซ้อน',
    capabilities: ['ข้อความ', 'รูปภาพ', 'โค้ด'],
    maxTokens: 128000,
    pricePer1K: 0.005,
    latency: 'medium',
    quality: 95,
    recommended: true,
    features: { multimodal: true, functionCalling: true, jsonMode: true, streaming: true },
  },
  {
    id: 'gpt-4o-mini',
    name: 'GPT-4o Mini',
    provider: 'OpenAI',
    description: 'เร็วและประหยัด สำหรับงานทั่วไป',
    capabilities: ['ข้อความ', 'รูปภาพ'],
    maxTokens: 128000,
    pricePer1K: 0.00015,
    latency: 'low',
    quality: 85,
    features: { multimodal: true, functionCalling: true, jsonMode: true, streaming: true },
  },
  {
    id: 'claude-3-5-sonnet-20241022',
    name: 'Claude 3.5 Sonnet',
    provider: 'Anthropic',
    description: 'โมเดลที่ดีเยี่ยมสำหรับการเขียนและวิเคราะห์',
    capabilities: ['ข้อความ', 'รูปภาพ', 'เอกสาร'],
    maxTokens: 200000,
    pricePer1K: 0.003,
    latency: 'medium',
    quality: 93,
    features: { multimodal: true, functionCalling: true, jsonMode: true, streaming: true },
  },
  {
    id: 'gemini-1.5-pro',
    name: 'Gemini 1.5 Pro',
    provider: 'Google',
    description: 'รองรับ context ยาวมาก เหมาะสำหรับเอกสารขนาดใหญ่',
    capabilities: ['ข้อความ', 'รูปภาพ', 'วิดีโอ'],
    maxTokens: 1000000,
    pricePer1K: 0.00125,
    latency: 'low',
    quality: 88,
    features: { multimodal: true, functionCalling: true, jsonMode: true, streaming: true },
  },
  {
    id: 'llama3.1:70b',
    name: 'Llama 3.1 70B',
    provider: 'Meta (Ollama)',
    description: 'โมเดลโอเพนซอร์สที่ทรงพลัง รันบน Ollama',
    capabilities: ['ข้อความ', 'โค้ด'],
    maxTokens: 128000,
    pricePer1K: 0.0,
    latency: 'medium',
    quality: 87,
    features: { multimodal: false, functionCalling: true, jsonMode: true, streaming: true },
  },
];

interface ModelSelectorProps {
  selectedModels?: string[];
  onSelect?: (models: string[]) => void;
  className?: string;
}

export function ModelSelector({ selectedModels, onSelect, className }: ModelSelectorProps) {
  const [expandedModel, setExpandedModel] = useState<string | null>(null);
  // Internal state for uncontrolled usage; syncs with prop when provided
  const [internalSelected, setInternalSelected] = useState<string[]>(
    selectedModels ?? ['gpt-4o']
  );

  // Prefer controlled (prop) over internal state
  const selected = selectedModels ?? internalSelected;

  const handleToggle = (modelId: string) => {
    const next = selected.includes(modelId)
      ? selected.filter((id) => id !== modelId)
      : [...selected, modelId];

    setInternalSelected(next);
    onSelect?.(next);
  };

  const getLatencyColor = (latency: string) => {
    switch (latency) {
      case 'low': return 'text-emerald-600';
      case 'medium': return 'text-amber-600';
      case 'high': return 'text-red-500';
      default: return 'text-gray-500';
    }
  };

  const getLatencyLabel = (latency: string) => {
    switch (latency) {
      case 'low': return 'เร็ว';
      case 'medium': return 'ปานกลาง';
      case 'high': return 'ช้า';
      default: return latency;
    }
  };

  return (
    <Card className={cn('overflow-hidden', className)}>
      <CardHeader className="pb-3">
        <div className="flex items-start justify-between">
          <div>
            <CardTitle className="text-lg flex items-center gap-2">
              <Brain className="w-5 h-5 text-blue-500" />
              เลือกโมเดล AI สำหรับ Council
            </CardTitle>
            <CardDescription className="mt-1">
              เลือก 2 โมเดลขึ้นไปเพื่อใช้ระบบ Peer-Review Consensus
            </CardDescription>
          </div>
          <div className="flex items-center gap-2 mt-1">
            {selected.length > 0 && (
              <Badge
                variant={selected.length >= 2 ? 'success' : 'warning'}
                className="text-xs"
              >
                เลือกแล้ว {selected.length} โมเดล
              </Badge>
            )}
          </div>
        </div>

        {/* Council info hint */}
        {selected.length === 1 && (
          <div className="mt-2 flex items-start gap-2 p-2.5 rounded-lg bg-amber-50 border border-amber-200">
            <Info className="w-4 h-4 text-amber-500 mt-0.5 flex-shrink-0" />
            <p className="text-xs text-amber-700">
              เลือกอย่างน้อย 2 โมเดลเพื่อเปิดใช้งาน Peer-Review Consensus
              (ขณะนี้จะใช้โมเดลเดียวโดยไม่มี peer review)
            </p>
          </div>
        )}
        {selected.length === 0 && (
          <div className="mt-2 flex items-start gap-2 p-2.5 rounded-lg bg-blue-50 border border-blue-200">
            <Info className="w-4 h-4 text-blue-500 mt-0.5 flex-shrink-0" />
            <p className="text-xs text-blue-700">
              ไม่เลือกโมเดล — ระบบจะใช้โมเดลที่ตั้งค่าไว้โดยอัตโนมัติตาม API keys ที่มี
            </p>
          </div>
        )}
      </CardHeader>

      <CardContent className="space-y-3">
        {models.map((model) => {
          const isSelected = selected.includes(model.id);
          const isExpanded = expandedModel === model.id;

          return (
            <div
              key={model.id}
              className={cn(
                'rounded-xl border transition-all duration-200',
                isSelected
                  ? 'border-blue-400 bg-blue-50 shadow-sm'
                  : 'border-gray-200 bg-white hover:border-blue-200 hover:bg-gray-50'
              )}
            >
              <button
                onClick={() => handleToggle(model.id)}
                className="w-full p-4 text-left"
              >
                <div className="flex items-start justify-between gap-4">
                  {/* Checkbox indicator */}
                  <div className="mt-0.5 flex-shrink-0">
                    {isSelected ? (
                      <CheckSquare className="w-5 h-5 text-blue-500" />
                    ) : (
                      <Square className="w-5 h-5 text-gray-300" />
                    )}
                  </div>

                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2 mb-1 flex-wrap">
                      <span className="font-medium text-gray-900">{model.name}</span>
                      {model.recommended && (
                        <Badge variant="default" className="text-[10px]">
                          <Sparkles className="w-3 h-3 mr-1" />
                          แนะนำ
                        </Badge>
                      )}
                      {isSelected && (
                        <Badge variant="success" className="text-[10px]">
                          ✓ เลือกแล้ว
                        </Badge>
                      )}
                    </div>
                    <p className="text-sm text-gray-500">{model.description}</p>
                    <div className="flex flex-wrap items-center gap-2 mt-2">
                      <Badge variant="secondary" className="text-[10px]">
                        {model.provider}
                      </Badge>
                      {model.capabilities.map((cap) => (
                        <Badge
                          key={cap}
                          variant="outline"
                          className="text-[10px] border-gray-200"
                        >
                          {cap}
                        </Badge>
                      ))}
                    </div>
                  </div>

                  {/* Expand toggle */}
                  <TooltipProvider>
                    <Tooltip>
                      <TooltipTrigger asChild>
                        <div
                          role="button"
                          onClick={(e) => {
                            e.stopPropagation();
                            setExpandedModel(isExpanded ? null : model.id);
                          }}
                          className="p-1 rounded hover:bg-gray-200 text-gray-400 cursor-pointer flex-shrink-0"
                        >
                          {isExpanded ? (
                            <ChevronUp className="w-4 h-4" />
                          ) : (
                            <ChevronDown className="w-4 h-4" />
                          )}
                        </div>
                      </TooltipTrigger>
                      <TooltipContent>
                        <p>ดูรายละเอียด</p>
                      </TooltipContent>
                    </Tooltip>
                  </TooltipProvider>
                </div>
              </button>

              {/* Expanded Details */}
              {isExpanded && (
                <div className="px-4 pb-4 border-t border-gray-100">
                  <div className="grid grid-cols-2 md:grid-cols-4 gap-4 pt-4">
                    <div>
                      <p className="text-xs text-gray-500 mb-1">คุณภาพ</p>
                      <div className="flex items-center gap-2">
                        <Progress value={model.quality} size="sm" className="flex-1" />
                        <span className="text-sm font-medium text-gray-900">
                          {model.quality}%
                        </span>
                      </div>
                    </div>
                    <div>
                      <p className="text-xs text-gray-500 mb-1">ความเร็ว</p>
                      <span
                        className={cn(
                          'text-sm font-medium flex items-center gap-1',
                          getLatencyColor(model.latency)
                        )}
                      >
                        <Zap className="w-4 h-4" />
                        {getLatencyLabel(model.latency)}
                      </span>
                    </div>
                    <div>
                      <p className="text-xs text-gray-500 mb-1">Max Tokens</p>
                      <span className="text-sm font-medium text-gray-900 flex items-center gap-1">
                        <Cpu className="w-4 h-4 text-gray-400" />
                        {model.maxTokens.toLocaleString()}
                      </span>
                    </div>
                    <div>
                      <p className="text-xs text-gray-500 mb-1">ราคา/1K tokens</p>
                      <span className="text-sm font-medium text-gray-900">
                        {model.pricePer1K === 0 ? 'ฟรี' : `$${model.pricePer1K.toFixed(5)}`}
                      </span>
                    </div>
                  </div>

                  {/* Features */}
                  <div className="mt-4 pt-4 border-t border-gray-100">
                    <p className="text-xs text-gray-500 mb-2">ความสามารถ</p>
                    <div className="flex flex-wrap gap-2">
                      {model.features.multimodal && (
                        <Badge variant="info" className="text-[10px]">
                          <Globe className="w-3 h-3 mr-1" />
                          Multimodal
                        </Badge>
                      )}
                      {model.features.functionCalling && (
                        <Badge variant="info" className="text-[10px]">
                          <Cpu className="w-3 h-3 mr-1" />
                          Function Calling
                        </Badge>
                      )}
                      {model.features.jsonMode && (
                        <Badge variant="info" className="text-[10px]">
                          <Shield className="w-3 h-3 mr-1" />
                          JSON Mode
                        </Badge>
                      )}
                      {model.features.streaming && (
                        <Badge variant="info" className="text-[10px]">
                          <Zap className="w-3 h-3 mr-1" />
                          Streaming
                        </Badge>
                      )}
                    </div>
                  </div>
                </div>
              )}
            </div>
          );
        })}

        {/* Select all / clear */}
        <div className="flex items-center justify-between pt-2 border-t border-gray-100">
          <button
            onClick={() => {
              const allIds = models.map((m) => m.id);
              setInternalSelected(allIds);
              onSelect?.(allIds);
            }}
            className="text-xs text-blue-600 hover:text-blue-800 font-medium"
          >
            เลือกทั้งหมด
          </button>
          <button
            onClick={() => {
              setInternalSelected([]);
              onSelect?.([]);
            }}
            className="text-xs text-gray-400 hover:text-gray-600"
          >
            ล้างการเลือก
          </button>
        </div>
      </CardContent>
    </Card>
  );
}
