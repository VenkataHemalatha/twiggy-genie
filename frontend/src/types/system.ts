
import { z } from "zod";

export const rootResponseSchema = z.object({
  name: z.string(),
  version: z.string(),
  status: z.literal("running"),
  docs: z.string(),
  health: z.string(),
  readiness: z.string(),
});

export const healthResponseSchema = z.object({
  status: z.literal("healthy"),
  service: z.string(),
  version: z.string(),
});

export const readinessResponseSchema = z.discriminatedUnion(
  "status",
  [
    z.object({
      status: z.literal("ready"),
      database: z.literal("connected"),
    }),
    z.object({
      status: z.literal("not_ready"),
      database: z.literal("unavailable"),
    }),
  ],
);

export type RootResponse = z.infer<
  typeof rootResponseSchema
>;

export type HealthResponse = z.infer<
  typeof healthResponseSchema
>;

export type ReadinessResponse = z.infer<
  typeof readinessResponseSchema
>;

export type ServiceStatus =
  | "checking"
  | "online"
  | "offline"
  | "degraded"
  | "unknown";

export interface ApiErrorResponse {
  message: string;
  statusCode: number | null;
  code: string;
}
