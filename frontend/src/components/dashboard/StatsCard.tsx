'use client';

import React from 'react';
import { cn } from '@/lib/utils';
import { TrendingUp, TrendingDown, Minus } from 'lucide-react';

interface StatsCardProps {
  title: string;
  value: string | number;
  description?: string;
  trend?: 'up' | 'down' | 'neutral';
  trendValue?: string;
  icon: React.ElementType;
  iconColor?: string;
  className?: string;
  onClick?: () => void;
}

export function StatsCard({
  title,
  value,
  description,
  trend = 'neutral',
  trendValue,
  icon: Icon,
  iconColor = 'bg-blue-500',
  className,
  onClick,
}: StatsCardProps) {
  const trendConfig = {
    up: {
      icon: TrendingUp,
      color: 'text-emerald-600',
      bgColor: 'bg-emerald-50',
    },
    down: {
      icon: TrendingDown,
      color: 'text-red-500',
      bgColor: 'bg-red-50',
    },
    neutral: {
      icon: Minus,
      color: 'text-gray-400',
      bgColor: 'bg-gray-50',
    },
  };

  const TrendIcon = trendConfig[trend].icon;

  return (
    <div
      className={cn(
        'bg-white border border-gray-200 rounded-2xl p-5 transition-all duration-200',
        onClick && 'cursor-pointer hover:shadow-md hover:border-blue-200',
        className
      )}
      onClick={onClick}
      style={{ boxShadow: '0 1px 3px 0 rgba(0,0,0,0.05)' }}
    >
      <div className="flex items-start justify-between">
        <div className="space-y-2 flex-1">
          <p className="text-sm font-medium text-gray-500">{title}</p>
          <div className="flex items-baseline gap-2 flex-wrap">
            <h3 className="text-2xl font-bold text-gray-900">{value}</h3>
            {trendValue && (
              <div
                className={cn(
                  'flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-semibold',
                  trendConfig[trend].bgColor,
                  trendConfig[trend].color
                )}
              >
                <TrendIcon className="w-3 h-3" />
                {trendValue}
              </div>
            )}
          </div>
          {description && (
            <p className="text-xs text-gray-400">{description}</p>
          )}
        </div>
        <div
          className={cn(
            'w-11 h-11 rounded-xl flex items-center justify-center flex-shrink-0 ml-3',
            iconColor
          )}
        >
          <Icon className="w-5 h-5 text-white" />
        </div>
      </div>
    </div>
  );
}

// Mini Stats Card for compact layouts
interface MiniStatsCardProps {
  label: string;
  value: string | number;
  icon: React.ElementType;
  trend?: 'up' | 'down' | 'neutral';
  trendValue?: string;
}

export function MiniStatsCard({
  label,
  value,
  icon: Icon,
  trend = 'neutral',
  trendValue,
}: MiniStatsCardProps) {
  const trendColors = {
    up: 'text-emerald-500',
    down: 'text-red-500',
    neutral: 'text-gray-400',
  };

  return (
    <div className="flex items-center gap-3 p-3 rounded-xl bg-gray-50 border border-gray-100">
      <div className="w-9 h-9 rounded-lg bg-blue-50 flex items-center justify-center flex-shrink-0">
        <Icon className="w-4 h-4 text-blue-600" />
      </div>
      <div className="flex-1 min-w-0">
        <p className="text-xs text-gray-500">{label}</p>
        <div className="flex items-center gap-1.5">
          <span className="text-base font-bold text-gray-900">{value}</span>
          {trendValue && (
            <span className={cn('text-xs font-medium', trendColors[trend])}>
              {trendValue}
            </span>
          )}
        </div>
      </div>
    </div>
  );
}
