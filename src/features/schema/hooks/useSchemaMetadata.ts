import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { apiClient } from "@/lib/api/client";

export function useSchemaMetadata(connectionId: string | undefined) {
  return useQuery({
    queryKey: ["schemaMetadata", connectionId],
    queryFn: () => apiClient.schemaMetadata.get(connectionId!),
    enabled: !!connectionId,
    retry: false,
  });
}

export function useTriggerIngest(connectionId: string | undefined) {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: () => apiClient.schemaMetadata.ingest(connectionId!),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["schemaMetadata", connectionId] });
      queryClient.invalidateQueries({ queryKey: ["connections"] });
    },
  });
}

export function useVerifySchema(connectionId: string | undefined) {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (enrichmentJson: Record<string, any> | null) =>
      apiClient.schemaMetadata.verify(connectionId!, enrichmentJson),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["schemaMetadata", connectionId] });
      queryClient.invalidateQueries({ queryKey: ["connections"] });
    },
  });
}

export function useUploadSchema(connectionId: string | undefined) {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({
      tablesJson,
      enrichmentJson,
    }: {
      tablesJson: Record<string, any>;
      enrichmentJson: Record<string, any> | null;
    }) => apiClient.schemaMetadata.upload(connectionId!, tablesJson, enrichmentJson),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["schemaMetadata", connectionId] });
      queryClient.invalidateQueries({ queryKey: ["connections"] });
    },
  });
}
