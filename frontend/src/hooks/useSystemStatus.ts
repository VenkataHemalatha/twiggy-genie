
import { useQuery } from "@tanstack/react-query";

import {
  getApplicationInfo,
  getHealth,
  getReadiness,
} from "../api/system";

import type { ServiceStatus } from "../types/system";

const configuredInterval = Number(
  import.meta.env.VITE_SYSTEM_STATUS_INTERVAL_MS ||
    10000,
);

const pollingInterval =
  Number.isFinite(configuredInterval) &&
  configuredInterval >= 1000
    ? configuredInterval
    : 10000;

export const systemQueryKeys = {
  all: ["system"] as const,

  info: ["system", "info"] as const,

  health: ["system", "health"] as const,

  readiness: ["system", "readiness"] as const,
};

export function useApplicationInfo() {
  return useQuery({
    queryKey: systemQueryKeys.info,

    queryFn: ({ signal }) =>
      getApplicationInfo(signal),

    staleTime: 60_000,
  });
}

export function useHealth() {
  return useQuery({
    queryKey: systemQueryKeys.health,

    queryFn: ({ signal }) => getHealth(signal),

    refetchInterval: pollingInterval,

    refetchIntervalInBackground: false,

    staleTime: 0,

    retry: false,
  });
}

export function useReadiness() {
  return useQuery({
    queryKey: systemQueryKeys.readiness,

    queryFn: ({ signal }) => getReadiness(signal),

    refetchInterval: pollingInterval,

    refetchIntervalInBackground: false,

    staleTime: 0,

    retry: false,
  });
}

export function useSystemStatus() {
  const healthQuery = useHealth();

  const readinessQuery = useReadiness();

  let backendStatus: ServiceStatus = "checking";

  let databaseStatus: ServiceStatus = "checking";

  if (healthQuery.isError) {
    backendStatus = "offline";
  } else if (healthQuery.isSuccess) {
    backendStatus = "online";
  }

  if (backendStatus === "offline") {
    databaseStatus = "unknown";
  } else if (readinessQuery.isError) {
    databaseStatus = "unknown";
  } else if (readinessQuery.isSuccess) {
    databaseStatus =
      readinessQuery.data.database === "connected"
        ? "online"
        : "offline";
  }

  let overallStatus: ServiceStatus = "checking";

  if (backendStatus === "offline") {
    overallStatus = "offline";
  } else if (backendStatus === "online") {
    if (databaseStatus === "online") {
      overallStatus = "online";
    } else if (
      databaseStatus === "offline" ||
      databaseStatus === "unknown"
    ) {
      overallStatus = "degraded";
    }
  }

  const lastCheckedAt = Math.max(
    healthQuery.dataUpdatedAt,
    healthQuery.errorUpdatedAt,
    readinessQuery.dataUpdatedAt,
    readinessQuery.errorUpdatedAt,
  );

  const refresh = async () => {
    await Promise.all([
      healthQuery.refetch(),
      readinessQuery.refetch(),
    ]);
  };

  return {
    backendStatus,

    databaseStatus,

    overallStatus,

    version:
      healthQuery.data?.version ?? null,

    lastCheckedAt,

    isFetching:
      healthQuery.isFetching ||
      readinessQuery.isFetching,

    refresh,
  };
}
