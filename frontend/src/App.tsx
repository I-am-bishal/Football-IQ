import { lazy, Suspense } from "react";
import { Route, Routes } from "react-router-dom";
import { AppShell } from "@/components/layout/AppShell";
import { Skeleton } from "@/design-system";
import NotFoundPage from "@/features/NotFoundPage";

// Route-level code splitting keeps the charting library out of the first paint.
const DashboardPage = lazy(() => import("@/features/dashboard/DashboardPage"));
const PlayersPage = lazy(() => import("@/features/players/PlayersPage"));
const PlayerPage = lazy(() => import("@/features/players/PlayerPage"));
const ComparePage = lazy(() => import("@/features/compare/ComparePage"));
const DiscoveryPage = lazy(() => import("@/features/discovery/DiscoveryPage"));
const LabPage = lazy(() => import("@/features/lab/LabPage"));
const LoginPage = lazy(() => import("@/features/account/LoginPage"));
const WatchlistPage = lazy(() => import("@/features/account/WatchlistPage"));
const AssistantPage = lazy(() => import("@/features/assistant/AssistantPage"));

function PageFallback() {
  return (
    <div className="space-y-4" aria-busy="true" aria-label="Loading page">
      <Skeleton className="h-8 w-56" />
      <Skeleton className="h-40 w-full" />
      <Skeleton className="h-64 w-full" />
    </div>
  );
}

export default function App() {
  return (
    <Suspense fallback={<PageFallback />}>
      <Routes>
        <Route element={<AppShell />}>
          <Route index element={<DashboardPage />} />
          <Route path="players" element={<PlayersPage />} />
          <Route path="players/:id" element={<PlayerPage />} />
          <Route path="compare" element={<ComparePage />} />
          <Route path="discover" element={<DiscoveryPage />} />
          <Route path="lab" element={<LabPage />} />
          <Route path="assistant" element={<AssistantPage />} />
          <Route path="login" element={<LoginPage />} />
          <Route path="watchlists" element={<WatchlistPage />} />
          <Route path="*" element={<NotFoundPage />} />
        </Route>
      </Routes>
    </Suspense>
  );
}
