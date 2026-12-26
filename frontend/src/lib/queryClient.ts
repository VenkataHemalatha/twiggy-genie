
import { QueryClient } from "@tanstack/react-query";

import { ApiError } from "../api/client";

export const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 30_000,

      gcTime: 5 * 60_000,

      refetchOnWindowFocus: true,

      refetchOnReconnect: true,

      retry: (failureCount, error) => {
        if (failureCount >= 1) {
          return false;
        }

        if (error instanceof ApiError) {
          return (
            error.statusCode === null ||
            error.statusCode >= 500
          );
        }

        return false;
      },

      retryDelay: 1000,
    },

    mutations: {
      retry: false,
    },
  },
});
