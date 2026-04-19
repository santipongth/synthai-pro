'use client';

import React, { useCallback, useState } from 'react';
import { cn } from '@/lib/utils';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Progress } from '@/components/ui/progress';
import {
  Upload,
  FileText,
  X,
  Check,
  FileJson,
  FileSpreadsheet,
  FileCode,
  AlertCircle,
  Eye,
  Trash2,
} from 'lucide-react';

interface UploadedFile {
  id: string;
  name: string;
  size: number;
  type: string;
  progress: number;
  status: 'uploading' | 'completed' | 'error';
  content?: string;
}

interface KnowledgeUploaderProps {
  onFilesChange?: (files: UploadedFile[]) => void;
  className?: string;
  maxFiles?: number;
  acceptedTypes?: string[];
}

const acceptedFileTypes = {
  'application/json': { icon: FileJson, label: 'JSON' },
  'text/csv': { icon: FileSpreadsheet, label: 'CSV' },
  'text/plain': { icon: FileText, label: 'TXT' },
  'application/pdf': { icon: FileText, label: 'PDF' },
  'text/markdown': { icon: FileCode, label: 'MD' },
};

export function KnowledgeUploader({
  onFilesChange,
  className,
  maxFiles = 10,
  acceptedTypes = ['.json', '.csv', '.txt', '.pdf', '.md'],
}: KnowledgeUploaderProps) {
  const [files, setFiles] = useState<UploadedFile[]>([]);
  const [isDragging, setIsDragging] = useState(false);
  const [previewFile, setPreviewFile] = useState<UploadedFile | null>(null);

  const handleDragOver = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(true);
  }, []);

  const handleDragLeave = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(false);
  }, []);

  const handleDrop = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(false);
    const droppedFiles = Array.from(e.dataTransfer.files);
    handleFiles(droppedFiles);
  }, []);

  const handleFileInput = useCallback((e: React.ChangeEvent<HTMLInputElement>) => {
    const selectedFiles = Array.from(e.target.files || []);
    handleFiles(selectedFiles);
  }, []);

  const handleFiles = (newFiles: File[]) => {
    if (files.length + newFiles.length > maxFiles) {
      alert(`สามารถอัปโหลดได้สูงสุด ${maxFiles} ไฟล์`);
      return;
    }
    const uploadedFiles: UploadedFile[] = newFiles.map((file) => ({
      id: Math.random().toString(36).substring(7),
      name: file.name,
      size: file.size,
      type: file.type,
      progress: 0,
      status: 'uploading',
    }));
    const updatedFiles = [...files, ...uploadedFiles];
    setFiles(updatedFiles);
    onFilesChange?.(updatedFiles);
    uploadedFiles.forEach((file) => simulateUpload(file.id));
  };

  const simulateUpload = (fileId: string) => {
    let progress = 0;
    const interval = setInterval(() => {
      progress += Math.random() * 20;
      if (progress >= 100) {
        progress = 100;
        clearInterval(interval);
        updateFileStatus(fileId, 'completed');
      } else {
        updateFileProgress(fileId, progress);
      }
    }, 300);
  };

  const updateFileProgress = (fileId: string, progress: number) => {
    setFiles((prev) => {
      const updated = prev.map((f) => f.id === fileId ? { ...f, progress } : f);
      onFilesChange?.(updated);
      return updated;
    });
  };

  const updateFileStatus = (fileId: string, status: UploadedFile['status']) => {
    setFiles((prev) => {
      const updated = prev.map((f) =>
        f.id === fileId ? { ...f, status, progress: status === 'completed' ? 100 : f.progress } : f
      );
      onFilesChange?.(updated);
      return updated;
    });
  };

  const removeFile = (fileId: string) => {
    const updated = files.filter((f) => f.id !== fileId);
    setFiles(updated);
    onFilesChange?.(updated);
    if (previewFile?.id === fileId) setPreviewFile(null);
  };

  const formatFileSize = (bytes: number) => {
    if (bytes === 0) return '0 B';
    const k = 1024;
    const sizes = ['B', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
  };

  const getFileIcon = (type: string) => {
    const config = acceptedFileTypes[type as keyof typeof acceptedFileTypes];
    const Icon = config?.icon || FileText;
    return <Icon className="w-5 h-5 text-blue-600" />;
  };

  return (
    <Card className={cn('overflow-hidden', className)}>
      <CardHeader className="pb-3">
        <CardTitle className="text-lg flex items-center gap-2">
          <FileText className="w-5 h-5 text-blue-500" />
          อัปโหลดข้อมูลความรู้
        </CardTitle>
        <CardDescription>
          อัปโหลดไฟล์เพื่อใช้เป็นข้อมูลอ้างอิงในการสร้างชุดข้อมูล
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        {/* Drop Zone */}
        <div
          onDragOver={handleDragOver}
          onDragLeave={handleDragLeave}
          onDrop={handleDrop}
          className={cn(
            'border-2 border-dashed rounded-xl p-8 text-center transition-all',
            isDragging
              ? 'border-blue-400 bg-blue-50'
              : 'border-gray-300 hover:border-gray-400 hover:bg-gray-50'
          )}
        >
          <div className="flex flex-col items-center gap-3">
            <div className="w-12 h-12 rounded-full bg-blue-100 flex items-center justify-center">
              <Upload className="w-6 h-6 text-blue-600" />
            </div>
            <div>
              <p className="text-gray-900 font-medium">
                ลากไฟล์มาวางที่นี่ หรือคลิกเพื่อเลือกไฟล์
              </p>
              <p className="text-sm text-gray-500 mt-1">
                รองรับไฟล์ {acceptedTypes.join(', ')} (สูงสุด {maxFiles} ไฟล์)
              </p>
            </div>
            <input
              type="file"
              multiple
              accept={acceptedTypes.join(',')}
              onChange={handleFileInput}
              className="hidden"
              id="file-upload"
            />
            <label htmlFor="file-upload">
              <Button variant="outline" className="cursor-pointer" asChild>
                <span>เลือกไฟล์</span>
              </Button>
            </label>
          </div>
        </div>

        {/* File List */}
        {files.length > 0 && (
          <div className="space-y-2">
            <div className="flex items-center justify-between">
              <span className="text-sm font-medium text-gray-700">
                ไฟล์ที่อัปโหลด ({files.length})
              </span>
              <Button
                variant="ghost"
                size="sm"
                className="text-red-500 hover:text-red-600 hover:bg-red-50"
                onClick={() => { setFiles([]); onFilesChange?.([]); }}
              >
                <Trash2 className="w-4 h-4 mr-1" />
                ลบทั้งหมด
              </Button>
            </div>
            <div className="space-y-2 max-h-64 overflow-y-auto">
              {files.map((file) => (
                <div
                  key={file.id}
                  className="flex items-center gap-3 p-3 rounded-xl bg-gray-50 border border-gray-200 group"
                >
                  <div className="w-10 h-10 rounded-lg bg-blue-100 flex items-center justify-center flex-shrink-0">
                    {getFileIcon(file.type)}
                  </div>
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2">
                      <p className="text-sm font-medium text-gray-900 truncate">
                        {file.name}
                      </p>
                      {file.status === 'completed' && (
                        <Check className="w-4 h-4 text-emerald-500" />
                      )}
                      {file.status === 'error' && (
                        <AlertCircle className="w-4 h-4 text-red-500" />
                      )}
                    </div>
                    <div className="flex items-center gap-2 mt-1">
                      <span className="text-xs text-gray-500">
                        {formatFileSize(file.size)}
                      </span>
                      {file.status === 'uploading' && (
                        <span className="text-xs text-blue-600">
                          {Math.round(file.progress)}%
                        </span>
                      )}
                    </div>
                    {file.status === 'uploading' && (
                      <Progress value={file.progress} size="sm" className="mt-2" />
                    )}
                  </div>
                  <div className="flex items-center gap-1 opacity-0 group-hover:opacity-100 transition-opacity">
                    <Button
                      variant="ghost"
                      size="icon"
                      className="h-8 w-8 text-gray-400 hover:text-gray-700"
                      onClick={() => setPreviewFile(file)}
                    >
                      <Eye className="w-4 h-4" />
                    </Button>
                    <Button
                      variant="ghost"
                      size="icon"
                      className="h-8 w-8 text-gray-400 hover:text-red-500"
                      onClick={() => removeFile(file.id)}
                    >
                      <X className="w-4 h-4" />
                    </Button>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* File Preview Modal */}
        {previewFile && (
          <div className="fixed inset-0 z-50 flex items-center justify-center bg-gray-900/80 backdrop-blur-sm">
            <div className="w-full max-w-2xl max-h-[80vh] bg-white rounded-2xl border border-gray-200 shadow-xl overflow-hidden">
              <div className="flex items-center justify-between p-4 border-b border-gray-200">
                <div className="flex items-center gap-3">
                  {getFileIcon(previewFile.type)}
                  <span className="font-medium text-gray-900">{previewFile.name}</span>
                </div>
                <Button
                  variant="ghost"
                  size="icon"
                  onClick={() => setPreviewFile(null)}
                >
                  <X className="w-5 h-5" />
                </Button>
              </div>
              <div className="p-4 overflow-auto max-h-[60vh]">
                <pre className="text-sm text-gray-700">
                  {previewFile.content || 'ไม่สามารถแสดงตัวอย่างไฟล์นี้ได้'}
                </pre>
              </div>
            </div>
          </div>
        )}
      </CardContent>
    </Card>
  );
}
