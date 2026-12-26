
import axios from "axios";

import type { ApiErrorResponse } from "../types/system";

const configuredBaseUrl =
  import.meta.env.VITE_API_BASE_URL?.trim() ||
  "http://127.0.0.1:8000";

const configuredTimeout = Number(
  import.meta.env.VITE_API_TIMEOUT_MS || 10000,
);

export const API_BASE_URL =
  configuredBaseUrl.replace(/\/+$/, "");

const timeout =
  Number.isFinite(configuredTimeout) &&
  configuredTimeout > 0
    ? configuredTimeout
    : 10000;

export class ApiError extends Error {
  readonly statusCode: number | null;
  readonly code: string;

  constructor({
    message,
    statusCode,
    code,
  }: ApiErrorResponse) {
    super(message);

    this.name = "ApiError";
    this.statusCode = statusCode;
    this.code = code;
  }
}

export const apiClient = axios.create({
  baseURL: API_BASE_URL,

  timeout,

  headers: {
    Accept: "application/json",
  },

  withCredentials: false,
});

apiClient.interceptors.response.use(
  (response) => response,

  (error: unknown) => {
    if (axios.isCancel(error)) {
      return Promise.reject(error);
    }

    if (axios.isAxiosError(error)) {
      const statusCode =
        error.response?.status ?? null;

      if (
        error.code === "ECONNABORTED" ||
        error.code === "ETIMEDOUT"
      ) {
        return Promise.reject(
          new ApiError({
            message: "The server request timed out.",
            statusCode,
            code: "REQUEST_TIMEOUT",
          }),
        );
      }

      if (!error.response) {
        return Promise.reject(
          new ApiError({
            message:
              "Unable to connect to the backend server.",
            statusCode: null,
            code: "NETWORK_ERROR",
          }),
        );
      }

      return Promise.reject(
        new ApiError({
          message: `Server request failed (${statusCode}).`,
          statusCode,
          code: "HTTP_ERROR",
        }),
      );
    }

    return Promise.reject(
      new ApiError({
        message: "An unexpected request error occurred.",
        statusCode: null,
        code: "UNKNOWN_ERROR",
      }),
    );
  },
);
