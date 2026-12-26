
import {
  afterEach,
  describe,
  expect,
  it,
  vi,
} from "vitest";

import {
  rootResponseSchema,
  healthResponseSchema,
  readinessResponseSchema,
} from "../types/system";

import {
  apiClient,
  ApiError,
} from "../api/client";

import {
  getApplicationInfo,
  getHealth,
  getReadiness,
} from "../api/system";

const applicationResponse = {
  name: "Twiggy Genie",
  version: "0.1.0",
  status: "running",
  docs: "/docs",
  health: "/health",
  readiness: "/ready",
};

const healthResponse = {
  status: "healthy",
  service: "Twiggy Genie",
  version: "0.1.0",
};

const readyResponse = {
  status: "ready",
  database: "connected",
};

const unavailableResponse = {
  status: "not_ready",
  database: "unavailable",
};

afterEach(() => {
  vi.restoreAllMocks();
});

// ========================================
// 1. Application response validation
// ========================================

describe("Application response schema", () => {
  it("accepts a valid application response", () => {
    const result =
      rootResponseSchema.safeParse(applicationResponse);

    expect(result.success).toBe(true);
  });

  it("rejects an invalid application status", () => {
    const result = rootResponseSchema.safeParse({
      ...applicationResponse,
      status: "stopped",
    });

    expect(result.success).toBe(false);
  });

  it("rejects an incomplete application response", () => {
    const result = rootResponseSchema.safeParse({
      name: "Twiggy Genie",
    });

    expect(result.success).toBe(false);
  });
});

// ========================================
// 2. Health response validation
// ========================================

describe("Health response schema", () => {
  it("accepts a valid health response", () => {
    const result =
      healthResponseSchema.safeParse(healthResponse);

    expect(result.success).toBe(true);
  });

  it("rejects an invalid health status", () => {
    const result = healthResponseSchema.safeParse({
      ...healthResponse,
      status: "unhealthy",
    });

    expect(result.success).toBe(false);
  });

  it("rejects a missing API version", () => {
    const result = healthResponseSchema.safeParse({
      status: "healthy",
      service: "Twiggy Genie",
    });

    expect(result.success).toBe(false);
  });
});

// ========================================
// 3. Database readiness validation
// ========================================

describe("Readiness response schema", () => {
  it("accepts a connected database", () => {
    const result =
      readinessResponseSchema.safeParse(readyResponse);

    expect(result.success).toBe(true);
  });

  it("accepts an unavailable database", () => {
    const result =
      readinessResponseSchema.safeParse(
        unavailableResponse,
      );

    expect(result.success).toBe(true);
  });

  it("rejects ready status with unavailable database", () => {
    const result = readinessResponseSchema.safeParse({
      status: "ready",
      database: "unavailable",
    });

    expect(result.success).toBe(false);
  });

  it("rejects not-ready status with connected database", () => {
    const result = readinessResponseSchema.safeParse({
      status: "not_ready",
      database: "connected",
    });

    expect(result.success).toBe(false);
  });
});

// ========================================
// 4. System API functions
// ========================================

describe("System API functions", () => {
  it("retrieves application information", async () => {
    const mock = vi
      .spyOn(apiClient, "get")
      .mockResolvedValue({
        status: 200,
        data: applicationResponse,
      });

    const result = await getApplicationInfo();

    expect(result).toEqual(applicationResponse);

    expect(mock).toHaveBeenCalledWith(
      "/",
      expect.objectContaining({
        signal: undefined,
      }),
    );
  });

  it("retrieves backend health", async () => {
    const mock = vi
      .spyOn(apiClient, "get")
      .mockResolvedValue({
        status: 200,
        data: healthResponse,
      });

    const result = await getHealth();

    expect(result).toEqual(healthResponse);

    expect(mock).toHaveBeenCalledWith(
      "/health",
      expect.any(Object),
    );
  });

  it("retrieves successful database readiness", async () => {
    vi.spyOn(apiClient, "get").mockResolvedValue({
      status: 200,
      data: readyResponse,
    });

    const result = await getReadiness();

    expect(result).toEqual(readyResponse);
  });

  it("handles HTTP 503 database unavailability", async () => {
    vi.spyOn(apiClient, "get").mockResolvedValue({
      status: 503,
      data: unavailableResponse,
    });

    const result = await getReadiness();

    expect(result).toEqual(unavailableResponse);
  });

  it("rejects malformed health responses", async () => {
    vi.spyOn(apiClient, "get").mockResolvedValue({
      status: 200,
      data: {
        status: "invalid",
      },
    });

    await expect(getHealth()).rejects.toThrow();
  });

  it("rejects inconsistent HTTP 200 readiness responses", async () => {
    vi.spyOn(apiClient, "get").mockResolvedValue({
      status: 200,
      data: unavailableResponse,
    });

    await expect(getReadiness()).rejects.toThrow(
      "Inconsistent readiness response.",
    );
  });

  it("rejects inconsistent HTTP 503 readiness responses", async () => {
    vi.spyOn(apiClient, "get").mockResolvedValue({
      status: 503,
      data: readyResponse,
    });

    await expect(getReadiness()).rejects.toThrow(
      "Inconsistent readiness response.",
    );
  });

  it("propagates API connection errors", async () => {
    const error = new ApiError({
      message: "Unable to connect to the backend server.",
      statusCode: null,
      code: "NETWORK_ERROR",
    });

    vi.spyOn(apiClient, "get").mockRejectedValue(error);

    await expect(getHealth()).rejects.toBe(error);
  });

  it("passes the abort signal to the API client", async () => {
    const controller = new AbortController();

    const mock = vi
      .spyOn(apiClient, "get")
      .mockResolvedValue({
        status: 200,
        data: healthResponse,
      });

    await getHealth(controller.signal);

    expect(mock).toHaveBeenCalledWith(
      "/health",
      expect.objectContaining({
        signal: controller.signal,
      }),
    );
  });

  it("accepts only HTTP 200 and 503 for readiness", async () => {
    const mock = vi
      .spyOn(apiClient, "get")
      .mockResolvedValue({
        status: 200,
        data: readyResponse,
      });

    await getReadiness();

    const configuration = mock.mock.calls[0]?.[1];

    const validateStatus =
      configuration?.validateStatus;

    expect(validateStatus?.(200)).toBe(true);
    expect(validateStatus?.(503)).toBe(true);
    expect(validateStatus?.(400)).toBe(false);
    expect(validateStatus?.(401)).toBe(false);
    expect(validateStatus?.(404)).toBe(false);
    expect(validateStatus?.(500)).toBe(false);
  });
});
