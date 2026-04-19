'use client';

import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import api, { endpoints } from '@/lib/api';
import type { GenerationParams, GenerationResult, GenerationJob, QuotaStatus } from '@/types';

export function useGenerationQuota() {
  return useQuery({
    queryKey: ['generation-quota'],
    queryFn: async (): Promise<QuotaStatus> => {
      const res = await api.get(endpoints.generate.quota);
      // Backend returns ResponseBase: { success, message, data: { daily_limit, daily_used, daily_remaining, resets_at } }
      const inner = res.data?.data ?? res.data;
      return {
        daily_limit: inner.daily_limit ?? 100,
        used_today: inner.daily_used ?? 0,
        remaining: inner.daily_remaining ?? inner.daily_limit ?? 100,
        reset_at: inner.resets_at ?? '',
        demo_mode: inner.demo_mode ?? false,
        providers_configured: inner.providers_configured ?? {},
      };
    },
    staleTime: 60_000,
  });
}

export function useGenerationHistory(limit = 20) {
  return useQuery({
    queryKey: ['generation-history', limit],
    queryFn: async (): Promise<GenerationResult[]> => {
      const res = await api.get(
        `${endpoints.generate.history}?limit=${limit}`
      );
      return res.data?.data ?? res.data ?? [];
    },
    staleTime: 30_000,
  });
}

export function useGenerationJob(jobId: string | null) {
  return useQuery({
    queryKey: ['generation-job', jobId],
    queryFn: async (): Promise<GenerationJob> => {
      const res = await api.get<GenerationJob>(endpoints.generate.job(jobId!));
      return res.data;
    },
    enabled: !!jobId,
    refetchInterval: (query) => {
      const data = query.state.data as GenerationJob | undefined;
      if (!data) return 2_000;
      // Stop polling when terminal state
      if (['completed', 'failed', 'cancelled'].includes(data.status)) return false;
      return 2_000;
    },
    staleTime: 0,
  });
}

export function useStartGeneration() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async (params: GenerationParams): Promise<GenerationResult> => {
      const res = await api.post(endpoints.generate.start, params);
      return res.data?.data ?? res.data;
    },
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['generation-quota'] });
      qc.invalidateQueries({ queryKey: ['generation-history'] });
      qc.invalidateQueries({ queryKey: ['datasets'] });
    },
  });
}
