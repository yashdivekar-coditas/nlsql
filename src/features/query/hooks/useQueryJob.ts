import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { apiClient } from "@/lib/api/client";
import { QueryJobCreate, QueryJobResponse } from "@/lib/types";

export function useQueryJob(id: string | undefined) {
  const queryClient = useQueryClient();
  
  return useQuery({
    queryKey: ["queryJob", id],
    queryFn: () => apiClient.queryJobs.get(id!),
    enabled: !!id,
    refetchInterval: (query) => {
      const data = query.state.data;
      if (!data) return false;
      const isTerminal = ["completed", "failed", "awaiting_approval", "rejected"].includes(data.status);
      return isTerminal ? false : 2000;
    },
  });
}

export function useAskQuestion() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (data: QueryJobCreate) => apiClient.queryJobs.create(data),
    onSuccess: (jobResponse) => {
      // Invalidate the session details so the chat thread updates
      queryClient.invalidateQueries({ queryKey: ["session", jobResponse.session_id] });
      queryClient.invalidateQueries({ queryKey: ["sessions"] });
    },
  });
}

export function useApproveQuery() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ id, approved }: { id: string; approved: boolean }) =>
      apiClient.queryJobs.approve(id, approved),
    onSuccess: (jobResponse) => {
      queryClient.invalidateQueries({ queryKey: ["queryJob", jobResponse.id] });
      queryClient.invalidateQueries({ queryKey: ["session", jobResponse.session_id] });
      queryClient.invalidateQueries({ queryKey: ["sessions"] });
    },
  });
}
