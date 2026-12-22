import { useState } from "react";
import { Copy, FolderOpen, Search, Trash2 } from "lucide-react";

import { Badge } from "@/components/common/Badge";
import { Button } from "@/components/common/Button";
import { Card } from "@/components/common/Card";
import {
  APPROVAL_STATUS_TEXT,
  type ApprovalStatus,
  type SavedProjectRecord,
} from "@/types/api";

interface ProjectHistoryViewProps {
  projects: SavedProjectRecord[];
  activeProjectId: string | null;
  onOpenProject: (id: string) => void;
  onDuplicateProject: (id: string) => void;
  onDeleteProject: (id: string) => void;
  onStartNew: () => void;
}

export function ProjectHistoryView({
  projects,
  activeProjectId,
  onOpenProject,
  onDuplicateProject,
  onDeleteProject,
  onStartNew,
}: ProjectHistoryViewProps) {
  const [query, setQuery] = useState("");
  const [statusFilter, setStatusFilter] = useState<"all" | ApprovalStatus>("all");
  const [confirmDeleteId, setConfirmDeleteId] = useState<string | null>(null);

  const filtered = projects.filter((p) => {
    const matchesStatus =
      statusFilter === "all" || p.approvalStatus === statusFilter;
    const q = query.trim().toLowerCase();
    const matchesQuery =
      !q ||
      p.title.toLowerCase().includes(q) ||
      p.category.toLowerCase().includes(q) ||
      p.analysis.original_request.toLowerCase().includes(q);
    return matchesStatus && matchesQuery;
  });

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-extrabold text-text-primary">
            Project History
          </h1>
          <p className="text-sm text-text-secondary mt-1">
            Saved locally in this browser&apos;s storage (`localStorage`). No cloud sync
            or account required.
          </p>
        </div>
        <Button size="sm" onClick={onStartNew}>
          New Analysis
        </Button>
      </div>

      {/* Search & Filter */}
      <div className="flex flex-col gap-3 sm:flex-row">
        <div className="relative flex-1">
          <Search className="absolute left-3 top-2.5 h-4 w-4 text-text-secondary" />
          <input
            type="search"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search projects by title, category, or original request..."
            aria-label="Search saved projects"
            className="w-full rounded-xl border border-border-subtle bg-bg-card pl-9 pr-3 py-2 text-sm text-text-primary placeholder:text-text-secondary/60 focus:border-accent-cyan/70 focus:outline-none"
          />
        </div>
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value as "all" | ApprovalStatus)}
          aria-label="Filter projects by approval status"
          className="rounded-xl border border-border-subtle bg-bg-card px-3 py-2 text-sm text-text-primary focus:border-accent-cyan/70 focus:outline-none"
        >
          <option value="all">All statuses</option>
          <option value="draft">Draft</option>
          <option value="awaiting_clarification">Awaiting clarification</option>
          <option value="awaiting_approval">Awaiting approval</option>
          <option value="changes_requested">Changes requested</option>
          <option value="approved">Approved</option>
        </select>
      </div>

      {filtered.length === 0 ? (
        <Card className="p-8 text-center space-y-2">
          <p className="text-sm font-semibold text-text-primary">
            {projects.length === 0 ? "No saved analyses yet" : "No projects match your filter"}
          </p>
          <p className="text-xs text-text-secondary">
            {projects.length === 0
              ? "Run an analysis to save it automatically in your local browser history."
              : "Try clearing your search query or changing the status filter."}
          </p>
        </Card>
      ) : (
        <div className="space-y-3">
          {filtered.map((proj) => {
            const isActive = proj.id === activeProjectId;
            return (
              <Card
                key={proj.id}
                className={`p-4 sm:p-5 space-y-3 ${
                  isActive ? "border-accent-cyan/50" : ""
                }`}
              >
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div className="min-w-0 space-y-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <h2 className="text-base font-bold text-text-primary">
                        {proj.title}
                      </h2>
                      {isActive && <Badge variant="cyan">Active</Badge>}
                      <Badge variant="neutral">{proj.category}</Badge>
                      <Badge variant="violet">
                        {APPROVAL_STATUS_TEXT[proj.approvalStatus]}
                      </Badge>
                    </div>
                    <p className="text-xs text-text-secondary">
                      Analyzed {new Date(proj.createdAt).toLocaleString()} · Updated{" "}
                      {new Date(proj.updatedAt).toLocaleString()}
                    </p>
                    <p className="text-xs text-text-secondary line-clamp-2 italic">
                      &ldquo;{proj.analysis.original_request}&rdquo;
                    </p>
                  </div>

                  <div className="flex flex-wrap items-center gap-1.5 shrink-0">
                    <Button size="sm" onClick={() => onOpenProject(proj.id)}>
                      <FolderOpen className="h-3.5 w-3.5" />
                      Open
                    </Button>
                    <Button
                      size="sm"
                      variant="secondary"
                      onClick={() => onDuplicateProject(proj.id)}
                    >
                      <Copy className="h-3.5 w-3.5" />
                      Duplicate
                    </Button>
                    {confirmDeleteId === proj.id ? (
                      <div className="flex items-center gap-1">
                        <Button
                          size="sm"
                          variant="danger"
                          onClick={() => {
                            onDeleteProject(proj.id);
                            setConfirmDeleteId(null);
                          }}
                        >
                          Confirm Delete
                        </Button>
                        <Button
                          size="sm"
                          variant="ghost"
                          onClick={() => setConfirmDeleteId(null)}
                        >
                          Cancel
                        </Button>
                      </div>
                    ) : (
                      <button
                        type="button"
                        aria-label={`Delete project ${proj.title}`}
                        onClick={() => setConfirmDeleteId(proj.id)}
                        className="flex h-8 w-8 items-center justify-center rounded-lg text-text-secondary hover:text-status-missing hover:bg-status-missing/10"
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </button>
                    )}
                  </div>
                </div>

                <div className="flex flex-wrap items-center gap-2 text-[11px] text-text-secondary">
                  <span className="text-status-confirmed font-semibold">
                    {proj.analysis.summary.confirmed_count} Confirmed
                  </span>
                  <span>·</span>
                  <span className="text-status-unclear font-semibold">
                    {proj.analysis.summary.unclear_count} Unclear
                  </span>
                  <span>·</span>
                  <span className="text-status-missing font-semibold">
                    {proj.analysis.summary.missing_count} Missing
                  </span>
                  <span>·</span>
                  <span>{proj.questions.length} Questions</span>
                  <span>·</span>
                  <span>{proj.deliverables.length} Deliverables</span>
                </div>
              </Card>
            );
          })}
        </div>
      )}
    </div>
  );
}
