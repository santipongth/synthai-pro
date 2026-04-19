'use client';

import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import api, { endpoints } from '@/lib/api';
import type { KnowledgeSource } from '@/types';

export function useKnowledgeSources() {
  return useQuery({
    queryKey: ['knowledge-sources'],
    queryFn: async (): Promise<KnowledgeSource[]> => {
      const res = await api.get(endpoints.knowledge.list);
      // Backend returns ResponseBase: { success, data: { items: [...] } }
      const inner = res.data?.data ?? res.data;
      return inner?.items ?? (Array.isArray(inner) ? inner : []);
    },
    staleTime: 60_000,
  });
}

export function useUploadKnowledge() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async ({ file, name }: { file: File; name: string }) => {
      const formData = new FormData();
      formData.append('file', file);
      formData.append('name', name);
      const res = await api.post(endpoints.knowledge.upload, formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });
      return res.data?.data ?? res.data;
    },
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['knowledge-sources'] });
    },
  });
}

export function useDeleteKnowledge() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async (id: string) => {
      await api.delete(endpoints.knowledge.delete(id));
      return id;
    },
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['knowledge-sources'] });
    },
  });
}
