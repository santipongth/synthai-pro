'use client';

import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import api, { endpoints } from '@/lib/api';
import type { ReviewStats } from '@/types';

// ReviewRecordResponse shape from backend
export interface ReviewRecord {
  id: string;           // mapped from generation_id
  generation_id: string;
  prompt: string;
  responses: Array<{ model?: string; provider?: string; content?: string; text?: string }>;
  status: string;
  reviewed_at?: string;
  reviewed_by?: string;
  notes?: string;
  selected_response?: number;
  created_at: string;
}

interface ReviewListParams {
  page?: number;
  size?: number;
  status?: string;
  dataset_id?: string;
}

export interface ReviewListResult {
  items: ReviewRecord[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export function useReviewList(params: ReviewListParams = {}) {
  const query = new URLSearchParams();
  if (params.page) query.set('page', String(params.page));
  if (params.size) query.set('page_size', String(params.size));
  if (params.status) query.set('status', params.status);
  if (params.dataset_id) query.set('dataset_id', params.dataset_id);

  return useQuery({
    queryKey: ['review-list', params],
    queryFn: async (): Promise<ReviewListResult> => {
      const res = await api.get(`${endpoints.review.list}?${query.toString()}`);
      const inner = res.data?.data ?? res.data;
      const items: ReviewRecord[] = (inner?.items ?? []).map((r: any) => ({
        ...r,
        id: r.generation_id ?? r.id ?? '',
      }));
      return {
        items,
        total: inner?.total ?? 0,
        page: inner?.page ?? 1,
        page_size: inner?.page_size ?? 20,
        total_pages: inner?.total_pages ?? 1,
      };
    },
    staleTime: 10_000,
    placeholderData: (prev) => prev,
  });
}

export function useReviewStats() {
  return useQuery({
    queryKey: ['review-stats'],
    queryFn: async (): Promise<ReviewStats> => {
      const res = await api.get(endpoints.review.stats);
      const inner = res.data?.data ?? res.data;
      return {
        pending: inner?.pending ?? 0,
        approved: inner?.approved ?? 0,
        rejected: inner?.rejected ?? 0,
        flagged: inner?.flagged ?? 0,
        approval_rate: inner?.approval_rate ?? 0,
        total_reviewed: inner?.reviewed_count ?? inner?.total_reviewed ?? 0,
      };
    },
    staleTime: 30_000,
    refetchInterval: 60_000,
  });
}

export function useApproveRecord() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async ({ id, feedback }: { id: string; feedback?: string }) => {
      const params = feedback ? `?notes=${encodeURIComponent(feedback)}` : '';
      const res = await api.post(`${endpoints.review.approve(id)}${params}`);
      return res.data?.data ?? res.data;
    },
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['review-list'] });
      qc.invalidateQueries({ queryKey: ['review-stats'] });
    },
  });
}

export function useRejectRecord() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async ({ id, reason }: { id: string; reason?: string }) => {
      const params = reason ? `?notes=${encodeURIComponent(reason)}` : '';
      const res = await api.post(`${endpoints.review.reject(id)}${params}`);
      return res.data?.data ?? res.data;
    },
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['review-list'] });
      qc.invalidateQueries({ queryKey: ['review-stats'] });
    },
  });
}
