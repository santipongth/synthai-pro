'use client';

import React, { useState } from 'react';
import { cn } from '@/lib/utils';
import { Button } from '@/components/ui/button';
import { Textarea } from '@/components/ui/textarea';
import { Badge } from '@/components/ui/badge';
import {
  Check,
  X,
  Edit3,
  MessageSquare,
  ThumbsUp,
  ThumbsDown,
  Flag,
  SkipForward,
  Save,
  RotateCcw,
  Sparkles,
} from 'lucide-react';
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogDescription,
} from '@/components/ui/dialog';

interface ReviewActionsProps {
  onApprove?: (feedback?: string) => void;
  onReject?: (reason: string) => void;
  onEdit?: (editedContent: string) => void;
  onSkip?: () => void;
  onFlag?: (reason: string) => void;
  className?: string;
  disabled?: boolean;
}

export function ReviewActions({
  onApprove,
  onReject,
  onEdit,
  onSkip,
  onFlag,
  className,
  disabled = false,
}: ReviewActionsProps) {
  const [showRejectDialog, setShowRejectDialog] = useState(false);
  const [showFlagDialog, setShowFlagDialog] = useState(false);
  const [showEditDialog, setShowEditDialog] = useState(false);
  const [feedback, setFeedback] = useState('');
  const [rejectReason, setRejectReason] = useState('');
  const [flagReason, setFlagReason] = useState('');
  const [editedContent, setEditedContent] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);

  const handleApprove = async () => {
    setIsSubmitting(true);
    await onApprove?.(feedback);
    setIsSubmitting(false);
    setFeedback('');
  };

  const handleReject = async () => {
    if (!rejectReason.trim()) return;
    setIsSubmitting(true);
    await onReject?.(rejectReason);
    setIsSubmitting(false);
    setRejectReason('');
    setShowRejectDialog(false);
  };

  const handleFlag = async () => {
    if (!flagReason.trim()) return;
    setIsSubmitting(true);
    await onFlag?.(flagReason);
    setIsSubmitting(false);
    setFlagReason('');
    setShowFlagDialog(false);
  };

  const handleEdit = async () => {
    setIsSubmitting(true);
    await onEdit?.(editedContent);
    setIsSubmitting(false);
    setShowEditDialog(false);
  };

  const quickRejectReasons = [
    'เนื้อหาไม่ถูกต้อง',
    'คำตอบไม่สมบูรณ์',
    'ภาษาไม่เหมาะสม',
    'ไม่ตรงกับคำถาม',
    'มีอคติ',
  ];

  const quickFlagReasons = [
    'เนื้อหาอันตราย',
    'ละเมิดลิขสิทธิ์',
    'ข้อมูลส่วนบุคคล',
    'สแปม',
    'อื่น ๆ',
  ];

  return (
    <div className={cn('space-y-4', className)}>
      {/* Quick Feedback */}
      <div className="flex flex-wrap gap-2">
        <span className="text-sm text-gray-500">ตอบกลับด่วน:</span>
        {['ดีมาก', 'ต้องแก้ไข', 'ไม่เหมาะสม'].map((tag) => (
          <button
            key={tag}
            onClick={() => setFeedback(tag)}
            className={cn(
              'px-2 py-1 rounded-full text-xs transition-colors border',
              feedback === tag
                ? 'bg-blue-50 text-blue-600 border-blue-200'
                : 'bg-gray-50 text-gray-500 border-gray-200 hover:bg-gray-100'
            )}
          >
            {tag}
          </button>
        ))}
      </div>

      {/* Feedback Input */}
      <Textarea
        placeholder="เพิ่มความคิดเห็น (optional)..."
        value={feedback}
        onChange={(e) => setFeedback(e.target.value)}
        className="min-h-[80px]"
      />

      {/* Action Buttons */}
      <div className="flex flex-wrap items-center gap-2">
        <Button
          onClick={handleApprove}
          disabled={disabled || isSubmitting}
          className="bg-emerald-600 hover:bg-emerald-700 text-white"
        >
          <Check className="w-4 h-4 mr-2" />
          อนุมัติ
        </Button>

        <Button
          variant="outline"
          onClick={() => setShowEditDialog(true)}
          disabled={disabled || isSubmitting}
        >
          <Edit3 className="w-4 h-4 mr-2" />
          แก้ไข
        </Button>

        <Button
          variant="outline"
          onClick={() => setShowRejectDialog(true)}
          disabled={disabled || isSubmitting}
          className="border-red-200 text-red-600 hover:bg-red-50 hover:border-red-300"
        >
          <X className="w-4 h-4 mr-2" />
          ปฏิเสธ
        </Button>

        <Button
          variant="ghost"
          onClick={() => setShowFlagDialog(true)}
          disabled={disabled || isSubmitting}
          className="text-gray-600 hover:text-amber-600 hover:bg-amber-50"
        >
          <Flag className="w-4 h-4 mr-2" />
          รายงาน
        </Button>

        <Button
          variant="ghost"
          onClick={onSkip}
          disabled={disabled || isSubmitting}
          className="text-gray-600"
        >
          <SkipForward className="w-4 h-4 mr-2" />
          ข้าม
        </Button>
      </div>

      {/* Reject Dialog */}
      <Dialog open={showRejectDialog} onOpenChange={setShowRejectDialog}>
        <DialogContent className="bg-white border-gray-200">
          <DialogHeader>
            <DialogTitle className="text-gray-900 flex items-center gap-2">
              <X className="w-5 h-5 text-red-500" />
              ปฏิเสธรายการ
            </DialogTitle>
            <DialogDescription className="text-gray-500">
              ระบุเหตุผลในการปฏิเสธรายการนี้
            </DialogDescription>
          </DialogHeader>
          <div className="space-y-4">
            <div className="flex flex-wrap gap-2">
              {quickRejectReasons.map((reason) => (
                <button
                  key={reason}
                  onClick={() => setRejectReason(reason)}
                  className={cn(
                    'px-3 py-1.5 rounded-lg text-sm transition-colors border',
                    rejectReason === reason
                      ? 'bg-red-50 text-red-600 border-red-200'
                      : 'bg-gray-50 text-gray-600 border-gray-200 hover:bg-gray-100'
                  )}
                >
                  {reason}
                </button>
              ))}
            </div>
            <Textarea
              placeholder="หรือระบุเหตุผลอื่น..."
              value={rejectReason}
              onChange={(e) => setRejectReason(e.target.value)}
              className="min-h-[100px]"
            />
            <div className="flex justify-end gap-2">
              <Button
                variant="ghost"
                onClick={() => setShowRejectDialog(false)}
              >
                ยกเลิก
              </Button>
              <Button
                onClick={handleReject}
                disabled={!rejectReason.trim() || isSubmitting}
                className="bg-red-600 hover:bg-red-700 text-white"
              >
                ปฏิเสธ
              </Button>
            </div>
          </div>
        </DialogContent>
      </Dialog>

      {/* Flag Dialog */}
      <Dialog open={showFlagDialog} onOpenChange={setShowFlagDialog}>
        <DialogContent className="bg-white border-gray-200">
          <DialogHeader>
            <DialogTitle className="text-gray-900 flex items-center gap-2">
              <Flag className="w-5 h-5 text-amber-500" />
              รายงานปัญหา
            </DialogTitle>
            <DialogDescription className="text-gray-500">
              รายงานรายการที่มีปัญหาเพื่อการตรวจสอบเพิ่มเติม
            </DialogDescription>
          </DialogHeader>
          <div className="space-y-4">
            <div className="flex flex-wrap gap-2">
              {quickFlagReasons.map((reason) => (
                <button
                  key={reason}
                  onClick={() => setFlagReason(reason)}
                  className={cn(
                    'px-3 py-1.5 rounded-lg text-sm transition-colors border',
                    flagReason === reason
                      ? 'bg-amber-50 text-amber-600 border-amber-200'
                      : 'bg-gray-50 text-gray-600 border-gray-200 hover:bg-gray-100'
                  )}
                >
                  {reason}
                </button>
              ))}
            </div>
            <Textarea
              placeholder="รายละเอียดเพิ่มเติม..."
              value={flagReason}
              onChange={(e) => setFlagReason(e.target.value)}
              className="min-h-[100px]"
            />
            <div className="flex justify-end gap-2">
              <Button
                variant="ghost"
                onClick={() => setShowFlagDialog(false)}
              >
                ยกเลิก
              </Button>
              <Button
                onClick={handleFlag}
                disabled={!flagReason.trim() || isSubmitting}
                className="bg-amber-600 hover:bg-amber-700 text-white"
              >
                รายงาน
              </Button>
            </div>
          </div>
        </DialogContent>
      </Dialog>

      {/* Edit Dialog */}
      <Dialog open={showEditDialog} onOpenChange={setShowEditDialog}>
        <DialogContent className="bg-white border-gray-200 max-w-2xl">
          <DialogHeader>
            <DialogTitle className="text-gray-900 flex items-center gap-2">
              <Edit3 className="w-5 h-5 text-blue-500" />
              แก้ไขรายการ
            </DialogTitle>
            <DialogDescription className="text-gray-500">
              แก้ไขเนื้อหาให้ถูกต้องตามที่ต้องการ
            </DialogDescription>
          </DialogHeader>
          <div className="space-y-4">
            <Textarea
              placeholder="แก้ไขเนื้อหาที่นี่..."
              value={editedContent}
              onChange={(e) => setEditedContent(e.target.value)}
              className="min-h-[200px]"
            />
            <div className="flex justify-end gap-2">
              <Button
                variant="ghost"
                onClick={() => setShowEditDialog(false)}
              >
                ยกเลิก
              </Button>
              <Button
                onClick={handleEdit}
                disabled={!editedContent.trim() || isSubmitting}
                className="bg-blue-600 hover:bg-blue-700 text-white"
              >
                <Save className="w-4 h-4 mr-2" />
                บันทึก
              </Button>
            </div>
          </div>
        </DialogContent>
      </Dialog>
    </div>
  );
}
