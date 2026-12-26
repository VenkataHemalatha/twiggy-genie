
import {
  Activity,
  AlertCircle,
  CheckCircle2,
  Database,
  Loader2,
  RefreshCw,
  Server,
} from "lucide-react";

import { useSystemStatus } from "../../hooks/useSystemStatus";

import type { ServiceStatus } from "../../types/system";

const statusConfiguration: Record<
  ServiceStatus,
  {
    label: string;
    textClass: string;
    dotClass: string;
  }
> = {
  checking: {
    label: "Checking",
    textClass: "text-amber-600",
    dotClass: "bg-amber-500",
  },

  online: {
    label: "Connected",
    textClass: "text-emerald-600",
    dotClass: "bg-emerald-500",
  },

  offline: {
    label: "Offline",
    textClass: "text-red-600",
    dotClass: "bg-red-500",
  },

  degraded: {
    label: "Degraded",
    textClass: "text-amber-600",
    dotClass: "bg-amber-500",
  },

  unknown: {
    label: "Unknown",
    textClass: "text-slate-500",
    dotClass: "bg-slate-400",
  },
};

interface ServiceIndicatorProps {
  name: string;
  status: ServiceStatus;
  type: "backend" | "database";
}

function ServiceIndicator({
  name,
  status,
  type,
}: ServiceIndicatorProps) {
  const configuration =
    statusConfiguration[status];

  const Icon =
    type === "backend" ? Server : Database;

  return (
    <div className="rounded-xl border border-slate-200 bg-slate-50 p-4">
      <Icon
        size={22}
        className="mb-3 text-slate-500"
        aria-hidden="true"
      />

      <p className="text-sm font-semibold text-slate-800">
        {name}
      </p>

      <div className="mt-2 flex items-center gap-2">
        <span
          className={`h-2.5 w-2.5 rounded-full ${configuration.dotClass}`}
          aria-hidden="true"
        />

        <span
          className={`text-sm font-medium ${configuration.textClass}`}
        >
          {configuration.label}
        </span>
      </div>
    </div>
  );
}

export default function SystemStatus() {
  const {
    backendStatus,
    databaseStatus,
    overallStatus,
    version,
    lastCheckedAt,
    isFetching,
    refresh,
  } = useSystemStatus();

  const overallMessage =
    overallStatus === "online"
      ? "All systems operational"
      : overallStatus === "offline"
        ? "Backend unavailable"
        : overallStatus === "degraded"
          ? "Service partially available"
          : "Checking system availability";

  const overallClass =
    overallStatus === "online"
      ? "border-emerald-200 bg-emerald-50 text-emerald-700"
      : overallStatus === "offline"
        ? "border-red-200 bg-red-50 text-red-700"
        : "border-amber-200 bg-amber-50 text-amber-700";

  const StatusIcon =
    overallStatus === "online"
      ? CheckCircle2
      : overallStatus === "checking"
        ? Loader2
        : AlertCircle;

  return (
    <section
      aria-label="System status"
      className="w-full rounded-2xl border border-slate-200 bg-white p-6 shadow-sm"
    >
      <div className="mb-5 flex items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <div className="rounded-xl bg-orange-50 p-3">
            <Activity
              size={24}
              className="text-orange-600"
              aria-hidden="true"
            />
          </div>

          <div>
            <h2 className="text-lg font-semibold text-slate-900">
              System Status
            </h2>

            <p className="text-sm text-slate-500">
              Live infrastructure monitoring
            </p>
          </div>
        </div>

        <button
          type="button"
          aria-label="Refresh system status"
          disabled={isFetching}
          onClick={() => {
            void refresh();
          }}
          className="rounded-lg border border-slate-200 p-2.5 text-slate-600 transition hover:bg-slate-100 disabled:cursor-not-allowed disabled:opacity-50"
        >
          <RefreshCw
            size={18}
            className={
              isFetching ? "animate-spin" : ""
            }
            aria-hidden="true"
          />
        </button>
      </div>

      <div
        role="status"
        aria-live="polite"
        className={`mb-4 flex items-center gap-2 rounded-xl border px-4 py-3 text-sm font-medium ${overallClass}`}
      >
        <StatusIcon
          size={18}
          className={
            overallStatus === "checking"
              ? "animate-spin"
              : ""
          }
          aria-hidden="true"
        />

        {overallMessage}
      </div>

      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
        <ServiceIndicator
          name="Backend API"
          status={backendStatus}
          type="backend"
        />

        <ServiceIndicator
          name="PostgreSQL"
          status={databaseStatus}
          type="database"
        />
      </div>

      {overallStatus === "offline" && (
        <p className="mt-4 text-sm text-red-600">
          The backend cannot be reached. The
          application will automatically retry.
        </p>
      )}

      {overallStatus === "degraded" && (
        <p className="mt-4 text-sm text-amber-700">
          The backend is reachable, but database
          readiness could not be confirmed.
        </p>
      )}

      <div className="mt-5 flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 pt-4 text-xs text-slate-500">
        <span>
          API version: {version ?? "Unavailable"}
        </span>

        <span>
          Last checked:{" "}
          {lastCheckedAt
            ? new Date(
                lastCheckedAt,
              ).toLocaleTimeString()
            : "Pending"}
        </span>
      </div>
    </section>
  );
}
