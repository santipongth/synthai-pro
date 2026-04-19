'use client';

import { useQuery } from '@tanstack/react-query';
import api, { endpoints } from '@/lib/api';

// ─── Types ────────────────────────────────────────────────────────────────────

export interface AnalyticsOverview {
  total_datasets: number;
  total_records: number;
  total_approved: number;
  total_pending: number;
  approval_rate: number;
  avg_quality_score: number;
  total_generations: number;
  successful_generations: number;
  success_rate: number;
}

export interface GenerationHistoryPoint {
  date: string;
  total: number;
  successful: number;
  failed: number;
}

export interface QualityBucket {
  label: string;
  count: number;
}

export interface ReviewStatsByDataset {
  dataset: string;
  total: number;
  pending: number;
  approved: number;
  rejected: number;
}

// ─── Hooks ────────────────────────────────────────────────────────────────────

export function useAnalyticsOverview() {
  return useQuery({
    queryKey: ['analytics-overview'],
    queryFn: async (): Promise<AnalyticsOverview> => {
      const res = await api.get<AnalyticsOverview>(endpoints.analytics.overview);
      return res.data;
    },
    staleTime: 60_000,
  });
}

export function useGenerationHistory(days = 7) {
  return useQuery({
    queryKey: ['analytics-history', days],
    queryFn: async (): Promise<{ days: number; data: GenerationHistoryPoint[] }> => {
      const res = await api.get(endpoints.analytics.generationHistory(days));
      return res.data;
    },
    staleTime: 60_000,
  });
}

export function useQualityDistribution() {
  return useQuery({
    queryKey: ['analytics-quality'],
    queryFn: async (): Promise<{ distribution: QualityBucket[] }> => {
      const res = await api.get(endpoints.analytics.qualityDistribution);
      return res.data;
    },
    staleTime: 120_000,
  });
}

export function useReviewStatsByDataset() {
  return useQuery({
    queryKey: ['analytics-review-datasets'],
    queryFn: async (): Promise<{ by_dataset: ReviewStatsByDataset[] }> => {
      const res = await api.get(endpoints.analytics.reviewStats);
      return res.data;
    },
    staleTime: 60_000,
  });
}

// Legacy aliases kept for backward compat
export function useReviewOverview() {
  return useQuery({
    queryKey: ['analytics-review'],
    queryFn: async () => {
      const res = await api.get(endpoints.review.stats);
      return res.data?.data ?? res.data;
    },
    staleTime: 60_000,
  });
}

export function useQuotaStatus() {
  return useQuery({
    queryKey: ['analytics-quota'],
    queryFn: async () => {
      const res = await api.get(endpoints.generate.quota);
      return res.data?.data ?? res.data;
    },
    staleTime: 30_000,
  });
}
