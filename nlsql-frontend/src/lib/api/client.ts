import {
  ConnectionCreate,
  ConnectionResponse,
  SessionCreate,
  SessionUpdate,
  SessionResponse,
  QueryJobCreate,
  QueryJobResponse,
  SchemaMetadataResponse,
} from "../types";

export class ApiError extends Error {
  status: number;
  detail: any;

  constructor(status: number, detail: any) {
    super(typeof detail === "string" ? detail : JSON.stringify(detail));
    this.status = status;
    this.detail = detail;
    this.name = "ApiError";
  }
}

async function request<T>(url: string, options?: RequestInit): Promise<T> {
  const res = await fetch(url, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...options?.headers,
    },
  });

  if (!res.ok) {
    let errorDetail = "An error occurred";
    try {
      const errorData = await res.json();
      errorDetail = errorData.detail || errorDetail;
    } catch {
      try {
        errorDetail = await res.text() || errorDetail;
      } catch {}
    }
    throw new ApiError(res.status, errorDetail);
  }

  if (res.status === 204) {
    return {} as T;
  }

  return res.json() as Promise<T>;
}

export const apiClient = {
  auth: {
    login: async (username: string, password: string): Promise<{ success: boolean }> => {
      return request("/api/auth/token", {
        method: "POST",
        body: JSON.stringify({ username, password }),
      });
    },
    logout: async (): Promise<{ success: boolean }> => {
      return request("/api/auth/token", {
        method: "DELETE",
      });
    },
    checkStatus: async (): Promise<{ authenticated: boolean }> => {
      try {
        const data = await request<{ authenticated: boolean }>("/api/auth/token", {
          method: "GET",
        });
        return data;
      } catch {
        return { authenticated: false };
      }
    },
    getMe: async (): Promise<any> => {
      return request("/api/v1/users/me", {
        method: "GET",
      });
    }
  },

  connections: {
    list: async (filters?: { name_ilike?: string; type_eq?: "direct" | "indirect" }): Promise<ConnectionResponse[]> => {
      const params = new URLSearchParams();
      if (filters?.name_ilike) params.append("name_ilike", filters.name_ilike);
      if (filters?.type_eq) params.append("type_eq", filters.type_eq);
      const query = params.toString() ? `?${params.toString()}` : "";
      return request<ConnectionResponse[]>(`/api/v1/connections/${query}`);
    },
    get: async (id: string): Promise<ConnectionResponse> => {
      return request<ConnectionResponse>(`/api/v1/connections/${id}`);
    },
    create: async (data: ConnectionCreate): Promise<ConnectionResponse> => {
      return request<ConnectionResponse>("/api/v1/connections/", {
        method: "POST",
        body: JSON.stringify(data),
      });
    },
    update: async (id: string, data: Partial<ConnectionCreate>): Promise<ConnectionResponse> => {
      return request<ConnectionResponse>(`/api/v1/connections/${id}`, {
        method: "PATCH",
        body: JSON.stringify(data),
      });
    },
    delete: async (id: string): Promise<void> => {
      return request<void>(`/api/v1/connections/${id}`, {
        method: "DELETE",
      });
    },
  },

  sessions: {
    list: async (filters?: { connection_id_eq?: string }): Promise<SessionResponse[]> => {
      const params = new URLSearchParams();
      if (filters?.connection_id_eq) params.append("connection_id_eq", filters.connection_id_eq);
      const query = params.toString() ? `?${params.toString()}` : "";
      return request<SessionResponse[]>(`/api/v1/sessions/${query}`);
    },
    get: async (id: string): Promise<SessionResponse> => {
      return request<SessionResponse>(`/api/v1/sessions/${id}`);
    },
    create: async (data: SessionCreate): Promise<SessionResponse> => {
      return request<SessionResponse>("/api/v1/sessions/", {
        method: "POST",
        body: JSON.stringify(data),
      });
    },
    update: async (id: string, data: SessionUpdate): Promise<SessionResponse> => {
      return request<SessionResponse>(`/api/v1/sessions/${id}`, {
        method: "PATCH",
        body: JSON.stringify(data),
      });
    },
    delete: async (id: string): Promise<void> => {
      return request<void>(`/api/v1/sessions/${id}`, {
        method: "DELETE",
      });
    },
  },

  queryJobs: {
    get: async (id: string): Promise<QueryJobResponse> => {
      return request<QueryJobResponse>(`/api/v1/query_jobs/${id}`);
    },
    create: async (data: QueryJobCreate): Promise<QueryJobResponse> => {
      return request<QueryJobResponse>("/api/v1/query_jobs/", {
        method: "POST",
        body: JSON.stringify(data),
      });
    },
    approve: async (id: string, approved: boolean): Promise<QueryJobResponse> => {
      return request<QueryJobResponse>(`/api/v1/query_jobs/${id}/approve`, {
        method: "POST",
        body: JSON.stringify({ approved }),
      });
    },
  },

  schemaMetadata: {
    get: async (connectionId: string): Promise<SchemaMetadataResponse> => {
      return request<SchemaMetadataResponse>(`/api/v1/schema_metadatas/connections/${connectionId}`);
    },
    ingest: async (connectionId: string): Promise<SchemaMetadataResponse> => {
      return request<SchemaMetadataResponse>(`/api/v1/schema_metadatas/connections/${connectionId}/ingest`, {
        method: "POST",
      });
    },
    verify: async (connectionId: string, enrichmentJson: Record<string, any> | null): Promise<SchemaMetadataResponse> => {
      return request<SchemaMetadataResponse>(`/api/v1/schema_metadatas/connections/${connectionId}/verify`, {
        method: "POST",
        body: JSON.stringify({ enrichment_json: enrichmentJson }),
      });
    },
    upload: async (connectionId: string, tablesJson: Record<string, any>, enrichmentJson: Record<string, any> | null): Promise<SchemaMetadataResponse> => {
      return request<SchemaMetadataResponse>(`/api/v1/schema_metadatas/connections/${connectionId}/schema`, {
        method: "POST",
        body: JSON.stringify({ tables_json: tablesJson, enrichment_json: enrichmentJson }),
      });
    },
  },
};
