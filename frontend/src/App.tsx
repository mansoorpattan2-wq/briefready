import { BrowserRouter, Route, Routes } from "react-router-dom";
import { Toaster } from "sonner";

import { ErrorBoundary } from "@/components/common/ErrorBoundary";
import { AppFooter } from "@/components/layout/AppFooter";
import { AppHeader } from "@/components/layout/AppHeader";
import { useAnalysisSession } from "@/hooks/useAnalysisSession";
import { useTheme } from "@/hooks/useTheme";
import { AboutPage } from "@/pages/AboutPage";
import { HowItWorksPage } from "@/pages/HowItWorksPage";
import { WorkspacePage } from "@/pages/WorkspacePage";

function AppShell() {
  const { theme, toggleTheme } = useTheme();
  const session = useAnalysisSession();

  return (
    <div className="flex min-h-screen flex-col bg-bg-primary text-text-primary transition-colors duration-150">
      <AppHeader
        theme={theme}
        onToggleTheme={toggleTheme}
        hasActiveAnalysis={Boolean(session.originalAnalysis)}
        onNewAnalysis={session.resetAll}
      />

      <div className="flex flex-1 flex-col">
        <Routes>
          <Route
            path="/"
            element={
              <WorkspacePage
                originalAnalysis={session.originalAnalysis}
                editedBrief={session.editedBrief}
                deliverables={session.deliverables}
                hasUnsavedChanges={session.hasUnsavedChanges}
                onSetNewAnalysis={session.setNewAnalysis}
                onUpdateBrief={session.updateBrief}
                onSaveBrief={session.saveBriefChanges}
                onResetBrief={session.resetToGenerated}
                onToggleDeliverableCompleted={session.toggleDeliverableCompleted}
                onToggleDeliverableStatus={session.toggleDeliverableStatus}
                onAddDeliverable={session.addDeliverable}
                onRemoveDeliverable={session.removeDeliverable}
                onNewAnalysis={session.resetAll}
              />
            }
          />
          <Route path="/how-it-works" element={<HowItWorksPage />} />
          <Route path="/about" element={<AboutPage />} />
          <Route
            path="*"
            element={
              <WorkspacePage
                originalAnalysis={session.originalAnalysis}
                editedBrief={session.editedBrief}
                deliverables={session.deliverables}
                hasUnsavedChanges={session.hasUnsavedChanges}
                onSetNewAnalysis={session.setNewAnalysis}
                onUpdateBrief={session.updateBrief}
                onSaveBrief={session.saveBriefChanges}
                onResetBrief={session.resetToGenerated}
                onToggleDeliverableCompleted={session.toggleDeliverableCompleted}
                onToggleDeliverableStatus={session.toggleDeliverableStatus}
                onAddDeliverable={session.addDeliverable}
                onRemoveDeliverable={session.removeDeliverable}
                onNewAnalysis={session.resetAll}
              />
            }
          />
        </Routes>
      </div>

      <AppFooter />

      <Toaster
        position="bottom-right"
        theme={theme}
        richColors
        toastOptions={{
          className: "text-sm",
        }}
      />
    </div>
  );
}

export function App() {
  return (
    <ErrorBoundary>
      <BrowserRouter>
        <AppShell />
      </BrowserRouter>
    </ErrorBoundary>
  );
}

export default App;
