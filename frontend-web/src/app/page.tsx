"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import gsap from "gsap";
import {
  Activity,
  AlertTriangle,
  BarChart3,
  CheckCircle2,
  Clock,
  Cpu,
  Eye,
  Filter,
  Pause,
  Play,
  RefreshCw,
  RotateCcw,
  ShieldAlert,
  Sparkles,
  X,
  XCircle,
} from "lucide-react";
import { fetchAlerts, fetchInspections } from "@/lib/qcApi";
import { AlertItem, InspectionEvent } from "@/lib/types";

const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";

type StatusFilter = "ALL" | "PASSED" | "REJECTED";

const KNOWN_DEFECTS = [
  "UNDERFILLED",
  "OVERFILLED",
  "MISALIGNED_CAP",
  "MISALIGNED_LABEL",
] as const;

const DEFECT_META: Record<
  string,
  { title: string; description: string; badgeClass: string }
> = {
  UNDERFILLED: {
    title: "نقص التعبئة",
    description: "أقل من 92.0%",
    badgeClass: "border-rose-500/35 bg-rose-500/10 text-rose-300",
  },
  OVERFILLED: {
    title: "زيادة التعبئة",
    description: "أعلى من 98.0%",
    badgeClass: "border-orange-500/35 bg-orange-500/10 text-orange-300",
  },
  MISALIGNED_CAP: {
    title: "ميل الغطاء",
    description: "يتجاوز ±3.0°",
    badgeClass: "border-amber-500/35 bg-amber-500/10 text-amber-300",
  },
  MISALIGNED_LABEL: {
    title: "ميل الملصق",
    description: "يتجاوز ±2.5°",
    badgeClass: "border-purple-500/35 bg-purple-500/10 text-purple-300",
  },
};

function getEventKey(item: InspectionEvent, index: number): string {
  return `${item.batch_id}-${item.bottle_track_id}-${item.timestamp}-${index}`;
}

function getDefectImageUrl(snapshotPath?: string | null): string | null {
  if (!snapshotPath) return null;
  const fileName = snapshotPath.split(/[\\/]/).pop();
  if (!fileName) return null;
  return `${API_BASE_URL}/defects/${encodeURIComponent(fileName)}`;
}

function formatFullTimestamp(timestamp: string): string {
  const parsed = new Date(timestamp);
  if (Number.isNaN(parsed.getTime())) return timestamp;
  return parsed.toLocaleString("ar-EG", {
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
  });
}

export default function LineMonitorPage() {
  const [inspections, setInspections] = useState<InspectionEvent[]>([]);
  const [alerts, setAlerts] = useState<AlertItem[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [refreshing, setRefreshing] = useState<boolean>(false);
  const [liveSync, setLiveSync] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [lastUpdated, setLastUpdated] = useState<string>("—");

  const [statusFilter, setStatusFilter] = useState<StatusFilter>("ALL");
  const [defectFilter, setDefectFilter] = useState<string>("ALL");
  const [selectedInspection, setSelectedInspection] =
    useState<InspectionEvent | null>(null);

  const dashboardRef = useRef<HTMLDivElement | null>(null);
  const seenKeysRef = useRef<Set<string>>(new Set());

  const loadData = useCallback(async (isManual = false) => {
    try {
      if (isManual) setRefreshing(true);
      setError(null);

      const [logsData, alertsData] = await Promise.all([
        fetchInspections(50),
        fetchAlerts(),
      ]);

      setInspections(logsData);
      setAlerts(alertsData);
      setLastUpdated(
        new Date().toLocaleTimeString("ar-EG", {
          hour: "2-digit",
          minute: "2-digit",
          second: "2-digit",
        })
      );
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "تعذر جلب البيانات من الخادم"
      );
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  useEffect(() => {
    loadData();
  }, [loadData]);

  useEffect(() => {
    if (!liveSync) return;
    const interval = setInterval(() => {
      loadData(false);
    }, 2000);
    return () => clearInterval(interval);
  }, [liveSync, loadData]);

  useEffect(() => {
    if (!selectedInspection) return;
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") setSelectedInspection(null);
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [selectedInspection]);

  useEffect(() => {
    if (loading || !dashboardRef.current) return;

    const ctx = gsap.context(() => {
      gsap.fromTo(
        ".kpi-card",
        { y: 22, opacity: 0, scale: 0.97 },
        {
          y: 0,
          opacity: 1,
          scale: 1,
          duration: 0.55,
          stagger: 0.08,
          ease: "power3.out",
          clearProps: "transform",
        }
      );

      gsap.to(".live-dot", {
        scale: 1.45,
        opacity: 0.35,
        duration: 0.85,
        repeat: -1,
        yoyo: true,
        ease: "sine.inOut",
      });
    }, dashboardRef);

    return () => ctx.revert();
  }, [loading]);

  useEffect(() => {
    if (!dashboardRef.current || inspections.length === 0) return;

    const newRows: Element[] = [];
    inspections.forEach((item, idx) => {
      const key = `${item.batch_id}-${item.bottle_track_id}-${item.timestamp}`;
      if (!seenKeysRef.current.has(key)) {
        seenKeysRef.current.add(key);
        const el = dashboardRef.current?.querySelector(
          `[data-row-key="${CSS.escape(key)}"]`
        );
        if (el) newRows.push(el);
      } else if (idx < 3) {
        const el = dashboardRef.current?.querySelector(
          `[data-row-key="${CSS.escape(key)}"]`
        );
        if (el) newRows.push(el);
      }
    });

    if (newRows.length > 0) {
      gsap.fromTo(
        newRows,
        { x: 24, opacity: 0, backgroundColor: "rgba(6, 182, 212, 0.16)" },
        {
          x: 0,
          opacity: 1,
          backgroundColor: "rgba(15, 23, 42, 0)",
          duration: 0.5,
          stagger: 0.05,
          ease: "power2.out",
          clearProps: "transform,backgroundColor",
        }
      );
    }
  }, [inspections]);

  useEffect(() => {
    if (!dashboardRef.current || alerts.length === 0) return;
    const ctx = gsap.context(() => {
      gsap.fromTo(
        ".alert-banner",
        { y: -12, scale: 0.98, opacity: 0 },
        {
          y: 0,
          scale: 1,
          opacity: 1,
          duration: 0.45,
          stagger: 0.07,
          ease: "back.out(1.5)",
        }
      );
    }, dashboardRef);
    return () => ctx.revert();
  }, [alerts]);

  const defectStats = useMemo(() => {
    const counts: Record<string, number> = {};
    const metricSums: Record<string, number> = {};

    KNOWN_DEFECTS.forEach((code) => {
      counts[code] = 0;
      metricSums[code] = 0;
    });

    let totalDefectOccurrences = 0;

    inspections.forEach((item) => {
      item.defects.forEach((code) => {
        counts[code] = (counts[code] || 0) + 1;
        totalDefectOccurrences += 1;

        if (code === "UNDERFILLED" || code === "OVERFILLED") {
          metricSums[code] =
            (metricSums[code] || 0) + item.measurements.fill_level_pct;
        } else if (code === "MISALIGNED_CAP") {
          metricSums[code] =
            (metricSums[code] || 0) + Math.abs(item.measurements.cap_angle_deg);
        } else if (code === "MISALIGNED_LABEL") {
          metricSums[code] =
            (metricSums[code] || 0) +
            Math.abs(item.measurements.label_angle_deg);
        }
      });
    });

    const extraCodes = Object.keys(counts).filter(
      (code) => !KNOWN_DEFECTS.includes(code as (typeof KNOWN_DEFECTS)[number])
    );
    const orderedCodes = [...KNOWN_DEFECTS, ...extraCodes];

    return orderedCodes.map((code) => {
      const count = counts[code] || 0;
      const sharePct =
        totalDefectOccurrences > 0
          ? ((count / totalDefectOccurrences) * 100).toFixed(1)
          : "0.0";

      let avgText = "—";
      if (count > 0) {
        const avg = metricSums[code] / count;
        if (code === "UNDERFILLED" || code === "OVERFILLED") {
          avgText = `متوسط التعبئة: ${avg.toFixed(1)}%`;
        } else if (code === "MISALIGNED_CAP") {
          avgText = `متوسط الميل: ${avg.toFixed(2)}°`;
        } else if (code === "MISALIGNED_LABEL") {
          avgText = `متوسط الميل: ${avg.toFixed(2)}°`;
        }
      }

      return {
        code,
        count,
        sharePct,
        avgText,
        title: DEFECT_META[code]?.title || code,
        description: DEFECT_META[code]?.description || "عيب جودة مسجل",
        badgeClass:
          DEFECT_META[code]?.badgeClass ||
          "border-slate-700 bg-slate-800/70 text-slate-300",
      };
    });
  }, [inspections]);

  const availableDefects = useMemo(() => {
    return defectStats.map((d) => d.code);
  }, [defectStats]);

  const filteredInspections = useMemo(() => {
    return inspections.filter((item) => {
      if (statusFilter !== "ALL" && item.status !== statusFilter) {
        return false;
      }
      if (defectFilter !== "ALL" && !item.defects.includes(defectFilter)) {
        return false;
      }
      return true;
    });
  }, [inspections, statusFilter, defectFilter]);

  const totalCount = inspections.length;
  const rejectedCount = inspections.filter(
    (item) => item.status === "REJECTED"
  ).length;
  const passedCount = totalCount - rejectedCount;
  const passRate =
    totalCount > 0 ? ((passedCount / totalCount) * 100).toFixed(1) : "100.0";
  const defectRate =
    totalCount > 0 ? ((rejectedCount / totalCount) * 100).toFixed(1) : "0.0";

  const hasActiveFilter = statusFilter !== "ALL" || defectFilter !== "ALL";
  const modalImageUrl = selectedInspection
    ? getDefectImageUrl(selectedInspection.snapshot_path)
    : null;

  return (
    <div
      ref={dashboardRef}
      className="min-h-screen px-4 py-6 sm:px-8 max-w-7xl mx-auto space-y-6"
    >
      {/* Header */}
      <header className="relative overflow-hidden rounded-2xl border border-slate-800/90 bg-slate-900/75 backdrop-blur-xl p-5 sm:p-6 shadow-[0_0_50px_-15px_rgba(6,182,212,0.22)]">
        <div className="scan-beam pointer-events-none absolute top-0 left-0 h-[2px] w-1/3 bg-gradient-to-r from-transparent via-cyan-400 to-transparent opacity-70" />

        <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-5">
          <div className="space-y-2">
            <div className="inline-flex items-center gap-2 rounded-full border border-cyan-500/30 bg-cyan-500/10 px-3 py-1 text-xs font-semibold text-cyan-300">
              <span className="live-dot h-2 w-2 rounded-full bg-emerald-400 shadow-[0_0_10px_#34d399]" />
              <span>LINE-01 • VISION TELEMETRY ACTIVE</span>
            </div>
            <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight bg-gradient-to-l from-white via-cyan-100 to-emerald-300 bg-clip-text text-transparent">
              مركز مراقبة جودة خط تعبئة العطور
            </h1>
            <p className="text-sm text-slate-400">
              فحص لحظي لنسبة التعبئة (92%–98%)، استقامة الغطاء (≤ 3.0°)،
              واستقامة الملصق (≤ 2.5°) مع رصد الأعطال المتتالية.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-3">
            <div className="rounded-xl border border-slate-800 bg-slate-950/80 px-3.5 py-2 text-xs text-slate-400 font-[var(--font-mono)]">
              SYNC: <span className="text-cyan-300">{lastUpdated}</span>
            </div>

            <button
              onClick={() => setLiveSync((prev) => !prev)}
              className={`inline-flex items-center gap-2 rounded-xl border px-3.5 py-2 text-xs sm:text-sm font-semibold transition cursor-pointer ${
                liveSync
                  ? "border-emerald-500/40 bg-emerald-500/15 text-emerald-300 hover:bg-emerald-500/25 shadow-[0_0_20px_-6px_rgba(16,185,129,0.5)]"
                  : "border-slate-700 bg-slate-800/80 text-slate-300 hover:bg-slate-800"
              }`}
            >
              {liveSync ? (
                <Pause className="w-4 h-4" />
              ) : (
                <Play className="w-4 h-4" />
              )}
              <span>{liveSync ? "البث المباشر نشط" : "البث متوقف"}</span>
            </button>

            <button
              onClick={() => loadData(true)}
              disabled={refreshing}
              className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-cyan-500 to-emerald-500 px-4 py-2 text-xs sm:text-sm font-bold text-slate-950 hover:brightness-110 active:scale-[0.98] transition cursor-pointer disabled:opacity-60 shadow-[0_0_25px_-5px_rgba(34,211,238,0.6)]"
            >
              <RefreshCw
                className={`w-4 h-4 ${refreshing ? "animate-spin" : ""}`}
              />
              <span>تحديث فوري</span>
            </button>
          </div>
        </div>
      </header>

      {/* Error Alert */}
      {error && (
        <div className="flex items-center gap-3 rounded-2xl border border-rose-500/50 bg-rose-950/50 backdrop-blur-md p-4 text-sm text-rose-200">
          <AlertTriangle className="w-5 h-5 shrink-0 text-rose-400" />
          <span>تعذر الاتصال بخادم FastAPI على المنفذ 8000: {error}</span>
        </div>
      )}

      {/* Critical Consecutive Defect Alerts */}
      {alerts.length > 0 && (
        <section className="space-y-3">
          <div className="flex items-center gap-2 text-rose-400 font-bold text-sm sm:text-base">
            <ShieldAlert className="w-5 h-5 animate-pulse" />
            <span>
              تنبيهات حرجة — أعطال متتالية تستدعي تدخل الخط ({alerts.length})
            </span>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            {alerts.map((alert, idx) => (
              <div
                key={`${alert.batch_id}-${alert.defect_code}-${idx}`}
                className="alert-banner relative overflow-hidden rounded-2xl border border-rose-500/50 bg-gradient-to-br from-rose-950/75 via-slate-900/90 to-amber-950/40 p-4 shadow-[0_0_35px_-10px_rgba(244,63,94,0.5)]"
              >
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <div className="inline-flex items-center gap-1.5 rounded-md bg-rose-500/20 border border-rose-400/30 px-2 py-0.5 text-xs font-[var(--font-mono)] font-bold text-rose-200">
                      <span>{alert.severity}</span>
                      <span>•</span>
                      <span>{alert.defect_code}</span>
                    </div>
                    <p className="mt-2 text-sm font-semibold text-white">
                      {alert.message}
                    </p>
                    <p className="mt-1 text-xs text-rose-200/75 font-[var(--font-mono)]">
                      {alert.line_id} / {alert.batch_id}
                    </p>
                  </div>
                  <div className="rounded-xl border border-rose-400/30 bg-rose-500/15 px-3 py-2 text-center shrink-0">
                    <div className="text-[11px] text-rose-200">تكرار</div>
                    <div className="text-xl font-extrabold font-[var(--font-mono)] text-rose-300">
                      {alert.streak_count}x
                    </div>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </section>
      )}

      {/* KPI Cards */}
      <section className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        <div className="kpi-card group rounded-2xl border border-slate-800/90 bg-slate-900/75 backdrop-blur-xl p-5 hover:border-cyan-500/40 transition">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold text-slate-400">
              إجمالي الزجاجات المفحوصة
            </span>
            <div className="rounded-lg bg-cyan-500/15 p-2 text-cyan-300 group-hover:scale-110 transition">
              <Cpu className="w-4 h-4" />
            </div>
          </div>
          <div className="mt-3 text-3xl font-extrabold font-[var(--font-mono)] text-white">
            {totalCount}
          </div>
          <div className="mt-2 h-1.5 w-full rounded-full bg-slate-800 overflow-hidden">
            <div className="h-full w-full bg-gradient-to-r from-cyan-400 to-blue-500 rounded-full" />
          </div>
        </div>

        <div className="kpi-card group rounded-2xl border border-slate-800/90 bg-slate-900/75 backdrop-blur-xl p-5 hover:border-emerald-500/40 transition">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold text-slate-400">
              ناجح (PASSED)
            </span>
            <div className="rounded-lg bg-emerald-500/15 p-2 text-emerald-300 group-hover:scale-110 transition">
              <CheckCircle2 className="w-4 h-4" />
            </div>
          </div>
          <div className="mt-3 flex items-baseline justify-between">
            <span className="text-3xl font-extrabold font-[var(--font-mono)] text-emerald-400">
              {passedCount}
            </span>
            <span className="text-xs font-[var(--font-mono)] text-emerald-300/80">
              {passRate}%
            </span>
          </div>
          <div className="mt-2 h-1.5 w-full rounded-full bg-slate-800 overflow-hidden">
            <div
              className="h-full bg-gradient-to-r from-emerald-500 to-teal-300 rounded-full transition-all duration-500"
              style={{ width: `${passRate}%` }}
            />
          </div>
        </div>

        <div className="kpi-card group rounded-2xl border border-slate-800/90 bg-slate-900/75 backdrop-blur-xl p-5 hover:border-rose-500/40 transition">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold text-slate-400">
              مرفوض (REJECTED)
            </span>
            <div className="rounded-lg bg-rose-500/15 p-2 text-rose-300 group-hover:scale-110 transition">
              <XCircle className="w-4 h-4" />
            </div>
          </div>
          <div className="mt-3 flex items-baseline justify-between">
            <span className="text-3xl font-extrabold font-[var(--font-mono)] text-rose-400">
              {rejectedCount}
            </span>
            <span className="text-xs font-[var(--font-mono)] text-rose-300/80">
              {defectRate}%
            </span>
          </div>
          <div className="mt-2 h-1.5 w-full rounded-full bg-slate-800 overflow-hidden">
            <div
              className="h-full bg-gradient-to-r from-rose-500 to-amber-400 rounded-full transition-all duration-500"
              style={{ width: `${defectRate}%` }}
            />
          </div>
        </div>

        <div className="kpi-card group rounded-2xl border border-slate-800/90 bg-slate-900/75 backdrop-blur-xl p-5 hover:border-amber-500/40 transition">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold text-slate-400">
              التنبيهات النشطة
            </span>
            <div className="rounded-lg bg-amber-500/15 p-2 text-amber-300 group-hover:scale-110 transition">
              <Activity className="w-4 h-4" />
            </div>
          </div>
          <div className="mt-3 flex items-baseline justify-between">
            <span
              className={`text-3xl font-extrabold font-[var(--font-mono)] ${
                alerts.length > 0 ? "text-amber-400" : "text-slate-200"
              }`}
            >
              {alerts.length}
            </span>
            <span className="text-xs text-slate-400">حد الإنذار: 3 متتالية</span>
          </div>
          <div className="mt-2 h-1.5 w-full rounded-full bg-slate-800 overflow-hidden">
            <div
              className={`h-full rounded-full transition-all duration-500 ${
                alerts.length > 0
                  ? "w-full bg-gradient-to-r from-amber-400 to-rose-500"
                  : "w-1/4 bg-slate-600"
              }`}
            />
          </div>
        </div>
      </section>

      {/* Defect Breakdown Stats */}
      <section className="space-y-3">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <BarChart3 className="w-4 h-4 text-cyan-400" />
            <h2 className="text-base font-bold text-white">
              إحصاءات العيوب حسب النوع
            </h2>
          </div>
          <span className="text-xs text-slate-400">
            اضغط على أي عيب لتصفية السجل
          </span>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
          {defectStats.map((stat) => {
            const isSelected = defectFilter === stat.code;
            return (
              <button
                key={stat.code}
                onClick={() =>
                  setDefectFilter((prev) =>
                    prev === stat.code ? "ALL" : stat.code
                  )
                }
                className={`text-right rounded-2xl border p-4 transition cursor-pointer ${
                  isSelected
                    ? "border-cyan-400 bg-slate-900 shadow-[0_0_24px_-6px_rgba(34,211,238,0.45)]"
                    : "border-slate-800/90 bg-slate-900/70 hover:border-slate-700"
                }`}
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="text-xs font-bold text-white">
                    {stat.title}
                  </span>
                  <span
                    className={`rounded-md border px-2 py-0.5 text-[10px] font-[var(--font-mono)] font-bold ${stat.badgeClass}`}
                  >
                    {stat.code}
                  </span>
                </div>
                <div className="mt-2.5 flex items-baseline justify-between">
                  <span className="text-2xl font-extrabold font-[var(--font-mono)] text-white">
                    {stat.count}
                  </span>
                  <span className="text-xs font-[var(--font-mono)] text-slate-400">
                    {stat.sharePct}% من العيوب
                  </span>
                </div>
                <p className="mt-1 text-[11px] text-slate-400">
                  {stat.description}
                </p>
                <p className="mt-1.5 text-[11px] font-[var(--font-mono)] text-cyan-300/90">
                  {stat.avgText}
                </p>
              </button>
            );
          })}
        </div>
      </section>

      {/* Inspections Stream Table + Filters */}
      <section className="space-y-3">
        <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-3">
          <div className="flex items-center gap-2">
            <Sparkles className="w-4 h-4 text-cyan-400" />
            <h2 className="text-lg font-bold text-white">سجل الفحوصات اللحظي</h2>
          </div>

          <div className="flex flex-wrap items-center gap-2.5">
            <div className="inline-flex items-center gap-1.5 text-xs text-slate-400">
              <Filter className="w-3.5 h-3.5 text-cyan-400" />
              <span>تصفية:</span>
            </div>

            {/* فلتر الحالة */}
            <div className="inline-flex rounded-xl border border-slate-800 bg-slate-950/80 p-1 text-xs font-[var(--font-mono)]">
              {(["ALL", "PASSED", "REJECTED"] as StatusFilter[]).map((st) => (
                <button
                  key={st}
                  onClick={() => setStatusFilter(st)}
                  className={`rounded-lg px-2.5 py-1 font-semibold transition cursor-pointer ${
                    statusFilter === st
                      ? st === "PASSED"
                        ? "bg-emerald-500/20 text-emerald-300 border border-emerald-500/40"
                        : st === "REJECTED"
                        ? "bg-rose-500/20 text-rose-300 border border-rose-500/40"
                        : "bg-cyan-500/20 text-cyan-300 border border-cyan-500/40"
                      : "text-slate-400 hover:text-slate-200 border border-transparent"
                  }`}
                >
                  {st === "ALL" ? "الكل" : st}
                </button>
              ))}
            </div>

            {/* فلتر نوع العيب */}
            <select
              value={defectFilter}
              onChange={(e) => setDefectFilter(e.target.value)}
              aria-label="تصفية حسب نوع العيب"
              className="rounded-xl border border-slate-800 bg-slate-950/80 px-3 py-1.5 text-xs font-[var(--font-mono)] text-slate-200 focus:border-cyan-500 focus:outline-none cursor-pointer"
            >
              <option value="ALL">كل العيوب (ALL DEFECTS)</option>
              {availableDefects.map((def) => (
                <option key={def} value={def}>
                  {def}
                </option>
              ))}
            </select>

            {hasActiveFilter && (
              <button
                onClick={() => {
                  setStatusFilter("ALL");
                  setDefectFilter("ALL");
                }}
                className="inline-flex items-center gap-1 rounded-xl border border-slate-700 bg-slate-800/80 px-2.5 py-1.5 text-xs text-slate-300 hover:text-white transition cursor-pointer"
              >
                <RotateCcw className="w-3.5 h-3.5" />
                <span>إعادة ضبط</span>
              </button>
            )}

            <span className="text-xs text-slate-400 font-[var(--font-mono)]">
              SHOWING {filteredInspections.length}/{inspections.length}
            </span>
          </div>
        </div>

        <div className="overflow-x-auto rounded-2xl border border-slate-800/90 bg-slate-900/75 backdrop-blur-xl shadow-2xl">
          <table className="w-full text-right text-sm">
            <thead className="border-b border-slate-800 bg-slate-950/70 text-xs uppercase tracking-wider text-slate-400">
              <tr>
                <th className="p-4">المسار</th>
                <th className="p-4">الخط / الدفعة</th>
                <th className="p-4">القرار</th>
                <th className="p-4">العيوب المرصودة</th>
                <th className="p-4">التعبئة %</th>
                <th className="p-4">زاوية الغطاء</th>
                <th className="p-4">زاوية الملصق</th>
                <th className="p-4">اللقطة</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {loading ? (
                <tr>
                  <td colSpan={8} className="p-8 text-center text-slate-400">
                    جاري تحميل بيانات خط الإنتاج...
                  </td>
                </tr>
              ) : filteredInspections.length === 0 ? (
                <tr>
                  <td colSpan={8} className="p-8 text-center text-slate-400">
                    {hasActiveFilter
                      ? "لا توجد نتائج تطابق معايير التصفية الحالية."
                      : "لا توجد قراءات بعد. شغّل python -m app.main في محرك الرؤية لبدء استقبال البيانات."}
                  </td>
                </tr>
              ) : (
                filteredInspections.map((item, idx) => {
                  const rowKey = `${item.batch_id}-${item.bottle_track_id}-${item.timestamp}`;
                  const fillOk =
                    item.measurements.fill_level_pct >= 92 &&
                    item.measurements.fill_level_pct <= 98;
                  const capOk = Math.abs(item.measurements.cap_angle_deg) <= 3.0;
                  const labelOk =
                    Math.abs(item.measurements.label_angle_deg) <= 2.5;
                  const imageUrl = getDefectImageUrl(item.snapshot_path);
                  const fileName = item.snapshot_path
                    ? item.snapshot_path.split(/[\\/]/).pop()
                    : null;

                  return (
                    <tr
                      key={getEventKey(item, idx)}
                      data-row-key={rowKey}
                      className="hover:bg-slate-800/45 transition-colors"
                    >
                      <td className="p-4 font-[var(--font-mono)] font-bold text-cyan-300">
                        #{item.bottle_track_id}
                      </td>
                      <td className="p-4 font-[var(--font-mono)] text-xs text-slate-300">
                        {item.line_id} / {item.batch_id}
                      </td>
                      <td className="p-4">
                        <span
                          className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-bold border ${
                            item.status === "PASSED"
                              ? "border-emerald-500/40 bg-emerald-500/15 text-emerald-300 shadow-[0_0_16px_-4px_rgba(16,185,129,0.5)]"
                              : "border-rose-500/40 bg-rose-500/15 text-rose-300 shadow-[0_0_16px_-4px_rgba(244,63,94,0.5)]"
                          }`}
                        >
                          <span
                            className={`h-1.5 w-1.5 rounded-full ${
                              item.status === "PASSED"
                                ? "bg-emerald-400"
                                : "bg-rose-400"
                            }`}
                          />
                          {item.status}
                        </span>
                      </td>
                      <td className="p-4">
                        {item.defects.length > 0 ? (
                          <div className="flex flex-wrap gap-1.5">
                            {item.defects.map((def) => (
                              <button
                                key={def}
                                onClick={() => setDefectFilter(def)}
                                title="تصفية حسب هذا العيب"
                                className="rounded-md border border-rose-500/30 bg-rose-500/10 px-2 py-0.5 text-[11px] font-[var(--font-mono)] font-semibold text-rose-300 hover:bg-rose-500/20 transition cursor-pointer"
                              >
                                {def}
                              </button>
                            ))}
                          </div>
                        ) : (
                          <span className="text-slate-500 font-[var(--font-mono)] text-xs">
                            CLEAN
                          </span>
                        )}
                      </td>
                      <td className="p-4 font-[var(--font-mono)]">
                        <span
                          className={
                            fillOk
                              ? "text-emerald-300"
                              : "text-rose-400 font-bold"
                          }
                        >
                          {item.measurements.fill_level_pct.toFixed(1)}%
                        </span>
                      </td>
                      <td className="p-4 font-[var(--font-mono)]">
                        <span
                          className={
                            capOk
                              ? "text-slate-200"
                              : "text-amber-400 font-bold"
                          }
                        >
                          {item.measurements.cap_angle_deg.toFixed(1)}°
                        </span>
                      </td>
                      <td className="p-4 font-[var(--font-mono)]">
                        <span
                          className={
                            labelOk
                              ? "text-slate-200"
                              : "text-amber-400 font-bold"
                          }
                        >
                          {item.measurements.label_angle_deg.toFixed(1)}°
                        </span>
                      </td>
                      <td className="p-4">
                        {imageUrl && fileName ? (
                          <button
                            onClick={() => setSelectedInspection(item)}
                            className="inline-flex items-center gap-1.5 rounded-lg border border-cyan-500/35 bg-cyan-500/10 px-2.5 py-1.5 text-xs font-[var(--font-mono)] text-cyan-200 hover:bg-cyan-500/20 transition cursor-pointer"
                          >
                            <Eye className="w-3.5 h-3.5 text-cyan-300" />
                            <span className="max-w-[140px] truncate">
                              {fileName}
                            </span>
                          </button>
                        ) : (
                          <span className="text-slate-500 font-[var(--font-mono)] text-xs">
                            —
                          </span>
                        )}
                      </td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>
      </section>

      {/* Snapshot Preview Modal */}
      {selectedInspection && (
        <div
          onClick={() => setSelectedInspection(null)}
          className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/80 backdrop-blur-md p-4"
        >
          <div
            onClick={(e) => e.stopPropagation()}
            className="w-full max-w-2xl max-h-[90vh] overflow-y-auto rounded-2xl border border-slate-700/80 bg-slate-900 p-5 sm:p-6 shadow-2xl space-y-4"
          >
            <div className="flex items-start justify-between gap-4 border-b border-slate-800 pb-3">
              <div className="space-y-1">
                <div className="flex items-center gap-2">
                  <h3 className="text-base sm:text-lg font-bold text-white">
                    معاينة لقطة الفحص — زجاجة #
                    {selectedInspection.bottle_track_id}
                  </h3>
                  <span
                    className={`rounded-full px-2.5 py-0.5 text-[11px] font-[var(--font-mono)] font-bold border ${
                      selectedInspection.status === "PASSED"
                        ? "border-emerald-500/40 bg-emerald-500/15 text-emerald-300"
                        : "border-rose-500/40 bg-rose-500/15 text-rose-300"
                    }`}
                  >
                    {selectedInspection.status}
                  </span>
                </div>
                <p className="text-xs text-slate-400 font-[var(--font-mono)]">
                  {selectedInspection.line_id} / {selectedInspection.batch_id}
                </p>
                <div className="inline-flex items-center gap-1.5 text-xs text-cyan-300/90 font-[var(--font-mono)]">
                  <Clock className="w-3.5 h-3.5 text-cyan-400" />
                  <span>{formatFullTimestamp(selectedInspection.timestamp)}</span>
                </div>
              </div>

              <button
                onClick={() => setSelectedInspection(null)}
                aria-label="إغلاق النافذة"
                className="rounded-lg border border-slate-700 bg-slate-800/80 p-2 text-slate-300 hover:text-white transition cursor-pointer shrink-0"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            {modalImageUrl ? (
              <div className="overflow-hidden rounded-xl border border-slate-800 bg-slate-950 flex items-center justify-center">
                <img
                  src={modalImageUrl}
                  alt={`لقطة الزجاجة ${selectedInspection.bottle_track_id}`}
                  className="max-h-[380px] w-auto object-contain"
                />
              </div>
            ) : (
              <div className="rounded-xl border border-slate-800 bg-slate-950 p-6 text-center text-sm text-slate-400">
                لا توجد صورة مرتبطة بهذا السجل.
              </div>
            )}

            <div className="rounded-xl border border-slate-800 bg-slate-950/70 p-3.5 space-y-2">
              <div className="text-xs font-bold text-slate-300">
                تفاصيل العيوب والحدود المرجعية:
              </div>
              {selectedInspection.defects.length > 0 ? (
                <ul className="space-y-1.5 text-xs">
                  {selectedInspection.defects.map((def) => (
                    <li
                      key={def}
                      className="flex items-center justify-between gap-2 rounded-lg border border-rose-500/25 bg-rose-500/10 px-3 py-1.5 text-rose-200"
                    >
                      <span className="font-[var(--font-mono)] font-bold text-rose-300">
                        {def}
                      </span>
                      <span>
                        {DEFECT_META[def]?.title || "مخالفة لمعايير الجودة"} (
                        {DEFECT_META[def]?.description || "خارج الحدود"})
                      </span>
                    </li>
                  ))}
                </ul>
              ) : (
                <p className="text-xs text-emerald-300">
                  جميع القياسات ضمن الحدود المسموحة (التعبئة 92%–98%، الغطاء ≤
                  3.0°، الملصق ≤ 2.5°).
                </p>
              )}
            </div>

            <div className="grid grid-cols-3 gap-3 text-center font-[var(--font-mono)] text-xs">
              <div className="rounded-xl border border-slate-800 bg-slate-950/80 p-3">
                <div className="text-slate-400">التعبئة (92–98%)</div>
                <div className="mt-1 text-sm font-bold text-cyan-300">
                  {selectedInspection.measurements.fill_level_pct.toFixed(1)}%
                </div>
              </div>
              <div className="rounded-xl border border-slate-800 bg-slate-950/80 p-3">
                <div className="text-slate-400">زاوية الغطاء (≤3.0°)</div>
                <div className="mt-1 text-sm font-bold text-amber-300">
                  {selectedInspection.measurements.cap_angle_deg.toFixed(1)}°
                </div>
              </div>
              <div className="rounded-xl border border-slate-800 bg-slate-950/80 p-3">
                <div className="text-slate-400">زاوية الملصق (≤2.5°)</div>
                <div className="mt-1 text-sm font-bold text-emerald-300">
                  {selectedInspection.measurements.label_angle_deg.toFixed(1)}°
                </div>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}