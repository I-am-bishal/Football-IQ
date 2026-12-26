import { lazy, Suspense } from "react";
import { Route, Routes, useLocation } from "react-router-dom";
import { AnimatePresence } from "framer-motion";
import { AppShell } from "@/components/layout/AppShell";
import { PageTransition } from "@/components/motion/MotionPrimitives";
import { Skeleton } from "@/design-system";
import NotFoundPage from "@/features/NotFoundPage";

// Route-level code splitting keeps the charting library out of the first paint.
const DashboardPage = lazy(() => import("@/features/dashboard/DashboardPage"));
const PlayersPage = lazy(() => import("@/features/players/PlayersPage"));
const PlayerPage = lazy(() => import("@/features/players/PlayerPage"));
const ComparePage = lazy(() => import("@/features/compare/ComparePage"));
const DiscoveryPage = lazy(() => import("@/features/discovery/DiscoveryPage"));
const LabPage = lazy(() => import("@/features/lab/LabPage"));
const AssistantPage = lazy(() => import("@/features/assistant/AssistantPage"));

function PageFallback() {
  return (
    <div className="space-y-5" aria-busy="true" aria-label="Loading page">
      <div className="space-y-2">
        <Skeleton className="h-3 w-24" />
        <Skeleton className="h-8 w-64" />
      </div>
      <Skeleton className="h-36 w-full rounded-2xl" />
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {Array.from({ length: 4 }).map((_, i) => (
          <Skeleton key={i} className="h-28 w-full rounded-2xl" />
        ))}
      </div>
      <Skeleton className="h-72 w-full rounded-2xl" />
    </div>
  );
}

function AnimatedOutlet({ children }: { children: React.ReactNode }) {
  const { pathname } = useLocation();
  return (
    <AnimatePresence mode="wait" initial={false}>
      <PageTransition key={pathname}>{children}</PageTransition>
    </AnimatePresence>
  );
}

export default function App() {
  const location = useLocation();
  return (
    <Suspense fallback={<PageFallback />}>
      <Routes location={location}>
        <Route element={<AppShell />}>
          <Route index element={<AnimatedOutlet><DashboardPage /></AnimatedOutlet>} />
          <Route path="players" element={<AnimatedOutlet><PlayersPage /></AnimatedOutlet>} />
          <Route path="players/:id" element={<AnimatedOutlet><PlayerPage /></AnimatedOutlet>} />
          <Route path="compare" element={<AnimatedOutlet><ComparePage /></AnimatedOutlet>} />
          <Route path="discovery" element={<AnimatedOutlet><DiscoveryPage /></AnimatedOutlet>} />
          <Route path="lab" element={<AnimatedOutlet><LabPage /></AnimatedOutlet>} />
          <Route path="assistant" element={<AnimatedOutlet><AssistantPage /></AnimatedOutlet>} />
          <Route path="*" element={<AnimatedOutlet><NotFoundPage /></AnimatedOutlet>} />
        </Route>
      </Routes>
    </Suspense>
  );
}
