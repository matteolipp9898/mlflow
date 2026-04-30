import React, { useEffect, useMemo, useState } from 'react';
import { LegacySkeleton, useDesignSystemTheme } from '@databricks/design-system';
import { useDocumentTitle } from '@databricks/web-shared/routing';

import AppErrorBoundary from './common/components/error-boundaries/AppErrorBoundary';
import {
  createHashRouter,
  RouterProvider,
  Outlet,
  useLocation,
  useNavigate,
  useParams,
  usePageTitle,
  useSearchParams,
} from './common/utils/RoutingUtils';
import { useWorkflowType, WorkflowType, WorkflowTypeProvider } from './common/contexts/WorkflowTypeContext';
import { getGatewayRouteDefs } from './gateway/route-defs';
import { getRouteDefs as getCommonRouteDefs } from './common/route-defs';
import { MlflowSidebar } from './common/components/MlflowSidebar';

type MlflowRouteDef = {
  path?: string;
  element?: React.ReactNode;
  pageId?: string;
  children?: MlflowRouteDef[];
  [key: string]: unknown;
};

/**
 * Inner layout component that has access to WorkflowType context
 */
const MlflowRootLayout = ({
  showSidebar,
  setShowSidebar,
}: {
  showSidebar: boolean;
  setShowSidebar: (showSidebar: boolean) => void;
}) => {
  const { theme } = useDesignSystemTheme();

  return (
    <div css={{ display: 'flex', flexDirection: 'column', height: '100%' }}>
      <AppErrorBoundary>
        <div
          css={{
            display: 'flex',
            flexDirection: 'row',
            width: '100%',
            background: theme.colors.backgroundSecondary,
          }}
        >
          <MlflowSidebar showSidebar={showSidebar} setShowSidebar={setShowSidebar} />
          <main
            css={{
              width: '100%',
              backgroundColor: theme.colors.backgroundPrimary,
              margin: theme.spacing.sm,
              borderRadius: theme.borders.borderRadiusMd,
              boxShadow: theme.shadows.md,
              overflowX: 'auto',
            }}
          >
            <React.Suspense fallback={<LegacySkeleton />}>
              <Outlet />
            </React.Suspense>
          </main>
        </div>
      </AppErrorBoundary>
    </div>
  );
};

/**
 * This is root element for MLflow routes, containing app header.
 */
const MlflowRootRoute = () => {
  const routeTitle = usePageTitle();
  useDocumentTitle({ title: routeTitle });

  const [showSidebar, setShowSidebar] = useState(true);

  return (
    <WorkflowTypeProvider>
      <MlflowRootLayout showSidebar={showSidebar} setShowSidebar={setShowSidebar} />
    </WorkflowTypeProvider>
  );
};

export const MlflowRouter = () => {
  const routes = useMemo<MlflowRouteDef[]>(
    () => [
      ...getGatewayRouteDefs(),
      ...getCommonRouteDefs(),
    ],
    [],
  );

  const hashRouter = useMemo(
    () =>
      createHashRouter([
        {
          path: '/',
          element: <MlflowRootRoute />,
          children: routes,
        },
      ]),
    [routes],
  );

  return (
    <React.Suspense fallback={<LegacySkeleton />}>
      <RouterProvider router={hashRouter} />
    </React.Suspense>
  );
};
