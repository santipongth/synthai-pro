'use client';

import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import api, { endpoints, getApiErrorMessage } from '@/lib/api';
import type { Dataset, DatasetCreate, DatasetUpdate, PaginatedResponse } from '@/types';

interface ListDatasetsParams {
  page?: number;
  size?: number;
  search?: string;
  status?: string;
}

async function fetchDatasets(params: ListDatasetsParams = {}): Promise<PaginatedResponse<Dataset>> {
  const query = new URLSearchParams();
  if (params.page) query.set('page', String(params.page));
  if (params.size) query.set('size', String(params.size));
  if (params.search) query.set('search', params.search);
  if (params.status) query.set('status', params.status);
  const res = await api.get(
    `${endpoints.datasets.list}?${query.toString()}`
  );
  // Backend returns ResponseBase: { success, message, data: { items, meta } }
  const inner = res.data?.data ?? res.data;
  return {
    items: inner?.items ?? [],
    meta: inner?.meta ?? { total: 0, page: 1, size: 20, total_pages: 1, has_next: false, has_prev: false },
  };
}

async function fetchDataset(id: string): Promise<Dataset> {
  const res = await api.get(endpoints.datasets.get(id));
  return res.data?.data ?? res.data;
}

export function useDatasets(params: ListDatasetsParams = {}) {
  return useQuery({
    queryKey: ['datasets', params],
    queryFn: () => fetchDatasets(params),
    placeholderData: (prev) => prev,
    staleTime: 30_000,
  });
}

export function useDataset(id: string) {
  return useQuery({
    queryKey: ['dataset', id],
    queryFn: () => fetchDataset(id),
    enabled: !!id,
    staleTime: 30_000,
  });
}

export function useCreateDataset() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async (data: DatasetCreate) => {
      const res = await api.post(endpoints.datasets.create, data);
      return res.data?.data ?? res.data;
    },
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['datasets'] });
    },
  });
}

export function useUpdateDataset() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async ({ id, data }: { id: string; data: DatasetUpdate }) => {
      const res = await api.patch(endpoints.datasets.update(id), data);
      return res.data?.data ?? res.data;
    },
    onSuccess: (_d, vars) => {
      qc.invalidateQueries({ queryKey: ['datasets'] });
      qc.invalidateQueries({ queryKey: ['dataset', vars.id] });
    },
  });
}

export function useDeleteDataset() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async (id: string) => {
      await api.delete(endpoints.datasets.delete(id));
      return id;
    },
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['datasets'] });
    },
  });
}

export { getApiErrorMessage };
