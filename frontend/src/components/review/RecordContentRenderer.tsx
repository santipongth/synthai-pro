'use client';

import React, { useState } from 'react';
import { cn } from '@/lib/utils';
import { Card } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import {
  ChevronDown,
  ChevronUp,
  Copy,
  Check,
  Code,
  MessageSquare,
  FileText,
  Image as ImageIcon,
} from 'lucide-react';

interface RecordField {
  name: string;
  value: string | object;
  type: 'text' | 'code' | 'json' | 'image' | 'conversation';
}

interface RecordContent {
  id: string;
  fields: RecordField[];
  metadata?: {
    source?: string;
    confidence?: number;
    generatedAt?: string;
    model?: string;
  };
}

interface RecordContentRendererProps {
  record: RecordContent;
  className?: string;
  onCopy?: (content: string) => void;
}

const FieldRenderer = ({
  field,
  onCopy,
}: {
  field: RecordField;
  onCopy?: (content: string) => void;
}) => {
  const [copied, setCopied] = useState(false);
  const [expanded, setExpanded] = useState(true);

  const handleCopy = () => {
    const content =
      typeof field.value === 'object'
        ? JSON.stringify(field.value, null, 2)
        : String(field.value);
    navigator.clipboard.writeText(content);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
    onCopy?.(content);
  };

  const getFieldIcon = (type: string) => {
    switch (type) {
      case 'code':
        return <Code className="w-4 h-4" />;
      case 'conversation':
        return <MessageSquare className="w-4 h-4" />;
      case 'image':
        return <ImageIcon className="w-4 h-4" />;
      default:
        return <FileText className="w-4 h-4" />;
    }
  };

  const renderValue = () => {
    switch (field.type) {
      case 'code':
        return (
          <pre className="p-4 rounded-lg bg-gray-50 border border-gray-200 overflow-x-auto">
            <code className="text-sm font-mono text-blue-700">
              {String(field.value)}
            </code>
          </pre>
        );
      case 'json':
        return (
          <pre className="p-4 rounded-lg bg-gray-50 border border-gray-200 overflow-x-auto">
            <code className="text-sm font-mono text-emerald-700">
              {JSON.stringify(field.value, null, 2)}
            </code>
          </pre>
        );
      case 'conversation':
        const messages = Array.isArray(field.value)
          ? field.value
          : [{ role: 'assistant', content: field.value }];
        return (
          <div className="space-y-3">
            {messages.map((msg: any, idx: number) => (
              <div
                key={idx}
                className={cn(
                  'p-3 rounded-lg',
                  msg.role === 'user'
                    ? 'bg-blue-50 border border-blue-100 ml-8'
                    : 'bg-gray-50 border border-gray-100 mr-8'
                )}
              >
                <div className="flex items-center gap-2 mb-1">
                  <Badge
                    variant={msg.role === 'user' ? 'default' : 'secondary'}
                    className="text-[10px]"
                  >
                    {msg.role === 'user' ? 'ผู้ใช้' : 'ผู้ช่วย'}
                  </Badge>
                </div>
                <p className="text-sm text-gray-800 whitespace-pre-wrap">
                  {msg.content}
                </p>
              </div>
            ))}
          </div>
        );
      case 'image':
        return (
          <div className="p-4 rounded-lg bg-gray-50 border border-gray-200 flex items-center justify-center">
            <div className="text-center">
              <ImageIcon className="w-12 h-12 text-gray-300 mx-auto mb-2" />
              <p className="text-sm text-gray-500">{String(field.value)}</p>
            </div>
          </div>
        );
      default:
        return (
          <p className="p-4 rounded-lg bg-gray-50 border border-gray-100 text-sm text-gray-800 whitespace-pre-wrap">
            {String(field.value)}
          </p>
        );
    }
  };

  return (
    <div className="border border-gray-200 rounded-xl overflow-hidden">
      <button
        onClick={() => setExpanded(!expanded)}
        className="w-full flex items-center justify-between p-3 bg-gray-50 hover:bg-gray-100 transition-colors"
      >
        <div className="flex items-center gap-2">
          <span className="text-gray-400">{getFieldIcon(field.type)}</span>
          <span className="font-medium text-gray-900">{field.name}</span>
          <Badge variant="outline" className="text-[10px]">
            {field.type}
          </Badge>
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={(e) => {
              e.stopPropagation();
              handleCopy();
            }}
            className="p-1.5 rounded hover:bg-gray-200 text-gray-400 hover:text-gray-700 transition-colors"
          >
            {copied ? (
              <Check className="w-4 h-4 text-emerald-500" />
            ) : (
              <Copy className="w-4 h-4" />
            )}
          </button>
          {expanded ? (
            <ChevronUp className="w-4 h-4 text-gray-400" />
          ) : (
            <ChevronDown className="w-4 h-4 text-gray-400" />
          )}
        </div>
      </button>
      {expanded && <div className="p-3">{renderValue()}</div>}
    </div>
  );
};

export function RecordContentRenderer({
  record,
  className,
  onCopy,
}: RecordContentRendererProps) {
  return (
    <Card className={cn('overflow-hidden', className)}>
      {/* Metadata */}
      {record.metadata && (
        <div className="px-4 py-3 bg-gray-50 border-b border-gray-100">
          <div className="flex flex-wrap items-center gap-4 text-xs text-gray-500">
            {record.metadata.source && (
              <span>แหล่งที่มา: <span className="text-gray-700 font-medium">{record.metadata.source}</span></span>
            )}
            {record.metadata.model && (
              <span>โมเดล: <span className="text-gray-700 font-medium">{record.metadata.model}</span></span>
            )}
            {record.metadata.confidence && (
              <span>
                ความมั่นใจ: <span className="text-gray-700 font-medium">{(record.metadata.confidence * 100).toFixed(1)}%</span>
              </span>
            )}
            {record.metadata.generatedAt && (
              <span>สร้างเมื่อ: <span className="text-gray-700 font-medium">{record.metadata.generatedAt}</span></span>
            )}
          </div>
        </div>
      )}

      {/* Fields */}
      <div className="p-4 space-y-3">
        {record.fields.map((field, index) => (
          <FieldRenderer key={index} field={field} onCopy={onCopy} />
        ))}
      </div>
    </Card>
  );
}

// Example record for testing
export const exampleRecord: RecordContent = {
  id: '1',
  fields: [
    {
      name: 'instruction',
      value: 'อธิบายหลักการทำงานของ Machine Learning แบบง่าย ๆ',
      type: 'text',
    },
    {
      name: 'input',
      value: '',
      type: 'text',
    },
    {
      name: 'output',
      value:
        'Machine Learning หรือ การเรียนรู้ของเครื่อง คือ วิธีการที่ทำให้คอมพิวเตอร์สามารถเรียนรู้จากข้อมูลได้โดยไม่ต้องถูกโปรแกรมอย่างชัดเจน\n\nหลักการทำงานพื้นฐาน:\n1. รวบรวมข้อมูล - เก็บข้อมูลที่เกี่ยวข้อง\n2. ฝึกสอนโมเดล - ให้โมเดลเรียนรู้รูปแบบจากข้อมูล\n3. ทดสอบ - ตรวจสอบความแม่นยำ\n4. ใช้งานจริง - นำโมเดลไปใช้กับข้อมูลใหม่',
      type: 'text',
    },
    {
      name: 'metadata',
      value: {
        difficulty: 'beginner',
        category: 'education',
        language: 'th',
      },
      type: 'json',
    },
  ],
  metadata: {
    source: 'AI Generated',
    confidence: 0.92,
    generatedAt: '2024-01-15 10:30:00',
    model: 'GPT-4o',
  },
};
