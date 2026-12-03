import React from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { AuthProvider, useAuth } from "./context/AuthContext";
import { AppShell } from "./components/layout/AppShell";
import { ConnectGitHub } from "./components/ConnectGitHub";
import { OverviewPage } from "./pages/OverviewPage";
import { LiveActivityPage } from "./pages/LiveActivityPage";
import { CommitsPage } from "./pages/CommitsPage";
import { CommitDetailPage } from "./pages/CommitDetailPage";
import { PullRequestsPage } from "./pages/PullRequestsPage";
import { ActionsPage } from "./pages/ActionsPage";
import { RepositoriesPage } from "./pages/RepositoriesPage";
import { RepositoryDetailPage } from "./pages/RepositoryDetailPage";
import { IssuesPage } from "./pages/IssuesPage";
import { ReleasesPage } from "./pages/ReleasesPage";
import { AnalyticsPage } from "./pages/AnalyticsPage";
import { ExtensionPage } from "./pages/ExtensionPage";
import { SettingsPage } from "./pages/SettingsPage";

function AppRoutes() {
  const { loading, authenticated } = useAuth();

  if (loading) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-[#09090B] text-xs text-[#A1A1AA]">
        Loading GitPulse...
      </div>
    );
  }

  if (!authenticated) {
    return <ConnectGitHub />;
  }

  return (
    <AppShell>
      <Routes>
        <Route path="/" element={<OverviewPage />} />
        <Route path="/activity" element={<LiveActivityPage />} />
        <Route path="/commits" element={<CommitsPage />} />
        <Route path="/commits/:sha" element={<CommitDetailPage />} />
        <Route path="/pull-requests" element={<PullRequestsPage />} />
        <Route path="/actions" element={<ActionsPage />} />
        <Route path="/repositories" element={<RepositoriesPage />} />
        <Route path="/repositories/:repoId" element={<RepositoryDetailPage />} />
        <Route path="/issues" element={<IssuesPage />} />
        <Route path="/releases" element={<ReleasesPage />} />
        <Route path="/analytics" element={<AnalyticsPage />} />
        <Route path="/extension" element={<ExtensionPage />} />
        <Route path="/settings" element={<SettingsPage />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </AppShell>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <AppRoutes />
      </AuthProvider>
    </BrowserRouter>
  );
}
