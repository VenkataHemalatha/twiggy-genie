
import { apiClient } from "./client";

import {
  rootResponseSchema,
  healthResponseSchema,
  readinessResponseSchema,
} from "../types/system";

import type {
  RootResponse,
  HealthResponse,
  ReadinessResponse,
} from "../types/system";

export async function getApplicationInfo(
  signal?: AbortSignal,
): Promise<RootResponse> {
  const response = await apiClient.get<unknown>(
    "/",
    { signal },
  );

  return rootResponseSchema.parse(response.data);
}

export async function getHealth(
  signal?: AbortSignal,
): Promise<HealthResponse> {
  const response = await apiClient.get<unknown>(
    "/health",
    { signal },
  );

  return healthResponseSchema.parse(response.data);
}

export async function getReadiness(
  signal?: AbortSignal,
): Promise<ReadinessResponse> {
  const response = await apiClient.get<unknown>(
    "/ready",
    {
      signal,

      validateStatus: (status) =>
        status === 200 || status === 503,
    },
  );

  const readiness =
    readinessResponseSchema.parse(response.data);

  if (
    (response.status === 200 &&
      readiness.status !== "ready") ||
    (response.status === 503 &&
      readiness.status !== "not_ready")
  ) {
    throw new Error(
      "Inconsistent readiness response.",
    );
  }

  return readiness;
}
