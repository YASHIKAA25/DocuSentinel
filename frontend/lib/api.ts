export const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000";

export interface Health {
  status: string;
  service: string;
  demo_mode: boolean;
  provider: string;
  bootstrap_configured?: boolean;
}

export interface User {
  id: string;
  email: string;
  tenant_id: string;
  role: string;
}

export interface LoginResponse {
  access_token: string;
  token_type: string;
  expires_in: number;
  user: User;
}

export interface ApiDocument {
  id: string;
  title: string;
  document_type: string | null;
  status: string;
  tenant_id: string;
  created_at: string | null;
  updated_at: string | null;
  latest_version: number | null;
}

export interface DocumentChunk {
  id: string;
  version_number: number;
  page_number: number | null;
  section_heading: string | null;
  content: string;
  tokens: number;
  block_type: string;
}

export interface Citation {
  chunk_id?: string;
  document_id?: string;
  document_title: string;
  version: number;
  page: number | null;
  section: string | null;
  excerpt: string;
  score: number;
}

export interface SearchResult {
  citation: Citation;
  keyword_score: number;
  semantic_score: number;
  fused_score: number;
  match_reason: string;
}

export interface SearchResponse {
  query: string;
  results: SearchResult[];
  retrieval_mode: string;
  latency_ms: number;
}

export interface AnalystResponse {
  answer: string;
  confidence: number;
  insufficient_evidence: boolean;
  citations: Citation[];
  query: string;
  model: string;
  demo_mode: boolean;
  latency_ms: number;
  request_id: string;
}

export interface Finding {
  id: string;
  policy_id: string;
  policy_name: string | null;
  document_id: string | null;
  version_id: string;
  severity: "Critical" | "High" | "Medium" | "Low" | string;
  finding_summary: string;
  evidence_text: string;
  confidence_score: number;
  status: "Needs Review" | "Approved" | "Rejected" | "Escalated" | string;
  page_number: number | null;
  section_heading: string | null;
  recommended_action: string | null;
  created_at: string | null;
}

export interface Policy {
  id: string;
  tenant_id: string;
  name: string;
  description: string;
  rule_type: string;
  definition: Record<string, unknown>;
  active: boolean;
  created_at: string;
}

export interface ComparisonChange {
  change_type: "Added" | "Removed" | "Modified";
  topic: string;
  before: string | null;
  after: string | null;
  explanation: string;
  severity: string;
  citations: Citation[];
}

export interface CompareResponse {
  document_id: string;
  from_version: number;
  to_version: number;
  changes: ComparisonChange[];
  summary: string;
  demo_mode: boolean;
}

export interface AuditEvent {
  id: string;
  actor: string;
  action: string;
  resource_type: string;
  resource_id: string | null;
  outcome: string;
  details: Record<string, unknown>;
  correlation_id: string;
  created_at: string;
}

export interface UploadResponse {
  document: ApiDocument;
  version_id: string;
  job_id: string | null;
  status: string;
  message: string;
}

function errorMessage(payload: unknown, fallback: string): string {
  if (typeof payload === "object" && payload !== null && "detail" in payload) {
    const detail = (payload as { detail?: unknown }).detail;
    if (typeof detail === "string") return detail;
    if (Array.isArray(detail)) {
      return detail
        .map((item) =>
          typeof item === "object" && item && "msg" in item ? String(item.msg) : String(item)
        )
        .join(", ");
    }
  }
  return fallback;
}

export async function apiRequest<T>(
  path: string,
  token: string | null,
  init: RequestInit = {}
): Promise<T> {
  const headers = new Headers(init.headers);
  if (token) headers.set("Authorization", `Bearer ${token}`);
  if (init.body && !(init.body instanceof FormData)) {
    headers.set("Content-Type", "application/json");
  }
  const response = await fetch(`${API_BASE}${path}`, { ...init, headers });
  const payload = await response.json().catch(() => null);
  if (!response.ok) {
    throw new Error(errorMessage(payload, `Request failed with status ${response.status}`));
  }
  return payload as T;
}

export const api = {
  getHealth: () => fetch(`${API_BASE}/health`).then((r) => r.json() as Promise<Health>),
  
  login: (email: string, password: string, tenant_id = "demo-tenant") =>
    apiRequest<LoginResponse>("/api/v1/auth/login", null, {
      method: "POST",
      body: JSON.stringify({ email, password, tenant_id }),
    }),

  getCurrentUser: (token: string) =>
    apiRequest<User>("/api/v1/auth/me", token),

  getDocuments: (token: string | null) =>
    apiRequest<ApiDocument[]>("/api/v1/documents", token),

  uploadDocument: (file: File, title: string, docType = "Contract", token: string | null) => {
    const form = new FormData();
    form.append("file", file);
    form.append("title", title || file.name);
    form.append("document_type", docType);
    return apiRequest<UploadResponse>("/api/v1/documents", token, {
      method: "POST",
      body: form,
    });
  },

  processDocument: (documentId: string, token: string | null) =>
    apiRequest<{ status: string; blocks: number; chunks: number }>(
      `/api/v1/documents/${documentId}/process`,
      token,
      { method: "POST" }
    ),

  getDocumentChunks: (documentId: string, token: string | null) =>
    apiRequest<DocumentChunk[]>(`/api/v1/documents/${documentId}/chunks`, token),

  deleteDocument: (documentId: string, token: string | null) =>
    apiRequest<{ status: string; document_id: string; title: string }>(
      `/api/v1/documents/${documentId}`,
      token,
      { method: "DELETE" }
    ),

  searchEvidence: (query: string, top_k = 5, document_type: string | null = null, token: string | null) =>
    apiRequest<SearchResponse>("/api/v1/search", token, {
      method: "POST",
      body: JSON.stringify({ query, top_k, document_type: document_type || undefined }),
    }),

  askAnalyst: (query: string, top_k = 5, document_type: string | null = null, token: string | null) =>
    apiRequest<AnalystResponse>("/api/v1/analyst", token, {
      method: "POST",
      body: JSON.stringify({ query, top_k, document_type: document_type || undefined }),
    }),

  getFindings: (token: string | null, statusFilter?: string, severityFilter?: string) => {
    const params = new URLSearchParams({ page_size: "50" });
    if (statusFilter) params.set("status", statusFilter);
    if (severityFilter) params.set("severity", severityFilter);
    return apiRequest<Finding[]>(`/api/v1/findings?${params.toString()}`, token);
  },

  reviewFinding: (
    findingId: string,
    status: "Approved" | "Rejected" | "Escalated" | "Changes Requested",
    comment: string,
    token: string | null
  ) =>
    apiRequest<Finding>(`/api/v1/findings/${findingId}/review`, token, {
      method: "PATCH",
      body: JSON.stringify({ status, comment }),
    }),

  getPolicies: (token: string | null) =>
    apiRequest<Policy[]>("/api/v1/policies", token),

  compareVersions: (
    documentId: string,
    fromVersion: number,
    toVersion: number,
    token: string | null
  ) =>
    apiRequest<CompareResponse>("/api/v1/compare", token, {
      method: "POST",
      body: JSON.stringify({
        document_id: documentId,
        from_version: fromVersion,
        to_version: toVersion,
      }),
    }),

  getAuditLogs: (token: string | null, limit = 50) =>
    apiRequest<AuditEvent[]>(`/api/v1/audit?limit=${limit}`, token),

  getExportFindingsUrl: (token: string | null) => {
    return `${API_BASE}/api/v1/exports/findings.md${token ? `?token=${encodeURIComponent(token)}` : ""}`;
  },
};
