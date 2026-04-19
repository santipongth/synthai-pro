'use client';

import React from 'react';
import { cn } from '@/lib/utils';

interface PipelineFlowChartProps {
  activeStage?: 'council' | 'consensus' | 'judge' | 'decision' | null;
  score?: number | null;
  selectedModels?: string[];
  className?: string;
}

function Box({
  children,
  active,
  variant = 'default',
  className,
}: {
  children: React.ReactNode;
  active?: boolean;
  variant?: 'default' | 'success' | 'warning' | 'danger';
  className?: string;
}) {
  const variantCls = {
    default: 'border-gray-200 bg-gray-50 text-gray-700',
    success: 'border-emerald-200 bg-emerald-50 text-emerald-700',
    warning: 'border-amber-200 bg-amber-50 text-amber-700',
    danger: 'border-red-200 bg-red-50 text-red-700',
  }[variant];

  return (
    <div
      className={cn(
        'border rounded-xl px-4 py-2.5 text-sm font-medium text-center transition-all duration-500',
        variantCls,
        active && 'ring-2 ring-blue-400/60 shadow-md scale-105 border-blue-300 bg-blue-50 text-blue-700',
        className
      )}
    >
      {children}
    </div>
  );
}

function Diamond({
  children,
  active,
  className,
}: {
  children: React.ReactNode;
  active?: boolean;
  className?: string;
}) {
  return (
    <div className={cn('flex items-center justify-center', className)}>
      <div
        className="w-24 h-24 flex items-center justify-center relative transition-all duration-500"
        style={{ transform: active ? 'rotate(45deg) scale(1.05)' : 'rotate(45deg)' }}
      >
        <div
          className={cn(
            'absolute inset-0 border border-gray-300 bg-gray-50 rounded-sm transition-all duration-500',
            active && 'border-blue-300 bg-blue-50 shadow-md'
          )}
        />
        <span
          className={cn('text-xs font-semibold text-center leading-tight px-1 relative z-10', active ? 'text-blue-700' : 'text-gray-600')}
          style={{ transform: 'rotate(-45deg)', maxWidth: 72 }}
        >
          {children}
        </span>
      </div>
    </div>
  );
}

function Arrow() {
  return (
    <div className="flex flex-col items-center">
      <div className="w-px h-5 bg-gray-300" />
      <div className="border-t-4 border-l-2 border-r-2 border-t-gray-300 border-l-transparent border-r-transparent" />
    </div>
  );
}

// Short display names for model IDs
const modelShortName = (id: string): string => {
  if (id.startsWith('gpt-4o-mini')) return 'GPT-4o Mini';
  if (id.startsWith('gpt-4o')) return 'GPT-4o';
  if (id.startsWith('claude')) return 'Claude';
  if (id.startsWith('gemini')) return 'Gemini';
  if (id.startsWith('llama')) return 'Llama';
  return id.split('/').pop()?.slice(0, 10) ?? id.slice(0, 10);
};

export function PipelineFlowChart({ activeStage, score, selectedModels, className }: PipelineFlowChartProps) {
  const isActive = (stage: string) => activeStage === stage;

  // Display labels for model boxes — use selected models or fallback placeholders
  const modelLabels: string[] =
    selectedModels && selectedModels.length > 0
      ? selectedModels.map(modelShortName)
      : ['โมเดล 1', 'โมเดล 2'];

  // Width of the fork bar scales with number of models
  const forkWidth = Math.max(200, modelLabels.length * 90);

  return (
    <div className={cn('flex flex-col items-center gap-0 py-4 select-none', className)}>
      {/* Stage 1: LLM Council */}
      <Box active={isActive('council')}>
        🏛 Stage 1: LLM Council
      </Box>

      <Arrow />

      {/* Decision: Create data */}
      <Diamond active={isActive('council')}>
        สร้างข้อมูล
      </Diamond>

      {/* Fork to models */}
      <div className="relative h-12" style={{ width: forkWidth }}>
        <div className="absolute left-1/2 top-0 w-px h-full bg-gray-200" />
        <div className="absolute top-1/2 left-4 right-4 h-px bg-gray-200" />
      </div>

      <div className="flex items-start gap-4 flex-wrap justify-center" style={{ maxWidth: forkWidth + 40 }}>
        {modelLabels.map((label, i) => (
          <div key={i} className="flex flex-col items-center gap-1">
            <div className="w-px h-3 bg-gray-200" />
            <Box active={isActive('council')} className="text-xs px-3 whitespace-nowrap">{label}</Box>
          </div>
        ))}
      </div>

      {/* Converge */}
      <div className="relative h-12" style={{ width: forkWidth }}>
        <div className="absolute left-1/2 top-0 w-px h-full bg-gray-200" />
        <div className="absolute top-0 left-4 right-4 h-px bg-gray-200" />
      </div>

      {/* Consensus Engine */}
      <Box active={isActive('consensus')}>
        ⚙️ Consensus Engine
      </Box>

      <Arrow />

      {/* Stage 2: LLM Judge */}
      <Box active={isActive('judge')}>
        ⚖️ Stage 2: LLM Judge
      </Box>

      <Arrow />

      <Box active={isActive('judge')}>
        ประเมิน 5 มิติ
      </Box>

      <Arrow />

      <Diamond active={isActive('decision')}>
        คะแนน?
      </Diamond>

      {/* Three branches */}
      <div className="relative w-72 h-10">
        <div className="absolute left-1/2 top-0 w-px h-full bg-gray-200" />
        <div className="absolute top-full left-8 right-8 -translate-y-full h-px bg-gray-200" />
      </div>

      <div className="flex items-start justify-between w-72">
        <div className="flex flex-col items-center gap-1 w-20">
          <div className="w-px h-3 bg-gray-200" />
          <span className="text-[10px] text-gray-400">≥90%</span>
          <Arrow />
          <Box variant={score !== null && score !== undefined && score >= 90 ? 'success' : 'default'} className="text-xs px-2 py-1.5">
            ✅ Auto-Approve
          </Box>
        </div>

        <div className="flex flex-col items-center gap-1 w-24">
          <div className="w-px h-3 bg-gray-200" />
          <span className="text-[10px] text-gray-400">70-89%</span>
          <Arrow />
          <Box
            variant={score !== null && score !== undefined && score >= 70 && score < 90 ? 'warning' : 'default'}
            className="text-xs px-2 py-1.5"
          >
            👁️ HITL Review
          </Box>
        </div>

        <div className="flex flex-col items-center gap-1 w-20">
          <div className="w-px h-3 bg-gray-200" />
          <span className="text-[10px] text-gray-400">&lt;70%</span>
          <Arrow />
          <Box variant={score !== null && score !== undefined && score < 70 ? 'danger' : 'default'} className="text-xs px-2 py-1.5">
            ❌ Reject
          </Box>
        </div>
      </div>

      {activeStage && (
        <div className="mt-6 flex items-center gap-2 text-xs text-blue-600 animate-pulse">
          <span className="w-2 h-2 rounded-full bg-blue-500 inline-block" />
          กำลังประมวลผล…
        </div>
      )}
    </div>
  );
}
