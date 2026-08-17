import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { apiClient } from "@/lib/api/client";
import { SessionCreate, SessionUpdate } from "@/lib/types";

export function useSessions(filters?: { connection_id_eq?: string }) {
  return useQuery({
    queryKey: ["sessions", filters],
    queryFn: () => apiClient.sessions.list(filters),
    enabled: !!filters?.connection_id_eq,
  });
}

export function useSession(id: string | undefined) {
  return useQuery({
    queryKey: ["session", id],
    queryFn: () => apiClient.sessions.get(id!),
    enabled: !!id,
  });
}

export function useCreateSession() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (data: SessionCreate) => apiClient.sessions.create(data),
    onSuccess: (newSession) => {
      queryClient.invalidateQueries({
        queryKey: ["sessions", { connection_id_eq: newSession.connection_id }],
      });
    },
  });
}

export function useUpdateSession(id: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (data: SessionUpdate) => apiClient.sessions.update(id, data),
    onSuccess: (updatedSession) => {
      queryClient.invalidateQueries({
        queryKey: ["sessions", { connection_id_eq: updatedSession.connection_id }],
      });
      queryClient.invalidateQueries({ queryKey: ["session", id] });
    },
  });
}

export function useDeleteSession(connectionId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => apiClient.sessions.delete(id),
    onSuccess: () => {
      queryClient.invalidateQueries({
        queryKey: ["sessions", { connection_id_eq: connectionId }],
      });
    },
  });
}
