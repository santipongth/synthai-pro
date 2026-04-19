'use client';

import React, { useState } from 'react';
import { cn } from '@/lib/utils';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Textarea } from '@/components/ui/textarea';
import { Badge } from '@/components/ui/badge';
import { Progress } from '@/components/ui/progress';
import {
  Sparkles,
  Wand2,
  Copy,
  Check,
  RotateCcw,
  Lightbulb,
  Target,
} from 'lucide-react';

interface PromptEnhancerProps {
  initialPrompt?: string;
  onEnhance?: (enhancedPrompt: string) => void;
  className?: string;
}

interface EnhancementSuggestion {
  id: string;
  type: 'clarity' | 'specificity' | 'context' | 'examples';
  title: string;
  description: string;
  improvement: string;
}

const mockSuggestions: EnhancementSuggestion[] = [
  {
    id: '1',
    type: 'clarity',
    title: 'เพิ่มความชัดเจน',
    description: 'เพิ่มคำอธิบายให้ชัดเจนขึ้น',
    improvement: 'ระบุบทบาทและรูปแบบการตอบให้ชัดเจน',
  },
  {
    id: '2',
    type: 'specificity',
    title: 'เพิ่มรายละเอียด',
    description: 'ระบุขอบเขตและเงื่อนไข',
    improvement: 'เพิ่มตัวอย่างที่เฉพาะเจาะจง',
  },
  {
    id: '3',
    type: 'context',
    title: 'เพิ่มบริบท',
    description: 'ให้ข้อมูลเพิ่มเติม',
    improvement: 'อธิบายสถานการณ์หรือกลุ่มเป้าหมาย',
  },
];

const promptTemplates = [
  {
    id: 'qa',
    label: 'คำถาม-คำตอบ',
    template: `คุณเป็นผู้เชี่ยวชาญด้าน [หัวข้อ]

จงตอบคำถามต่อไปนี้อย่างละเอียดและครบถ้วน:
- ให้คำตอบที่ถูกต้องและแม่นยำ
- อธิบายเหตุผลประกอบ
- ให้ตัวอย่างประกอบหากเหมาะสม

คำถาม: [ใส่คำถาม]`,
  },
  {
    id: 'classification',
    label: 'จำแนกประเภท',
    template: `จงจำแนกข้อความต่อไปนี้เข้าหมวดหมู่: [หมวดหมู่]

ข้อความ: [ใส่ข้อความ]

ให้ตอบในรูปแบบ:
- หมวดหมู่: [ชื่อหมวดหมู่]
- ความมั่นใจ: [ระดับความมั่นใจ]
- เหตุผล: [เหตุผลประกอบ]`,
  },
  {
    id: 'summarization',
    label: 'สรุปเนื้อหา',
    template: `จงสรุปเนื้อหาต่อไปนี้:

[ใส่เนื้อหา]

รูปแบบการสรุป:
- ประเด็นหลัก (3-5 ข้อ)
- รายละเอียดสำคัญ
- ข้อควรระวังหรือข้อจำกัด (ถ้ามี)`,
  },
];

export function PromptEnhancer({ initialPrompt = '', onEnhance, className }: PromptEnhancerProps) {
  const [prompt, setPrompt] = useState(initialPrompt);
  const [enhancedPrompt, setEnhancedPrompt] = useState('');
  const [isEnhancing, setIsEnhancing] = useState(false);
  const [copied, setCopied] = useState(false);
  const [qualityScore, setQualityScore] = useState<number | null>(null);

  const enhancePrompt = async () => {
    if (!prompt.trim()) return;
    setIsEnhancing(true);
    await new Promise((resolve) => setTimeout(resolve, 1500));
    const enhanced = `คุณเป็นผู้เชี่ยวชาญที่มีความรู้ลึกซึ้งในด้านที่เกี่ยวข้อง

${prompt}

ข้อกำหนดในการตอบ:
- ให้คำตอบที่ถูกต้อง แม่นยำ และครบถ้วน
- อธิบายเหตุผลประกอบอย่างชัดเจน
- ใช้ภาษาที่เหมาะสมกับกลุ่มเป้าหมาย
- ให้ตัวอย่างประกอบเมื่อจำเป็น
- ระบุข้อจำกัดหรือข้อควรระวัง (ถ้ามี)`;
    setEnhancedPrompt(enhanced);
    setQualityScore(85);
    setIsEnhancing(false);
    onEnhance?.(enhanced);
  };

  const copyEnhanced = () => {
    navigator.clipboard.writeText(enhancedPrompt);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const applyTemplate = (template: string) => {
    setPrompt(template);
  };

  const reset = () => {
    setPrompt('');
    setEnhancedPrompt('');
    setQualityScore(null);
  };

  return (
    <Card className={cn('overflow-hidden', className)}>
      <CardHeader className="pb-3">
        <CardTitle className="text-lg flex items-center gap-2">
          <Wand2 className="w-5 h-5 text-blue-500" />
          ปรับปรุง Prompt
        </CardTitle>
        <CardDescription>
          ปรับปรุง prompt ของคุณให้มีประสิทธิภาพมากขึ้นด้วย AI
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        {/* Templates */}
        <div className="flex flex-wrap gap-2">
          <span className="text-sm text-gray-500 mr-2">เทมเพลต:</span>
          {promptTemplates.map((template) => (
            <button
              key={template.id}
              onClick={() => applyTemplate(template.template)}
              className="px-3 py-1 rounded-full text-xs bg-gray-100 text-gray-600 hover:bg-blue-50 hover:text-blue-600 transition-colors border border-gray-200"
            >
              {template.label}
            </button>
          ))}
        </div>

        {/* Original Prompt */}
        <div className="space-y-2">
          <div className="flex items-center justify-between">
            <label className="text-sm font-medium text-gray-700">
              Prompt ต้นฉบับ
            </label>
            {prompt && (
              <button
                onClick={reset}
                className="text-xs text-gray-400 hover:text-gray-600 flex items-center gap-1"
              >
                <RotateCcw className="w-3 h-3" />
                เริ่มใหม่
              </button>
            )}
          </div>
          <Textarea
            placeholder="ใส่ prompt ของคุณที่นี่..."
            value={prompt}
            onChange={(e) => setPrompt(e.target.value)}
            className="min-h-[120px]"
          />
        </div>

        {/* Enhance Button */}
        <Button
          onClick={enhancePrompt}
          disabled={!prompt.trim() || isEnhancing}
          className="w-full bg-blue-600 hover:bg-blue-700"
        >
          {isEnhancing ? (
            <>
              <Sparkles className="w-4 h-4 mr-2 animate-pulse" />
              กำลังปรับปรุง...
            </>
          ) : (
            <>
              <Wand2 className="w-4 h-4 mr-2" />
              ปรับปรุง Prompt
            </>
          )}
        </Button>

        {/* Enhanced Result */}
        {enhancedPrompt && (
          <div className="space-y-3 pt-4 border-t border-gray-100">
            {/* Quality Score */}
            {qualityScore && (
              <div className="p-3 rounded-lg bg-gray-50 border border-gray-100">
                <div className="flex items-center justify-between mb-2">
                  <span className="text-sm text-gray-500 flex items-center gap-1">
                    <Target className="w-4 h-4" />
                    คะแนนคุณภาพ
                  </span>
                  <span className="text-lg font-bold text-blue-600">
                    {qualityScore}/100
                  </span>
                </div>
                <Progress value={qualityScore} variant={qualityScore >= 80 ? 'success' : qualityScore >= 60 ? 'warning' : 'default'} size="sm" />
              </div>
            )}

            {/* Suggestions */}
            <div className="space-y-2">
              <span className="text-sm text-gray-500 flex items-center gap-1">
                <Lightbulb className="w-4 h-4" />
                คำแนะนำการปรับปรุง
              </span>
              <div className="space-y-2">
                {mockSuggestions.map((suggestion) => (
                  <div
                    key={suggestion.id}
                    className="p-2 rounded-lg bg-gray-50 border border-gray-100 text-sm"
                  >
                    <div className="flex items-center gap-2">
                      <Badge variant="info" className="text-[10px]">
                        {suggestion.type}
                      </Badge>
                      <span className="font-medium text-gray-900">
                        {suggestion.title}
                      </span>
                    </div>
                    <p className="text-gray-500 mt-1">{suggestion.description}</p>
                  </div>
                ))}
              </div>
            </div>

            {/* Enhanced Prompt Output */}
            <div className="space-y-2">
              <div className="flex items-center justify-between">
                <label className="text-sm font-medium text-gray-700 flex items-center gap-1">
                  <Sparkles className="w-4 h-4 text-blue-500" />
                  Prompt ที่ปรับปรุงแล้ว
                </label>
                <Button
                  variant="ghost"
                  size="sm"
                  className="text-blue-600 hover:text-blue-700 hover:bg-blue-50"
                  onClick={copyEnhanced}
                >
                  {copied ? (
                    <Check className="w-4 h-4 mr-1" />
                  ) : (
                    <Copy className="w-4 h-4 mr-1" />
                  )}
                  {copied ? 'คัดลอกแล้ว' : 'คัดลอก'}
                </Button>
              </div>
              <div className="p-4 rounded-xl bg-gray-50 border border-gray-200">
                <pre className="text-sm text-gray-800 whitespace-pre-wrap font-sans">
                  {enhancedPrompt}
                </pre>
              </div>
            </div>
          </div>
        )}
      </CardContent>
    </Card>
  );
}
