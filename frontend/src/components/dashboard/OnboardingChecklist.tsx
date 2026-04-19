"use client";

import { useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { CheckCircle2, Circle, X, ChevronDown, ChevronUp } from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Progress } from "@/components/ui/progress";
import { useRouter } from "next/navigation";
import api from "@/lib/api";

interface OnboardingStep {
  key: string;
  title: string;
  description: string;
  action?: string;
  actionPath?: string;
}

const STEPS: OnboardingStep[] = [
  {
    key: "created_dataset",
    title: "สร้าง Dataset แรก",
    description: "สร้างชุดข้อมูลสังเคราะห์ชุดแรกของคุณ",
    action: "สร้าง Dataset",
    actionPath: "/datasets",
  },
  {
    key: "ran_generation",
    title: "สร้างข้อมูลด้วย AI",
    description: "ลองใช้ LLM Council สร้างข้อมูลสังเคราะห์",
    action: "เริ่มสร้างข้อมูล",
    actionPath: "/generate",
  },
  {
    key: "reviewed_record",
    title: "ตรวจสอบข้อมูล",
    description: "ตรวจสอบและอนุมัติข้อมูลที่สร้างขึ้น",
    action: "ไปตรวจสอบ",
    actionPath: "/review",
  },
  {
    key: "exported_data",
    title: "ส่งออกข้อมูล",
    description: "ส่งออกข้อมูลในรูปแบบที่ต้องการ",
    action: "ส่งออกข้อมูล",
    actionPath: "/datasets",
  },
];

interface OnboardingChecklistProps {
  completedSteps?: Record<string, boolean>;
  onDismiss?: () => void;
}

export function OnboardingChecklist({ completedSteps = {}, onDismiss }: OnboardingChecklistProps) {
  const router = useRouter();
  const queryClient = useQueryClient();
  const [collapsed, setCollapsed] = useState(false);

  const completedCount = STEPS.filter((s) => completedSteps[s.key]).length;
  const progress = Math.round((completedCount / STEPS.length) * 100);

  const markStepMutation = useMutation({
    mutationFn: async (step: string) => {
      return api.patch("/api/v1/users/me/onboarding", { step });
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["user-me"] });
    },
  });

  if (completedCount === STEPS.length) {
    return null; // All done, hide checklist
  }

  return (
    <Card className="bg-white border-gray-200">
      <CardHeader className="pb-2">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <CardTitle className="text-gray-900 text-sm font-medium">
              เริ่มต้นใช้งาน SynthAI Pro
            </CardTitle>
            <span className="text-blue-700 text-xs font-medium bg-blue-100 px-2 py-0.5 rounded-full">
              {completedCount}/{STEPS.length}
            </span>
          </div>
          <div className="flex items-center gap-1">
            <Button
              variant="ghost"
              size="icon"
              className="h-6 w-6 text-gray-400 hover:text-gray-700 hover:bg-white/60"
              onClick={() => setCollapsed(!collapsed)}
            >
              {collapsed ? <ChevronDown className="h-3.5 w-3.5" /> : <ChevronUp className="h-3.5 w-3.5" />}
            </Button>
            {onDismiss && (
              <Button
                variant="ghost"
                size="icon"
                className="h-6 w-6 text-gray-400 hover:text-gray-700 hover:bg-white/60"
                onClick={onDismiss}
              >
                <X className="h-3.5 w-3.5" />
              </Button>
            )}
          </div>
        </div>
        <Progress value={progress} className="h-1.5 bg-blue-100 mt-2" />
      </CardHeader>

      {!collapsed && (
        <CardContent className="pt-0">
          <div className="space-y-2">
            {STEPS.map((step) => {
              const isDone = completedSteps[step.key];
              return (
                <div
                  key={step.key}
                  className={`flex items-center gap-3 p-2 rounded-lg transition-colors ${
                    isDone ? "opacity-60" : "hover:bg-white/70 cursor-pointer"
                  }`}
                  onClick={() => {
                    if (!isDone && step.actionPath) {
                      router.push(step.actionPath);
                    }
                  }}
                >
                  {isDone ? (
                    <CheckCircle2 className="h-4 w-4 text-emerald-500 flex-shrink-0" />
                  ) : (
                    <Circle className="h-4 w-4 text-gray-300 flex-shrink-0" />
                  )}
                  <div className="flex-1 min-w-0">
                    <div className={`text-sm font-medium ${isDone ? "text-gray-400 line-through" : "text-gray-900"}`}>
                      {step.title}
                    </div>
                    <div className="text-xs text-gray-500 truncate">{step.description}</div>
                  </div>
                  {!isDone && step.action && (
                    <span className="text-blue-600 text-xs font-medium whitespace-nowrap">{step.action} →</span>
                  )}
                </div>
              );
            })}
          </div>
        </CardContent>
      )}
    </Card>
  );
}
