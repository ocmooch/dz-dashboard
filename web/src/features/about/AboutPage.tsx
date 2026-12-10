import { useQuery } from "@tanstack/react-query";

import { Badge, Card, CardHeader, EraMarker, ErrorState, Skeleton, Stat } from "@/design-system";
import { api } from "@/lib/api/client";
import { capabilityStateLabel, eraStandingsCoverage } from "@/lib/platform";
import { qk } from "@/lib/queryKeys";

async function fetchMeta() {
  const { data, error } = await api.GET("/v1/meta");
  if (error || !data) throw new Error("Failed to load coverage");
  return data.data;
}

async function fetchCoverage() {
  const { data, error } = await api.GET("/v1/meta/coverage");
  if (error || !data) throw new Error("Failed to load integrity coverage");
  return data.data;
}

async function fetchCapabilities() {
  const { data, error } = await api.GET("/v1/meta/capabilities");
  if (error || !data) throw new Error("Failed to load capabilities");
  return data.data;
}

function humanizeKey(key: string): string {
  const s = key.replace(/_/g, " ");
  return s.charAt(0).toUpperCase() + s.slice(1);
}

/** Platform eras + the seasons-by-capabilities matrix (Sleeper D1). `not_used` cells are blank. */
function CapabilityMatrixCard() {
  const meta = useQuery({ queryKey: qk.meta, queryFn: fetchMeta });
  const caps = useQuery({ queryKey: qk.capabilities, queryFn: fetchCapabilities });
  const eras = meta.data?.platform_eras ?? [];
  const matrix = caps.data;
  return (
    <div data-testid="capability-matrix">
      <Card className="p-5">
        <CardHeader eyebrow="platforms" title="What each season's platform recorded" />
        {eras.length > 0 && (
          <div className="mb-3 flex flex-wrap items-center gap-4 p-1">
            {eras.map((e) => (
              <span key={`${e.platform}-${e.start_year}`} className="flex items-center gap-2">
                <EraMarker label={e.label} />
                <span className="num text-muted">
                  {e.start_year}–{e.end_year ?? ""}
                </span>
              </span>
            ))}
          </div>
        )}
        {caps.isLoading && <Skeleton className="h-40 w-full" />}
        {matrix && (
          <div className="overflow-x-auto">
            <table className="dz-table text-[var(--fs-xs)]">
              <thead>
                <tr>
                  <th>Capability</th>
                  {matrix.seasons.map((s) => (
                    <th key={s.season_id} className="num" title={s.platform_label}>
                      {s.season_year}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {matrix.keys.map((key) => (
                  <tr key={key}>
                    <td className="font-medium text-text">{humanizeKey(key)}</td>
                    {matrix.seasons.map((s) => {
                      const cell = s.cells[key];
                      return (
                        <td key={s.season_id} className="text-muted" title={cell?.note ?? undefined}>
                          {cell ? capabilityStateLabel(cell.state) : ""}
                        </td>
                      );
                    })}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>
    </div>
  );
}

function yearRange(years: number[]): string {
  if (years.length === 0) return "—";
  const lo = Math.min(...years);
  const hi = Math.max(...years);
  return lo === hi ? `${lo}` : `${lo}–${hi}`;
}

/** One row in the reliability map: a data domain, its honest status, and the note. */
function GapRow({
  domain,
  status,
  tone,
  note,
}: {
  domain: string;
  status: string;
  tone: "win" | "loss" | "gap" | "accent";
  note: string;
}) {
  return (
    <tr>
      <td className="font-medium text-text">{domain}</td>
      <td>
        <Badge variant={tone}>{status}</Badge>
      </td>
      <td className="text-muted">{note}</td>
    </tr>
  );
}

/** Coverage / About (`/about`) — the honesty layer's home page. Renders what the
 *  database actually contains from /v1/meta, the known gaps drawn from the Phase 1
 *  reliability map, and the source attribution Phase 1 obliges us to surface. */
export function AboutPage() {
  const { data, isLoading, isError, refetch } = useQuery({ queryKey: qk.meta, queryFn: fetchMeta });
  const { data: matrix } = useQuery({ queryKey: qk.coverage, queryFn: fetchCoverage });

  return (
    <div className="dz-rise space-y-4">
      <div>
        <div className="dz-eyebrow mb-1">the honest picture</div>
        <h1 className="font-display text-[var(--fs-h1)] font-bold tracking-wide">Coverage &amp; About</h1>
        <p className="mt-2 max-w-2xl text-muted">
          What this dashboard knows, how fresh it is, and where the data genuinely runs out. Nothing here is
          fabricated — absent data is labeled, never shown as a zero.
        </p>
      </div>

      {isLoading && (
        <div className="space-y-4">
          <Skeleton className="h-28 w-full" />
          <Skeleton className="h-48 w-full" />
        </div>
      )}

      {isError && <ErrorState message="Could not reach the analytics service." onRetry={() => refetch()} />}

      {data && (
        <>
          <Card className="p-5">
            <CardHeader eyebrow="freshness" title="Latest pipeline run" />
            <div className="grid grid-cols-2 gap-5 p-1 sm:grid-cols-4">
              <Stat
                label="status"
                value={data.latest_run.status ?? "—"}
                tone={data.latest_run.status === "success" ? "win" : "loss"}
              />
              <Stat label="mode" value={data.latest_run.mode ?? "—"} />
              <Stat
                label="finished"
                value={
                  data.latest_run.finished_at
                    ? new Date(data.latest_run.finished_at).toLocaleDateString("en-US", {
                        month: "short",
                        day: "numeric",
                        year: "numeric",
                      })
                    : "—"
                }
              />
              <Stat label="run" value={data.latest_run.run_id != null ? `#${data.latest_run.run_id}` : "—"} />
            </div>
          </Card>

          <Card className="p-5">
            <CardHeader eyebrow="what's in the database" title="Season coverage" />
            <div className="grid grid-cols-1 gap-5 p-1 sm:grid-cols-3">
              <Stat label="seasons on record" value={yearRange(data.coverage.seasons_present)} />
              <Stat label="scored seasons" value={yearRange(data.coverage.seasons_scored)} tone="accent" />
              <Stat
                label="historical reconstruction"
                value={data.coverage.reconstruction_complete ? "complete" : "pending"}
                tone={data.coverage.reconstruction_complete ? "win" : "loss"}
              />
            </div>
            <p className="px-1 pt-3 text-[var(--fs-sm)] text-muted">
              Per-player scoring covers {yearRange(data.coverage.seasons_scored)}. A season without it — for
              example one still in progress — shows a data-gap marker, not a zero.
            </p>
          </Card>

          <Card>
            <CardHeader eyebrow="reliability map" title="Known gaps" />
            <div className="overflow-x-auto">
              <table className="dz-table">
                <thead>
                  <tr>
                    <th>Data</th>
                    <th>Status</th>
                    <th>What it means</th>
                  </tr>
                </thead>
                <tbody>
                  <GapRow
                    domain="Raw weekly stats (nflverse)"
                    status="solid"
                    tone="win"
                    note="2010–present, every season. Used freely."
                  />
                  <GapRow
                    domain="Scored fantasy points"
                    status={`scored ${yearRange(data.coverage.seasons_scored)}`}
                    tone="accent"
                    note={`Seasons without scoring (e.g. one still in progress) render as “not scored”, never as 0 points.`}
                  />
                  {((data.platform_eras ?? []).length > 0
                    ? data.platform_eras
                    : [{ platform: "nfl_com", label: "NFL.com", start_year: null, end_year: null }]
                  ).map((era) => {
                    const years =
                      era.start_year != null ? ` (${era.start_year}–${era.end_year ?? "present"})` : "";
                    const row = eraStandingsCoverage(era.platform, data.coverage.reconstruction_complete);
                    return (
                      <GapRow
                        key={era.platform}
                        domain={`Standings, lineups & matchups — ${era.label}${years}`}
                        status={row.status}
                        tone={row.tone}
                        note={row.note}
                      />
                    );
                  })}
                  <GapRow
                    domain="Player availability (FA / owned)"
                    status={
                      data.coverage.availability_current_season_only ? "current season only" : "full history"
                    }
                    tone={data.coverage.availability_current_season_only ? "gap" : "win"}
                    note="History was never snapshotted; past-season availability is not reconstructable."
                  />
                  <GapRow
                    domain="Team-defense / DST scoring"
                    status={data.coverage.dst_scoring_complete ? "scored" : "not scored"}
                    tone={data.coverage.dst_scoring_complete ? "win" : "gap"}
                    note={
                      data.coverage.dst_scoring_complete
                        ? "Team defense is scored from nflverse rollups; a missing team/week row still shows as a gap, never a 0."
                        : "Team-defense rollups still backfilling; affected DST slots are marked as a known gap."
                    }
                  />
                  <GapRow
                    domain="Player identity"
                    status={
                      matrix?.relevance.source_identity_mismatch_count
                        ? `${matrix.relevance.source_identity_mismatch_count} mismatch${
                            matrix.relevance.source_identity_mismatch_count === 1 ? "" : "es"
                          }`
                        : "verified"
                    }
                    tone={matrix?.relevance.source_identity_mismatch_count ? "loss" : "win"}
                    note={
                      matrix?.relevance.source_identity_mismatch_count
                        ? "NFL.com records are attached to player identities that conflict with their NFL career era or fantasy position."
                        : "NFL.com roster and transaction identities pass the source-ownership integrity audit."
                    }
                  />
                </tbody>
              </table>
            </div>
          </Card>

          <CapabilityMatrixCard />

          <Card className="p-5">
            <CardHeader eyebrow="provenance" title="Sources & attribution" />
            <div className="space-y-4 p-1 text-muted">
              <div>
                <div className="font-medium text-text">nflverse</div>
                <p className="text-[var(--fs-sm)]">
                  Raw weekly NFL player statistics and identifiers. Released under{" "}
                  <a
                    className="text-accent hover:underline"
                    href="https://creativecommons.org/licenses/by/4.0/"
                    target="_blank"
                    rel="noreferrer noopener"
                  >
                    CC&nbsp;BY&nbsp;4.0
                  </a>
                  .
                </p>
              </div>
              <div>
                <div className="font-medium text-text">Sleeper</div>
                <p className="text-[var(--fs-sm)]">
                  Player identity cross-IDs, projections, and trending-player signals.
                </p>
              </div>
              <p className="border-t border-[var(--border)] pt-3 text-[var(--fs-sm)] text-faint">
                This dashboard reads only the Phase&nbsp;1 pipeline database. It never calls NFL.com,
                nflverse, or Sleeper directly, and never writes back.
              </p>
            </div>
          </Card>
        </>
      )}
    </div>
  );
}
