import React from "react";
import { AlertTriangle, RotateCcw } from "lucide-react";

import { Button } from "@/components/common/Button";

interface ErrorBoundaryState {
  hasError: boolean;
}

export class ErrorBoundary extends React.Component<
  { children: React.ReactNode },
  ErrorBoundaryState
> {
  constructor(props: { children: React.ReactNode }) {
    super(props);
    this.state = { hasError: false };
  }

  static getDerivedStateFromError(): ErrorBoundaryState {
    return { hasError: true };
  }

  handleReload = () => {
    this.setState({ hasError: false });
    window.location.reload();
  };

  render() {
    if (this.state.hasError) {
      return (
        <div className="min-h-screen bg-bg-primary flex items-center justify-center p-6">
          <div className="max-w-md w-full rounded-2xl border border-border-subtle bg-bg-card p-8 text-center shadow-elevated">
            <div className="mx-auto mb-4 flex h-12 w-12 items-center justify-center rounded-xl bg-status-missing/15 text-status-missing">
              <AlertTriangle className="h-6 w-6" />
            </div>
            <h1 className="text-xl font-bold text-text-primary mb-2">
              Something went wrong
            </h1>
            <p className="text-sm text-text-secondary mb-6">
              BriefReady encountered an unexpected display error. Reload the page to continue.
            </p>
            <Button onClick={this.handleReload}>
              <RotateCcw className="h-4 w-4" />
              Reload Application
            </Button>
          </div>
        </div>
      );
    }
    return this.props.children;
  }
}
