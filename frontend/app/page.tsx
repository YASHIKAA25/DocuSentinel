"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import type { FormEvent } from "react";
import {
  FileText,
  UploadCloud,
  Search as SearchIcon,
  Bot,
  ShieldAlert,
  GitCompare,
  History,
  CheckCircle2,
  AlertTriangle,
  RefreshCw,
  Trash2,
  Download,
  LogOut,
  Sun,
  Moon,
  Eye,
  X,
  Activity,
  Shield,
} from "lucide-react";
import {
  api,
  API_BASE,
  type ApiDocument,
  type DocumentChunk,
  type SearchResult,
  type AnalystResponse,
  type Finding,
  type Policy,
  type CompareResponse,
  type AuditEvent,
  type Health,
  type User,
} from "@/lib/api";

type TabKey = "documents" | "analyst" | "search" | "compliance" | "compare" | "audit";
type Theme = "light" | "dark";

export default function Home() {
  // Authentication & System
  const [token, setToken] = useState<string | null>(null);
  const [currentUser, setCurrentUser] = useState<User | null>(null);
  const [authChecking, setAuthChecking] = useState(true);
  const [health, setHealth] = useState<Health | null>(null);
  const [activeTab, setActiveTab] = useState<TabKey>("documents");
  const [theme, setTheme] = useState<Theme>("light");
  
  // Login Form
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");

  // Data states
  const [documents, setDocuments] = useState<ApiDocument[]>([]);
  const [findings, setFindings] = useState<Finding[]>([]);
  const [policies, setPolicies] = useState<Policy[]>([]);
  const [auditLogs, setAuditLogs] = useState<AuditEvent[]>([]);
  
  // UI States
  const [busy, setBusy] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  // Document Upload State
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [uploadDocType, setUploadDocType] = useState("Contract");
  const fileInputRef = useRef<HTMLInputElement>(null);

  // Document Chunks Inspection Modal
  const [inspectingDoc, setInspectingDoc] = useState<ApiDocument | null>(null);
  const [docChunks, setDocChunks] = useState<DocumentChunk[]>([]);
  const [loadingChunks, setLoadingChunks] = useState(false);

  // Search State
  const [searchQuery, setSearchQuery] = useState("termination notice");
  const [searchDocType, setSearchDocType] = useState<string>("");
  const [searchResults, setSearchResults] = useState<SearchResult[]>([]);
  const [searchLatency, setSearchLatency] = useState<number | null>(null);

  // Analyst State
  const [analystQuestion, setAnalystQuestion] = useState(
    "What are the highest-risk clauses and termination obligations in these documents?"
  );
  const [analystAnswer, setAnalystAnswer] = useState<AnalystResponse | null>(null);

  // Compare State
  const [compareDocId, setCompareDocId] = useState("");
  const [fromVer, setFromVer] = useState("1");
  const [toVer, setToVer] = useState("2");
  const [comparison, setComparison] = useState<CompareResponse | null>(null);

  // Review Comment Dialog
  const [reviewComment, setReviewComment] = useState("");
  const [reviewingFindingId, setReviewingFindingId] = useState<string | null>(null);

  // Filter States for Compliance
  const [findingStatusFilter, setFindingStatusFilter] = useState<string>("");
  const [findingSeverityFilter, setFindingSeverityFilter] = useState<string>("");

  const authorized = Boolean(token);

  // Initialize theme
  useEffect(() => {
    const storedTheme = window.localStorage.getItem("docusentinel_theme");
    const preferred: Theme =
      storedTheme === "dark" || storedTheme === "light"
        ? storedTheme
        : window.matchMedia("(prefers-color-scheme: dark)").matches
        ? "dark"
        : "light";
    document.documentElement.dataset.theme = preferred;
    // eslint-disable-next-line react-hooks/set-state-in-effect
    setTheme(preferred);
  }, []);

  function toggleTheme() {
    const nextTheme: Theme = theme === "dark" ? "light" : "dark";
    document.documentElement.dataset.theme = nextTheme;
    window.localStorage.setItem("docusentinel_theme", nextTheme);
    setTheme(nextTheme);
  }

  // Check health and stored token
  useEffect(() => {
    let cancelled = false;

    async function restoreSession() {
      const storedToken = window.localStorage.getItem("docusentinel_token");
      if (storedToken) {
        try {
          const user = await api.getCurrentUser(storedToken);
          if (!cancelled) {
            setToken(storedToken);
            setCurrentUser(user);
            window.localStorage.setItem("docusentinel_user", JSON.stringify(user));
          }
        } catch {
          window.localStorage.removeItem("docusentinel_token");
          window.localStorage.removeItem("docusentinel_user");
        }
      }
      if (!cancelled) setAuthChecking(false);
    }

    void restoreSession();

    api
      .getHealth()
      .then((data) => {
        if (!cancelled) setHealth(data);
      })
      .catch(() => {
        if (!cancelled) setHealth(null);
      });

    return () => {
      cancelled = true;
    };
  }, []);

  // Load Workspace Data
  const loadWorkspace = useCallback(async () => {
    if (!authorized) return;
    try {
      const [docs, finds] = await Promise.all([
        api.getDocuments(token),
        api.getFindings(token, findingStatusFilter, findingSeverityFilter),
      ]);
      setDocuments(docs);
      setFindings(finds);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not load workspace data.");
    }
  }, [authorized, token, findingStatusFilter, findingSeverityFilter]);

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect
    void loadWorkspace();
  }, [loadWorkspace]);

  // Load Policies when compliance tab opens
  const loadPolicies = useCallback(async () => {
    if (!authorized) return;
    try {
      const p = await api.getPolicies(token);
      setPolicies(p);
    } catch {
      // ignore
    }
  }, [authorized, token]);

  // Load Audit logs when audit tab opens
  const loadAuditLogs = useCallback(async () => {
    if (!authorized) return;
    try {
      const logs = await api.getAuditLogs(token);
      setAuditLogs(logs);
    } catch {
      // ignore
    }
  }, [authorized, token]);

  useEffect(() => {
    if (activeTab === "compliance") {
      // eslint-disable-next-line react-hooks/set-state-in-effect
      void loadPolicies();
    }
    if (activeTab === "audit") {
      void loadAuditLogs();
    }
  }, [activeTab, loadPolicies, loadAuditLogs]);

  // Handle Login
  async function handleLogin(e: FormEvent) {
    e.preventDefault();
    setBusy("login");
    setError(null);
    try {
      const res = await api.login(email, password, "demo-tenant");
      window.localStorage.setItem("docusentinel_token", res.access_token);
      window.localStorage.setItem("docusentinel_user", JSON.stringify(res.user));
      setToken(res.access_token);
      setCurrentUser(res.user);
      setNotice(`Welcome back, ${res.user.email}!`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Sign in failed.");
    } finally {
      setBusy(null);
    }
  }

  function handleLogout() {
    window.localStorage.removeItem("docusentinel_token");
    window.localStorage.removeItem("docusentinel_user");
    setToken(null);
    setCurrentUser(null);
    setDocuments([]);
    setFindings([]);
    setSearchResults([]);
    setAnalystAnswer(null);
    setComparison(null);
  }

  // Handle Upload
  async function handleUpload(e: FormEvent) {
    e.preventDefault();
    if (!selectedFile) {
      setError("Please choose a file to upload.");
      return;
    }
    setBusy("upload");
    setError(null);
    try {
      const res = await api.uploadDocument(
        selectedFile,
        selectedFile.name,
        uploadDocType,
        token
      );
      setNotice(`${res.document.title} uploaded. Status: ${res.status}.`);
      setSelectedFile(null);
      if (fileInputRef.current) fileInputRef.current.value = "";
      await loadWorkspace();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Document upload failed.");
    } finally {
      setBusy(null);
    }
  }

  // Handle Reprocess
  async function handleReprocess(docId: string) {
    setBusy(`process-${docId}`);
    try {
      const res = await api.processDocument(docId, token);
      setNotice(`Document processed: ${res.blocks} blocks, ${res.chunks} chunks indexed.`);
      await loadWorkspace();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Processing failed.");
    } finally {
      setBusy(null);
    }
  }

  // Handle Delete Document
  async function handleDeleteDocument(docId: string, title: string) {
    if (!window.confirm(`Are you sure you want to delete "${title}"?`)) return;
    setBusy(`delete-${docId}`);
    try {
      await api.deleteDocument(docId, token);
      setNotice(`Document "${title}" deleted.`);
      await loadWorkspace();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Delete failed.");
    } finally {
      setBusy(null);
    }
  }

  // Handle Inspect Chunks
  async function openInspectModal(doc: ApiDocument) {
    setInspectingDoc(doc);
    setLoadingChunks(true);
    setDocChunks([]);
    try {
      const chunks = await api.getDocumentChunks(doc.id, token);
      setDocChunks(chunks);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load document text.");
    } finally {
      setLoadingChunks(false);
    }
  }

  // Handle Search
  async function handleSearch(e: FormEvent) {
    e.preventDefault();
    if (!searchQuery.trim()) return;
    setBusy("search");
    setError(null);
    try {
      const res = await api.searchEvidence(searchQuery, 6, searchDocType || null, token);
      setSearchResults(res.results);
      setSearchLatency(res.latency_ms);
      setNotice(`Found ${res.results.length} result(s) in ${res.latency_ms}ms.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Search failed.");
    } finally {
      setBusy(null);
    }
  }

  // Handle Ask Analyst
  async function handleAskAnalyst(e: FormEvent) {
    e.preventDefault();
    if (!analystQuestion.trim()) return;
    setBusy("analyst");
    setError(null);
    try {
      const res = await api.askAnalyst(analystQuestion, 6, null, token);
      setAnalystAnswer(res);
      setNotice(
        res.insufficient_evidence
          ? "The analyst requested more document evidence."
          : `Grounded answer generated using ${res.model}.`
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : "AI Analyst query failed.");
    } finally {
      setBusy(null);
    }
  }

  // Handle Version Compare
  async function handleCompare(e: FormEvent) {
    e.preventDefault();
    if (!compareDocId) {
      setError("Please select a document to compare.");
      return;
    }
    setBusy("compare");
    setError(null);
    try {
      const res = await api.compareVersions(
        compareDocId,
        Number(fromVer),
        Number(toVer),
        token
      );
      setComparison(res);
      setNotice(`Comparison complete: ${res.changes.length} change(s) found.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Comparison failed.");
    } finally {
      setBusy(null);
    }
  }

  // Handle Finding Review
  async function handleReviewFinding(
    findingId: string,
    action: "Approved" | "Rejected" | "Escalated"
  ) {
    setBusy(`review-${findingId}`);
    try {
      const updated = await api.reviewFinding(
        findingId,
        action,
        reviewComment || `Review marked as ${action} from DocuSentinel console.`,
        token
      );
      setFindings((prev) => prev.map((f) => (f.id === updated.id ? updated : f)));
      setNotice(`Finding status updated to: ${action}`);
      setReviewingFindingId(null);
      setReviewComment("");
      void loadWorkspace();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Review update failed.");
    } finally {
      setBusy(null);
    }
  }

  // Quick summary counts
  const stats = useMemo(() => {
    return {
      totalDocs: documents.length,
      readyDocs: documents.filter((d) => d.status === "Ready").length,
      openFindings: findings.filter((f) => f.status !== "Approved").length,
      criticalFindings: findings.filter((f) => f.severity === "Critical").length,
      highFindings: findings.filter((f) => f.severity === "High").length,
    };
  }, [documents, findings]);

  // Helper for severity badge
  function severityBadgeClass(sev: string) {
    switch (sev.toLowerCase()) {
      case "critical":
        return "badge-critical";
      case "high":
        return "badge-high";
      case "medium":
        return "badge-medium";
      case "low":
        return "badge-ready";
      default:
        return "badge-neutral";
    }
  }

  // Helper for status badge
  function statusBadgeClass(status: string) {
    switch (status.toLowerCase()) {
      case "ready":
      case "approved":
        return "badge-ready";
      case "needs review":
        return "badge-review";
      case "failed":
      case "rejected":
        return "badge-failed";
      default:
        return "badge-purple";
    }
  }

  // ==========================================
  // 1. AUTH SCREEN (NORMAL, CLEAN LOGIN)
  // ==========================================
  if (authChecking) {
    return <div className="auth-wrapper"><div className="auth-card">Checking your workspace session…</div></div>;
  }

  if (!authorized) {
    return (
      <div className="auth-wrapper">
        <div className="auth-card">
          <div className="auth-header">
            <div
              style={{
                display: "inline-flex",
                width: 48,
                height: 48,
                borderRadius: 10,
                backgroundColor: "var(--primary)",
                color: "#fff",
                alignItems: "center",
                justifyContent: "center",
                fontWeight: "bold",
                fontSize: 20,
              }}
            >
              DS
            </div>
            <h1>DocuSentinel</h1>
            <p>Document Intelligence, Compliance &amp; Evidence Search</p>
          </div>

          {error && <div className="alert-banner alert-error">{error}</div>}

          <form onSubmit={handleLogin}>
            <div className="form-group">
              <label className="form-label">Email Address</label>
              <input
                type="email"
                className="input"
                placeholder="name@company.com"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
              />
            </div>

            <div className="form-group">
              <label className="form-label">Password</label>
              <input
                type="password"
                className="input"
                placeholder="••••••••"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
              />
            </div>

            <button
              type="submit"
              className="btn btn-primary"
              style={{ width: "100%", padding: "10px" }}
              disabled={busy === "login"}
            >
              {busy === "login" ? "Signing In…" : "Sign In to Workspace"}
            </button>
          </form>

          <div className="quick-logins">
            <div className="quick-login-title">Quick Test Sign-In</div>
            <button
              type="button"
              className="btn btn-secondary btn-sm"
              onClick={() => {
                setEmail("yashikaa2405@gmail.com");
                setPassword("yashika");
              }}
            >
              Use Admin Account (yashikaa2405@gmail.com)
            </button>
            <button
              type="button"
              className="btn btn-secondary btn-sm"
              onClick={() => {
                setEmail("elena.garcia@acme.example");
                setPassword("demo");
              }}
            >
              Use Demo Analyst (elena.garcia@acme.example)
            </button>
          </div>

          <div
            style={{
              marginTop: 20,
              fontSize: 12,
              color: "var(--text-muted)",
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
              gap: 6,
            }}
          >
            <span
              className={`status-dot ${health ? "online" : "offline"}`}
            />
            {health ? "Backend API connected" : "Backend unreachable"}
            <span>({API_BASE})</span>
          </div>
        </div>
      </div>
    );
  }

  // ==========================================
  // 2. MAIN WORKSPACE (NORMAL, CLEAN DASHBOARD)
  // ==========================================
  return (
    <div className="app-container">
      {/* Top Header */}
      <header className="app-header">
        <div className="header-inner">
          <div className="brand">
            <div className="brand-icon">DS</div>
            <div>
              <div className="brand-title">DocuSentinel</div>
              <div className="brand-subtitle">Enterprise Document Operations</div>
            </div>
          </div>

          <div className="header-right">
            <span
              className="badge badge-ready"
              style={{ display: "flex", alignItems: "center", gap: 5 }}
            >
              <span className="status-dot online" />
              {health?.provider ? `AI: ${health.provider}` : "API Ready"}
            </span>

            {currentUser && (
              <span className="badge badge-neutral">
                {currentUser.email} ({currentUser.role})
              </span>
            )}

            <button
              className="btn-icon"
              onClick={toggleTheme}
              title={`Switch to ${theme === "dark" ? "light" : "dark"} mode`}
            >
              {theme === "dark" ? <Sun size={16} /> : <Moon size={16} />}
            </button>

            <button
              className="btn btn-secondary btn-sm"
              onClick={handleLogout}
              title="Sign Out"
            >
              <LogOut size={14} />
              Sign Out
            </button>
          </div>
        </div>
      </header>

      {/* Main Tabs Navigation */}
      <nav className="tabs-bar">
        <div className="tabs-inner">
          <button
            className={`tab-btn ${activeTab === "documents" ? "active" : ""}`}
            onClick={() => setActiveTab("documents")}
          >
            <FileText size={16} />
            Documents
            <span className="tab-badge">{stats.totalDocs}</span>
          </button>

          <button
            className={`tab-btn ${activeTab === "analyst" ? "active" : ""}`}
            onClick={() => setActiveTab("analyst")}
          >
            <Bot size={16} />
            AI Analyst
          </button>

          <button
            className={`tab-btn ${activeTab === "search" ? "active" : ""}`}
            onClick={() => setActiveTab("search")}
          >
            <SearchIcon size={16} />
            Evidence Search
          </button>

          <button
            className={`tab-btn ${activeTab === "compliance" ? "active" : ""}`}
            onClick={() => setActiveTab("compliance")}
          >
            <ShieldAlert size={16} />
            Compliance &amp; Policies
            {stats.openFindings > 0 && (
              <span className="tab-badge" style={{ color: "var(--danger)" }}>
                {stats.openFindings}
              </span>
            )}
          </button>

          <button
            className={`tab-btn ${activeTab === "compare" ? "active" : ""}`}
            onClick={() => setActiveTab("compare")}
          >
            <GitCompare size={16} />
            Version Compare
          </button>

          <button
            className={`tab-btn ${activeTab === "audit" ? "active" : ""}`}
            onClick={() => setActiveTab("audit")}
          >
            <History size={16} />
            Audit Trail
          </button>
        </div>
      </nav>

      {/* Main Container */}
      <main className="main-content">
        {/* Notice & Error Notifications */}
        {notice && (
          <div className="alert-banner alert-success">
            <span>{notice}</span>
            <button
              className="btn-icon"
              style={{ border: "none" }}
              onClick={() => setNotice(null)}
            >
              <X size={14} />
            </button>
          </div>
        )}

        {error && (
          <div className="alert-banner alert-error">
            <span>{error}</span>
            <button
              className="btn-icon"
              style={{ border: "none" }}
              onClick={() => setError(null)}
            >
              <X size={14} />
            </button>
          </div>
        )}

        {/* Global Summary Stats */}
        <section className="stats-grid">
          <div className="stat-box">
            <div
              className="stat-icon"
              style={{ backgroundColor: "var(--primary-soft)", color: "var(--primary)" }}
            >
              <FileText size={20} />
            </div>
            <div>
              <div className="stat-val">{stats.totalDocs}</div>
              <div className="stat-lbl">Total Documents ({stats.readyDocs} ready)</div>
            </div>
          </div>

          <div className="stat-box">
            <div
              className="stat-icon"
              style={{ backgroundColor: "var(--warning-soft)", color: "var(--warning)" }}
            >
              <AlertTriangle size={20} />
            </div>
            <div>
              <div className="stat-val">{stats.openFindings}</div>
              <div className="stat-lbl">Open Policy Findings</div>
            </div>
          </div>

          <div className="stat-box">
            <div
              className="stat-icon"
              style={{ backgroundColor: "var(--danger-soft)", color: "var(--danger)" }}
            >
              <ShieldAlert size={20} />
            </div>
            <div>
              <div className="stat-val">{stats.criticalFindings}</div>
              <div className="stat-lbl">Critical Severity Risks</div>
            </div>
          </div>

          <div className="stat-box">
            <div
              className="stat-icon"
              style={{ backgroundColor: "var(--success-soft)", color: "var(--success)" }}
            >
              <Activity size={20} />
            </div>
            <div>
              <div className="stat-val">{health?.provider || "Groq"}</div>
              <div className="stat-lbl">AI Reasoning Engine</div>
            </div>
          </div>
        </section>

        {/* ==================================================== */}
        {/* TAB 1: DOCUMENTS & INGESTION                        */}
        {/* ==================================================== */}
        {activeTab === "documents" && (
          <div>
            {/* Upload Box */}
            <div className="card">
              <div className="card-header">
                <div>
                  <div className="card-title">
                    <UploadCloud size={18} /> Ingest New Document
                  </div>
                  <div className="card-subtitle">
                    Upload a contract, policy, or spreadsheet to extract text, create embeddings, and run compliance checks.
                  </div>
                </div>
              </div>

              <form onSubmit={handleUpload}>
                <div style={{ display: "grid", gridTemplateColumns: "1fr 220px", gap: 16 }}>
                  <div
                    className="file-dropzone"
                    onClick={() => fileInputRef.current?.click()}
                  >
                    <input
                      ref={fileInputRef}
                      type="file"
                      accept=".pdf,.docx,.txt,.csv,.xlsx,.png,.jpg,.jpeg,.webp"
                      style={{ display: "none" }}
                      onChange={(e) => setSelectedFile(e.target.files?.[0] || null)}
                    />
                    <UploadCloud size={28} style={{ color: "var(--primary)", margin: "0 auto 8px" }} />
                    <div style={{ fontWeight: 600 }}>
                      {selectedFile ? selectedFile.name : "Choose a document or drag it here"}
                    </div>
                    <div style={{ fontSize: 12, color: "var(--text-muted)", marginTop: 4 }}>
                      {selectedFile
                        ? `${Math.round(selectedFile.size / 1024)} KB`
                        : "Supports PDF, DOCX, TXT, CSV, XLSX, and images (Max 25MB)"}
                    </div>
                  </div>

                  <div style={{ display: "flex", flexDirection: "column", justifyContent: "space-between" }}>
                    <div className="form-group">
                      <label className="form-label">Document Classification</label>
                      <select
                        className="select"
                        value={uploadDocType}
                        onChange={(e) => setUploadDocType(e.target.value)}
                      >
                        <option value="Contract">Vendor Contract</option>
                        <option value="Policy">Security Policy</option>
                        <option value="SOP">Standard Operating Procedure</option>
                        <option value="Financial">Financial Statement</option>
                        <option value="Unclassified">Unclassified</option>
                      </select>
                    </div>

                    <button
                      type="submit"
                      className="btn btn-primary"
                      disabled={!selectedFile || busy === "upload"}
                      style={{ width: "100%", padding: "10px" }}
                    >
                      {busy === "upload" ? "Processing & Indexing…" : "Upload & Analyze"}
                    </button>
                  </div>
                </div>
              </form>
            </div>

            {/* Documents List */}
            <div className="card">
              <div className="card-header">
                <div>
                  <div className="card-title">
                    <FileText size={18} /> Ingested Documents
                  </div>
                  <div className="card-subtitle">
                    Repository of parsed files, their processing statuses, and derived chunks.
                  </div>
                </div>
                <button
                  className="btn btn-secondary btn-sm"
                  onClick={() => void loadWorkspace()}
                >
                  <RefreshCw size={14} /> Refresh
                </button>
              </div>

              {documents.length === 0 ? (
                <div style={{ padding: "40px 0", textAlign: "center", color: "var(--text-muted)" }}>
                  <FileText size={40} style={{ margin: "0 auto 12px", opacity: 0.4 }} />
                  <div>No documents uploaded yet. Upload your first document above.</div>
                </div>
              ) : (
                <div className="table-responsive">
                  <table className="data-table">
                    <thead>
                      <tr>
                        <th>Title</th>
                        <th>Type</th>
                        <th>Status</th>
                        <th>Version</th>
                        <th>Uploaded</th>
                        <th style={{ textAlign: "right" }}>Actions</th>
                      </tr>
                    </thead>
                    <tbody>
                      {documents.map((doc) => (
                        <tr key={doc.id}>
                          <td>
                            <div style={{ fontWeight: 600 }}>{doc.title}</div>
                            <div style={{ fontSize: 11, color: "var(--text-muted)" }}>
                              ID: {doc.id.slice(0, 13)}…
                            </div>
                          </td>
                          <td>
                            <span className="badge badge-neutral">
                              {doc.document_type || "Unclassified"}
                            </span>
                          </td>
                          <td>
                            <span className={`badge ${statusBadgeClass(doc.status)}`}>
                              {doc.status}
                            </span>
                          </td>
                          <td>v{doc.latest_version || 1}</td>
                          <td>
                            {doc.created_at
                              ? new Date(doc.created_at).toLocaleDateString()
                              : "—"}
                          </td>
                          <td style={{ textAlign: "right" }}>
                            <div style={{ display: "inline-flex", gap: 6 }}>
                              <button
                                className="btn btn-secondary btn-sm"
                                title="Inspect extracted text & chunks"
                                onClick={() => openInspectModal(doc)}
                              >
                                <Eye size={13} /> View Chunks
                              </button>
                              <button
                                className="btn btn-secondary btn-sm"
                                title="Reprocess document parsing"
                                disabled={busy === `process-${doc.id}`}
                                onClick={() => handleReprocess(doc.id)}
                              >
                                <RefreshCw size={13} /> Reprocess
                              </button>
                              <button
                                className="btn btn-secondary btn-sm"
                                style={{ color: "var(--danger)" }}
                                title="Delete document"
                                disabled={busy === `delete-${doc.id}`}
                                onClick={() => handleDeleteDocument(doc.id, doc.title)}
                              >
                                <Trash2 size={13} />
                              </button>
                            </div>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          </div>
        )}

        {/* ==================================================== */}
        {/* TAB 2: AI ANALYST (GROUNDED Q&A)                    */}
        {/* ==================================================== */}
        {activeTab === "analyst" && (
          <div className="card">
            <div className="card-header">
              <div>
                <div className="card-title">
                  <Bot size={18} /> Enterprise AI Analyst
                </div>
                <div className="card-subtitle">
                  Ask questions about ingested contracts and policies. Every claim is strictly grounded in retrieved document evidence with citations.
                </div>
              </div>
            </div>

            <form onSubmit={handleAskAnalyst}>
              <div className="form-group">
                <label className="form-label">Your Question</label>
                <textarea
                  className="textarea"
                  value={analystQuestion}
                  onChange={(e) => setAnalystQuestion(e.target.value)}
                  placeholder="Ask a question about termination notice, indemnification, liability caps, or data retention..."
                  rows={3}
                  required
                />
              </div>

              {/* Sample Prompts */}
              <div style={{ marginBottom: 16 }}>
                <span style={{ fontSize: 12, color: "var(--text-muted)", marginRight: 8 }}>
                  Sample questions:
                </span>
                <div style={{ display: "inline-flex", flexWrap: "wrap", gap: 6, marginTop: 4 }}>
                  {[
                    "What is the required termination notice period?",
                    "What are the confidentiality and non-disclosure obligations?",
                    "Are there data retention limits specified?",
                    "What is the governing law and dispute jurisdiction?",
                  ].map((sample) => (
                    <button
                      key={sample}
                      type="button"
                      className="btn btn-secondary btn-sm"
                      style={{ fontSize: 11 }}
                      onClick={() => setAnalystQuestion(sample)}
                    >
                      {sample}
                    </button>
                  ))}
                </div>
              </div>

              <button
                type="submit"
                className="btn btn-primary"
                disabled={busy === "analyst"}
                style={{ display: "inline-flex", gap: 8 }}
              >
                <Bot size={15} />
                {busy === "analyst" ? "Retrieving & Analyzing Evidence…" : "Ask AI Analyst"}
              </button>
            </form>

            {/* Answer Display */}
            {analystAnswer && (
              <div
                style={{
                  marginTop: 24,
                  padding: 20,
                  backgroundColor: "var(--bg-muted)",
                  borderRadius: "var(--radius)",
                  border: "1px solid var(--border)",
                }}
              >
                <div
                  style={{
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "space-between",
                    marginBottom: 12,
                    paddingBottom: 8,
                    borderBottom: "1px solid var(--border)",
                  }}
                >
                  <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                    <span className="badge badge-purple">Model: {analystAnswer.model}</span>
                    <span className="badge badge-neutral">
                      Confidence: {Math.round(analystAnswer.confidence * 100)}%
                    </span>
                    <span className="badge badge-neutral">
                      Latency: {analystAnswer.latency_ms}ms
                    </span>
                  </div>
                  {analystAnswer.insufficient_evidence && (
                    <span className="badge badge-review">Requires More Evidence</span>
                  )}
                </div>

                <div
                  style={{
                    fontSize: 14.5,
                    lineHeight: 1.6,
                    whiteSpace: "pre-wrap",
                    color: "var(--text-main)",
                  }}
                >
                  {analystAnswer.answer}
                </div>

                {/* Citations */}
                {analystAnswer.citations && analystAnswer.citations.length > 0 && (
                  <div style={{ marginTop: 20 }}>
                    <div style={{ fontSize: 13, fontWeight: 600, color: "var(--text-muted)" }}>
                      Source Citations ({analystAnswer.citations.length}):
                    </div>
                    {analystAnswer.citations.map((cite, i) => (
                      <div key={i} className="citation-card">
                        <div className="citation-header">
                          <span>
                            📄 {cite.document_title} (v{cite.version})
                          </span>
                          <span style={{ fontSize: 11, color: "var(--text-muted)" }}>
                            Page {cite.page || 1} • {cite.section || "General"}
                          </span>
                        </div>
                        <div className="citation-excerpt">
                          &ldquo;{cite.excerpt}&rdquo;
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            )}
          </div>
        )}

        {/* ==================================================== */}
        {/* TAB 3: EVIDENCE SEARCH                              */}
        {/* ==================================================== */}
        {activeTab === "search" && (
          <div className="card">
            <div className="card-header">
              <div>
                <div className="card-title">
                  <SearchIcon size={18} /> Hybrid Evidence Retrieval
                </div>
                <div className="card-subtitle">
                  Combines dense vector embeddings with exact keyword BM25 retrieval to locate exact clauses across all documents.
                </div>
              </div>
            </div>

            <form onSubmit={handleSearch}>
              <div style={{ display: "grid", gridTemplateColumns: "1fr 200px 140px", gap: 12 }}>
                <div>
                  <input
                    type="text"
                    className="input"
                    value={searchQuery}
                    onChange={(e) => setSearchQuery(e.target.value)}
                    placeholder="Search clauses, terms, warranties, termination..."
                    required
                  />
                </div>
                <div>
                  <select
                    className="select"
                    value={searchDocType}
                    onChange={(e) => setSearchDocType(e.target.value)}
                  >
                    <option value="">All Document Types</option>
                    <option value="Contract">Contracts</option>
                    <option value="Policy">Policies</option>
                    <option value="SOP">SOPs</option>
                  </select>
                </div>
                <button
                  type="submit"
                  className="btn btn-primary"
                  disabled={busy === "search"}
                >
                  <SearchIcon size={14} />
                  {busy === "search" ? "Searching…" : "Search"}
                </button>
              </div>
            </form>

            {/* Results */}
            <div style={{ marginTop: 24 }}>
              {searchResults.length === 0 ? (
                <div style={{ padding: "40px 0", textAlign: "center", color: "var(--text-muted)" }}>
                  <SearchIcon size={36} style={{ margin: "0 auto 12px", opacity: 0.3 }} />
                  <div>Type a query above to search grounded evidence with page citations.</div>
                </div>
              ) : (
                <div>
                  <div style={{ fontSize: 13, color: "var(--text-muted)", marginBottom: 12 }}>
                    Found {searchResults.length} relevant clause(s) in {searchLatency}ms:
                  </div>
                  {searchResults.map((res, index) => (
                    <div
                      key={index}
                      style={{
                        padding: 16,
                        backgroundColor: "var(--bg-muted)",
                        borderRadius: "var(--radius)",
                        border: "1px solid var(--border)",
                        marginBottom: 12,
                      }}
                    >
                      <div
                        style={{
                          display: "flex",
                          alignItems: "center",
                          justifyContent: "space-between",
                          marginBottom: 8,
                        }}
                      >
                        <div style={{ fontWeight: 600 }}>
                          📄 {res.citation.document_title} (v{res.citation.version})
                        </div>
                        <div style={{ display: "flex", gap: 6 }}>
                          <span className="badge badge-purple">
                            Fused Score: {Math.round(res.fused_score * 100)}%
                          </span>
                          <span className="badge badge-neutral">
                            Keyword: {Math.round(res.keyword_score * 100)}%
                          </span>
                          <span className="badge badge-neutral">
                            Semantic: {Math.round(res.semantic_score * 100)}%
                          </span>
                        </div>
                      </div>

                      <div
                        style={{
                          fontSize: 13.5,
                          color: "var(--text-main)",
                          lineHeight: 1.5,
                          fontStyle: "italic",
                          borderLeft: "3px solid var(--primary)",
                          paddingLeft: 12,
                          margin: "8px 0",
                        }}
                      >
                        &ldquo;{res.citation.excerpt}&rdquo;
                      </div>

                      <div
                        style={{
                          fontSize: 12,
                          color: "var(--text-muted)",
                          display: "flex",
                          justifyContent: "space-between",
                          marginTop: 8,
                        }}
                      >
                        <span>
                          Location: Page {res.citation.page || 1} • {res.citation.section || "General"}
                        </span>
                        <span>{res.match_reason}</span>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        )}

        {/* ==================================================== */}
        {/* TAB 4: COMPLIANCE & POLICIES                        */}
        {/* ==================================================== */}
        {activeTab === "compliance" && (
          <div>
            {/* Header with Export */}
            <div className="card">
              <div className="card-header">
                <div>
                  <div className="card-title">
                    <ShieldAlert size={18} /> Compliance Review Queue &amp; Findings
                  </div>
                  <div className="card-subtitle">
                    Automated rule evaluations mapped to contractual clauses. Human decisions are recorded in the audit trail.
                  </div>
                </div>
                <div style={{ display: "flex", gap: 8 }}>
                  <a
                    href={api.getExportFindingsUrl(token)}
                    target="_blank"
                    rel="noreferrer"
                    className="btn btn-secondary btn-sm"
                  >
                    <Download size={14} /> Export Findings (.md)
                  </a>
                  <button
                    className="btn btn-secondary btn-sm"
                    onClick={() => void loadWorkspace()}
                  >
                    <RefreshCw size={14} /> Refresh
                  </button>
                </div>
              </div>

              {/* Filters */}
              <div style={{ display: "flex", gap: 12, marginBottom: 16 }}>
                <div>
                  <select
                    className="select"
                    value={findingSeverityFilter}
                    onChange={(e) => setFindingSeverityFilter(e.target.value)}
                  >
                    <option value="">All Severities</option>
                    <option value="Critical">Critical</option>
                    <option value="High">High</option>
                    <option value="Medium">Medium</option>
                    <option value="Low">Low</option>
                  </select>
                </div>
                <div>
                  <select
                    className="select"
                    value={findingStatusFilter}
                    onChange={(e) => setFindingStatusFilter(e.target.value)}
                  >
                    <option value="">All Statuses</option>
                    <option value="Needs Review">Needs Review</option>
                    <option value="Approved">Approved</option>
                    <option value="Escalated">Escalated</option>
                    <option value="Rejected">Rejected</option>
                  </select>
                </div>
              </div>

              {/* Findings List */}
              {findings.length === 0 ? (
                <div style={{ padding: "40px 0", textAlign: "center", color: "var(--text-muted)" }}>
                  <CheckCircle2 size={36} style={{ margin: "0 auto 12px", color: "var(--success)", opacity: 0.8 }} />
                  <div>No findings matching criteria. Upload a document to trigger automated policy evaluation.</div>
                </div>
              ) : (
                <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
                  {findings.map((f) => (
                    <div
                      key={f.id}
                      style={{
                        padding: 16,
                        backgroundColor: "var(--bg-muted)",
                        borderRadius: "var(--radius)",
                        border: "1px solid var(--border)",
                      }}
                    >
                      <div
                        style={{
                          display: "flex",
                          alignItems: "center",
                          justifyContent: "space-between",
                          marginBottom: 8,
                        }}
                      >
                        <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                          <span className={`badge ${severityBadgeClass(f.severity)}`}>
                            {f.severity} Risk
                          </span>
                          <span style={{ fontWeight: 600 }}>
                            {f.policy_name || f.policy_id}
                          </span>
                        </div>
                        <span className={`badge ${statusBadgeClass(f.status)}`}>
                          Status: {f.status}
                        </span>
                      </div>

                      <div style={{ fontSize: 14, fontWeight: 500, margin: "6px 0" }}>
                        {f.finding_summary}
                      </div>

                      <div
                        style={{
                          fontSize: 13,
                          color: "var(--text-muted)",
                          backgroundColor: "var(--bg-card)",
                          padding: "8px 12px",
                          borderRadius: 6,
                          border: "1px solid var(--border)",
                          margin: "8px 0",
                        }}
                      >
                        <strong>Evidence:</strong> {f.evidence_text}
                      </div>

                      {f.recommended_action && (
                        <div style={{ fontSize: 12.5, color: "var(--text-muted)", marginBottom: 10 }}>
                          💡 <strong>Recommended Action:</strong> {f.recommended_action}
                        </div>
                      )}

                      {/* Actions */}
                      <div
                        style={{
                          display: "flex",
                          alignItems: "center",
                          justifyContent: "space-between",
                          marginTop: 10,
                          paddingTop: 8,
                          borderTop: "1px solid var(--border)",
                        }}
                      >
                        <div style={{ fontSize: 11, color: "var(--text-muted)" }}>
                          Confidence: {Math.round(f.confidence_score * 100)}% • ID: {f.id.slice(0, 8)}
                        </div>

                        {f.status !== "Approved" && (
                          <div style={{ display: "flex", gap: 6 }}>
                            {reviewingFindingId === f.id ? (
                              <div style={{ display: "flex", gap: 6, alignItems: "center" }}>
                                <input
                                  type="text"
                                  className="input"
                                  style={{ width: 220, padding: "4px 8px", fontSize: 12 }}
                                  placeholder="Review comment..."
                                  value={reviewComment}
                                  onChange={(e) => setReviewComment(e.target.value)}
                                />
                                <button
                                  className="btn btn-primary btn-sm"
                                  disabled={busy === `review-${f.id}`}
                                  onClick={() => handleReviewFinding(f.id, "Approved")}
                                >
                                  Confirm Approve
                                </button>
                                <button
                                  className="btn btn-danger btn-sm"
                                  disabled={busy === `review-${f.id}`}
                                  onClick={() => handleReviewFinding(f.id, "Escalated")}
                                >
                                  Escalate
                                </button>
                                <button
                                  className="btn btn-secondary btn-sm"
                                  onClick={() => {
                                    setReviewingFindingId(null);
                                    setReviewComment("");
                                  }}
                                >
                                  Cancel
                                </button>
                              </div>
                            ) : (
                              <>
                                <button
                                  className="btn btn-secondary btn-sm"
                                  onClick={() => setReviewingFindingId(f.id)}
                                >
                                  Add Decision &amp; Comment
                                </button>
                                <button
                                  className="btn btn-primary btn-sm"
                                  disabled={busy === `review-${f.id}`}
                                  onClick={() => handleReviewFinding(f.id, "Approved")}
                                >
                                  <CheckCircle2 size={13} /> Quick Approve
                                </button>
                              </>
                            )}
                          </div>
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>

            {/* Active Policies Table */}
            <div className="card">
              <div className="card-header">
                <div className="card-title">
                  <Shield size={18} /> Active Compliance Rules &amp; Policy Definitions
                </div>
              </div>
              <div className="table-responsive">
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Rule ID</th>
                      <th>Policy Name</th>
                      <th>Rule Type</th>
                      <th>Description</th>
                      <th>Status</th>
                    </tr>
                  </thead>
                  <tbody>
                    {policies.map((pol) => (
                      <tr key={pol.id}>
                        <td>
                          <code>{pol.id}</code>
                        </td>
                        <td style={{ fontWeight: 600 }}>{pol.name}</td>
                        <td>
                          <span className="badge badge-neutral">{pol.rule_type}</span>
                        </td>
                        <td style={{ fontSize: 12.5, color: "var(--text-muted)" }}>
                          {pol.description}
                        </td>
                        <td>
                          <span className={`badge ${pol.active ? "badge-ready" : "badge-neutral"}`}>
                            {pol.active ? "Active" : "Disabled"}
                          </span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        )}

        {/* ==================================================== */}
        {/* TAB 5: VERSION COMPARE                              */}
        {/* ==================================================== */}
        {activeTab === "compare" && (
          <div className="card">
            <div className="card-header">
              <div>
                <div className="card-title">
                  <GitCompare size={18} /> Contract Version Comparison
                </div>
                <div className="card-subtitle">
                  Compare clauses between two document versions to detect additions, deletions, and risk changes before approval.
                </div>
              </div>
            </div>

            <form onSubmit={handleCompare}>
              <div style={{ display: "grid", gridTemplateColumns: "1fr 100px 100px 140px", gap: 12 }}>
                <div>
                  <select
                    className="select"
                    value={compareDocId}
                    onChange={(e) => setCompareDocId(e.target.value)}
                    required
                  >
                    <option value="">Select a Document to Compare</option>
                    {documents.map((d) => (
                      <option key={d.id} value={d.id}>
                        {d.title} (v{d.latest_version || 1})
                      </option>
                    ))}
                  </select>
                </div>
                <div>
                  <input
                    type="number"
                    min="1"
                    className="input"
                    placeholder="From v"
                    value={fromVer}
                    onChange={(e) => setFromVer(e.target.value)}
                    title="From Version"
                  />
                </div>
                <div>
                  <input
                    type="number"
                    min="1"
                    className="input"
                    placeholder="To v"
                    value={toVer}
                    onChange={(e) => setToVer(e.target.value)}
                    title="To Version"
                  />
                </div>
                <button
                  type="submit"
                  className="btn btn-primary"
                  disabled={busy === "compare" || !compareDocId}
                >
                  <GitCompare size={14} />
                  {busy === "compare" ? "Comparing…" : "Compare"}
                </button>
              </div>
            </form>

            {/* Comparison Results */}
            {comparison && (
              <div style={{ marginTop: 24 }}>
                <div
                  style={{
                    padding: 12,
                    backgroundColor: "var(--primary-soft)",
                    borderRadius: "var(--radius)",
                    color: "var(--primary-text)",
                    fontWeight: 600,
                    marginBottom: 16,
                  }}
                >
                  {comparison.summary}
                </div>

                {comparison.changes.length === 0 ? (
                  <div style={{ padding: "20px 0", textAlign: "center", color: "var(--text-muted)" }}>
                    No textual differences detected between version {fromVer} and version {toVer}.
                  </div>
                ) : (
                  <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
                    {comparison.changes.map((ch, idx) => (
                      <div
                        key={idx}
                        style={{
                          padding: 14,
                          backgroundColor: "var(--bg-muted)",
                          borderRadius: "var(--radius)",
                          border: "1px solid var(--border)",
                        }}
                      >
                        <div
                          style={{
                            display: "flex",
                            alignItems: "center",
                            justifyContent: "space-between",
                            marginBottom: 6,
                          }}
                        >
                          <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                            <span
                              className={`badge ${
                                ch.change_type === "Added"
                                  ? "badge-ready"
                                  : ch.change_type === "Removed"
                                  ? "badge-failed"
                                  : "badge-purple"
                              }`}
                            >
                              {ch.change_type}
                            </span>
                            <span style={{ fontWeight: 600 }}>{ch.topic}</span>
                          </div>
                          <span className={`badge ${severityBadgeClass(ch.severity)}`}>
                            {ch.severity} Severity
                          </span>
                        </div>

                        <div style={{ fontSize: 13, color: "var(--text-muted)", marginBottom: 8 }}>
                          {ch.explanation}
                        </div>

                        <div
                          style={{
                            display: "grid",
                            gridTemplateColumns: "1fr 1fr",
                            gap: 12,
                            fontSize: 12.5,
                          }}
                        >
                          <div
                            style={{
                              padding: 8,
                              backgroundColor: "var(--bg-card)",
                              borderRadius: 4,
                              border: "1px solid var(--border)",
                            }}
                          >
                            <strong>Version {fromVer} (Before):</strong>
                            <div style={{ color: "var(--text-muted)", marginTop: 4 }}>
                              {ch.before || "(None)"}
                            </div>
                          </div>
                          <div
                            style={{
                              padding: 8,
                              backgroundColor: "var(--bg-card)",
                              borderRadius: 4,
                              border: "1px solid var(--border)",
                            }}
                          >
                            <strong>Version {toVer} (After):</strong>
                            <div style={{ color: "var(--text-muted)", marginTop: 4 }}>
                              {ch.after || "(None)"}
                            </div>
                          </div>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            )}
          </div>
        )}

        {/* ==================================================== */}
        {/* TAB 6: AUDIT TRAIL                                  */}
        {/* ==================================================== */}
        {activeTab === "audit" && (
          <div className="card">
            <div className="card-header">
              <div>
                <div className="card-title">
                  <History size={18} /> Immutable Audit Trail
                </div>
                <div className="card-subtitle">
                  Append-only event log capturing every document upload, search query, AI analysis, policy evaluation, and reviewer decision.
                </div>
              </div>
              <button
                className="btn btn-secondary btn-sm"
                onClick={() => void loadAuditLogs()}
              >
                <RefreshCw size={14} /> Refresh Logs
              </button>
            </div>

            {auditLogs.length === 0 ? (
              <div style={{ padding: "40px 0", textAlign: "center", color: "var(--text-muted)" }}>
                <History size={36} style={{ margin: "0 auto 12px", opacity: 0.3 }} />
                <div>No audit logs recorded yet. User actions will be logged automatically.</div>
              </div>
            ) : (
              <div className="table-responsive">
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Timestamp</th>
                      <th>Actor</th>
                      <th>Action</th>
                      <th>Resource Type</th>
                      <th>Outcome</th>
                      <th>Correlation ID</th>
                    </tr>
                  </thead>
                  <tbody>
                    {auditLogs.map((log) => (
                      <tr key={log.id}>
                        <td style={{ whiteSpace: "nowrap", fontSize: 12 }}>
                          {new Date(log.created_at).toLocaleString()}
                        </td>
                        <td>
                          <strong>{log.actor}</strong>
                        </td>
                        <td>
                          <span className="badge badge-purple">{log.action}</span>
                        </td>
                        <td>
                          <span className="badge badge-neutral">
                            {log.resource_type}
                            {log.resource_id ? ` #${log.resource_id.slice(0, 6)}` : ""}
                          </span>
                        </td>
                        <td>
                          <span
                            className={`badge ${
                              log.outcome.toLowerCase() === "success"
                                ? "badge-ready"
                                : "badge-failed"
                            }`}
                          >
                            {log.outcome}
                          </span>
                        </td>
                        <td style={{ fontSize: 11, color: "var(--text-muted)", fontFamily: "monospace" }}>
                          {log.correlation_id ? log.correlation_id.slice(0, 8) : "—"}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        )}
      </main>

      {/* ==================================================== */}
      {/* MODAL: DOCUMENT CHUNKS INSPECTOR                    */}
      {/* ==================================================== */}
      {inspectingDoc && (
        <div className="modal-overlay" onClick={() => setInspectingDoc(null)}>
          <div className="modal-content" onClick={(e) => e.stopPropagation()}>
            <div className="modal-header">
              <div>
                <div style={{ fontWeight: 700, fontSize: 16 }}>
                  Extracted Document Chunks: {inspectingDoc.title}
                </div>
                <div style={{ fontSize: 12, color: "var(--text-muted)" }}>
                  Parsed content &amp; vector blocks (v{inspectingDoc.latest_version || 1})
                </div>
              </div>
              <button
                className="btn-icon"
                onClick={() => setInspectingDoc(null)}
              >
                <X size={16} />
              </button>
            </div>

            <div className="modal-body">
              {loadingChunks ? (
                <div style={{ padding: 40, textAlign: "center", color: "var(--text-muted)" }}>
                  Loading parsed document blocks…
                </div>
              ) : docChunks.length === 0 ? (
                <div style={{ padding: 30, textAlign: "center", color: "var(--text-muted)" }}>
                  No parsed chunks found for this document yet. Click &quot;Reprocess&quot; in the documents tab.
                </div>
              ) : (
                <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
                  <div style={{ fontSize: 13, color: "var(--text-muted)" }}>
                    Total Chunks: {docChunks.length}
                  </div>
                  {docChunks.map((chunk, index) => (
                    <div
                      key={chunk.id || index}
                      style={{
                        padding: 12,
                        backgroundColor: "var(--bg-muted)",
                        borderRadius: "var(--radius)",
                        border: "1px solid var(--border)",
                        fontSize: 13,
                      }}
                    >
                      <div
                        style={{
                          display: "flex",
                          alignItems: "center",
                          justifyContent: "space-between",
                          marginBottom: 6,
                          fontWeight: 600,
                        }}
                      >
                        <span>
                          Chunk #{index + 1} • {chunk.block_type || "paragraph"}
                        </span>
                        <span style={{ fontSize: 11, color: "var(--text-muted)" }}>
                          Page {chunk.page_number || 1} • {chunk.tokens} tokens
                        </span>
                      </div>
                      {chunk.section_heading && (
                        <div style={{ fontSize: 12, color: "var(--primary)", fontWeight: 600, marginBottom: 4 }}>
                          Heading: {chunk.section_heading}
                        </div>
                      )}
                      <div
                        style={{
                          color: "var(--text-main)",
                          lineHeight: 1.5,
                          whiteSpace: "pre-wrap",
                          fontSize: 12.5,
                        }}
                      >
                        {chunk.content}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>

            <div className="modal-footer">
              <button
                className="btn btn-secondary btn-sm"
                onClick={() => setInspectingDoc(null)}
              >
                Close Inspector
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
