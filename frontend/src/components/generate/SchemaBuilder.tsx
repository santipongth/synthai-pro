'use client';

import React, { useState } from 'react';
import { cn } from '@/lib/utils';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import {
  Plus,
  Trash2,
  GripVertical,
  Code,
  FileJson,
  Check,
  Copy,
} from 'lucide-react';

interface SchemaField {
  id: string;
  name: string;
  type: 'string' | 'number' | 'boolean' | 'array' | 'object';
  description: string;
  required: boolean;
  example?: string;
}

interface SchemaBuilderProps {
  onChange?: (fields: SchemaField[]) => void;
  initialFields?: SchemaField[];
  className?: string;
}

const fieldTypes = [
  { value: 'string', label: 'ข้อความ (String)' },
  { value: 'number', label: 'ตัวเลข (Number)' },
  { value: 'boolean', label: 'ค่าความจริง (Boolean)' },
  { value: 'array', label: 'อาร์เรย์ (Array)' },
  { value: 'object', label: 'อ็อบเจกต์ (Object)' },
];

export function SchemaBuilder({ onChange, initialFields = [], className }: SchemaBuilderProps) {
  const [fields, setFields] = useState<SchemaField[]>(
    initialFields.length > 0
      ? initialFields
      : [
          { id: '1', name: 'instruction', type: 'string', description: 'คำสั่งหรือคำถาม', required: true, example: 'อธิบายเรื่อง Machine Learning' },
          { id: '2', name: 'input', type: 'string', description: 'ข้อมูลนำเข้า (ถ้ามี)', required: false, example: '' },
          { id: '3', name: 'output', type: 'string', description: 'คำตอบที่ต้องการ', required: true, example: 'Machine Learning คือ...' },
        ]
  );
  const [showPreview, setShowPreview] = useState(false);
  const [copied, setCopied] = useState(false);

  const addField = () => {
    const newField: SchemaField = {
      id: Date.now().toString(),
      name: '',
      type: 'string',
      description: '',
      required: true,
      example: '',
    };
    const updated = [...fields, newField];
    setFields(updated);
    onChange?.(updated);
  };

  const updateField = (id: string, updates: Partial<SchemaField>) => {
    const updated = fields.map((f) => f.id === id ? { ...f, ...updates } : f);
    setFields(updated);
    onChange?.(updated);
  };

  const removeField = (id: string) => {
    const updated = fields.filter((f) => f.id !== id);
    setFields(updated);
    onChange?.(updated);
  };

  const generateJSONSchema = () => {
    const properties: Record<string, any> = {};
    const required: string[] = [];
    fields.forEach((field) => {
      properties[field.name] = { type: field.type, description: field.description, example: field.example };
      if (field.required) required.push(field.name);
    });
    return { type: 'object', properties, required };
  };

  const copySchema = () => {
    navigator.clipboard.writeText(JSON.stringify(generateJSONSchema(), null, 2));
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <Card className={cn('overflow-hidden', className)}>
      <CardHeader className="flex flex-row items-center justify-between pb-3">
        <CardTitle className="text-lg flex items-center gap-2">
          <Code className="w-5 h-5 text-blue-500" />
          สร้าง Schema
        </CardTitle>
        <div className="flex items-center gap-2">
          <Button
            variant="ghost"
            size="sm"
            className={cn(
              'text-gray-500 hover:text-gray-900',
              showPreview && 'text-blue-600'
            )}
            onClick={() => setShowPreview(!showPreview)}
          >
            <FileJson className="w-4 h-4 mr-1" />
            {showPreview ? 'ซ่อน JSON' : 'ดู JSON'}
          </Button>
          <Button variant="outline" size="sm" onClick={addField}>
            <Plus className="w-4 h-4 mr-1" />
            เพิ่มฟิลด์
          </Button>
        </div>
      </CardHeader>
      <CardContent>
        <div className="space-y-3">
          {fields.map((field) => (
            <div
              key={field.id}
              className="flex items-start gap-3 p-3 rounded-xl bg-gray-50 border border-gray-200 group hover:border-gray-300 transition-colors"
            >
              <div className="pt-2 text-gray-400 cursor-move">
                <GripVertical className="w-4 h-4" />
              </div>
              <div className="flex-1 grid grid-cols-12 gap-3">
                <div className="col-span-3">
                  <Input
                    placeholder="ชื่อฟิลด์"
                    value={field.name}
                    onChange={(e) => updateField(field.id, { name: e.target.value })}
                    className="h-9"
                  />
                </div>
                <div className="col-span-3">
                  <Select
                    value={field.type}
                    onValueChange={(value: any) => updateField(field.id, { type: value })}
                  >
                    <SelectTrigger className="h-9">
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent className="bg-white border-gray-200">
                      {fieldTypes.map((type) => (
                        <SelectItem key={type.value} value={type.value} className="text-gray-900">
                          {type.label}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>
                <div className="col-span-4">
                  <Input
                    placeholder="คำอธิบาย"
                    value={field.description}
                    onChange={(e) => updateField(field.id, { description: e.target.value })}
                    className="h-9"
                  />
                </div>
                <div className="col-span-2 flex items-center gap-2">
                  <button
                    onClick={() => updateField(field.id, { required: !field.required })}
                    className={cn(
                      'px-2 py-1 rounded text-xs font-medium transition-colors',
                      field.required
                        ? 'bg-blue-50 text-blue-600'
                        : 'bg-gray-100 text-gray-500'
                    )}
                  >
                    {field.required ? 'จำเป็น' : 'ไม่จำเป็น'}
                  </button>
                </div>
              </div>
              <Button
                variant="ghost"
                size="icon"
                className="opacity-0 group-hover:opacity-100 text-gray-400 hover:text-red-500"
                onClick={() => removeField(field.id)}
              >
                <Trash2 className="w-4 h-4" />
              </Button>
            </div>
          ))}
        </div>

        {showPreview && (
          <div className="mt-4 p-4 rounded-xl bg-gray-50 border border-gray-200">
            <div className="flex items-center justify-between mb-2">
              <span className="text-sm text-gray-500">JSON Schema Preview</span>
              <Button
                variant="ghost"
                size="sm"
                className="text-blue-600 hover:text-blue-700 hover:bg-blue-50"
                onClick={copySchema}
              >
                {copied ? (
                  <Check className="w-4 h-4 mr-1" />
                ) : (
                  <Copy className="w-4 h-4 mr-1" />
                )}
                {copied ? 'คัดลอกแล้ว' : 'คัดลอก'}
              </Button>
            </div>
            <pre className="text-xs text-gray-800 overflow-auto max-h-48">
              {JSON.stringify(generateJSONSchema(), null, 2)}
            </pre>
          </div>
        )}
      </CardContent>
    </Card>
  );
}
