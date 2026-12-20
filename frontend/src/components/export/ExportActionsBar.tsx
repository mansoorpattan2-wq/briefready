import { Copy, Download, FilePlus2, CheckSquare } from "lucide-react";

import { Button } from "@/components/common/Button";

interface ExportActionsBarProps {
  onCopyBrief: () => void;
  onCopyQuestions: () => void;
  onCopyDeliverables: () => void;
  onDownloadPdf: () => void;
  onNewAnalysis: () => void;
  isExportingPdf: boolean;
}

export function ExportActionsBar({
  onCopyBrief,
  onCopyQuestions,
  onCopyDeliverables,
  onDownloadPdf,
  onNewAnalysis,
  isExportingPdf,
}: ExportActionsBarProps) {
  return (
    <div className="flex flex-wrap items-center gap-2">
      <Button size="sm" onClick={onDownloadPdf} loading={isExportingPdf}>
        <Download className="h-3.5 w-3.5" />
        {isExportingPdf ? "Generating PDF..." : "Download PDF"}
      </Button>
      <Button variant="secondary" size="sm" onClick={onCopyBrief}>
        <Copy className="h-3.5 w-3.5" />
        Copy Brief
      </Button>
      <Button variant="secondary" size="sm" onClick={onCopyQuestions}>
        <Copy className="h-3.5 w-3.5" />
        Copy Questions
      </Button>
      <Button variant="secondary" size="sm" onClick={onCopyDeliverables}>
        <CheckSquare className="h-3.5 w-3.5" />
        Copy Deliverables
      </Button>
      <Button variant="ghost" size="sm" onClick={onNewAnalysis}>
        <FilePlus2 className="h-3.5 w-3.5" />
        New Analysis
      </Button>
    </div>
  );
}
