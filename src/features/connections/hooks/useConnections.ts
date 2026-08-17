import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { apiClient } from "@/lib/api/client";
import { ConnectionCreate, ConnectionResponse } from "@/lib/types";

export function useConnections(filters?: { name_ilike?: string; type_eq?: "direct" | "indirect" }) {
  return useQuery({
    queryKey: ["connections", filters],
    queryFn: () => apiClient.connections.list(filters),
  });
}

export function useConnection(id: string | undefined) {
  return useQuery({
    queryKey: ["connection", id],
    queryFn: () => apiClient.connections.get(id!),
    enabled: !!id,
  });
}

export function useCreateConnection() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (data: ConnectionCreate) => apiClient.connections.create(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["connections"] });
    },
  });
}

export function useUpdateConnection(id: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (data: Partial<ConnectionCreate>) => apiClient.connections.update(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["connections"] });
      queryClient.invalidateQueries({ queryKey: ["connection", id] });
    },
  });
}

export function useDeleteConnection() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => apiClient.connections.delete(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["connections"] });
    },
  });
}
