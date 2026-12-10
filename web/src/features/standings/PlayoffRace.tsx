import { Badge, Card, CardHeader } from "@/design-system";
import type { components } from "@/lib/api/schema.d.ts";
import {
  longShotText,
  PLAYOFF_EARLY_LOOK_TEXT,
  PLAYOFF_EARLY_TEXT,
  PLAYOFF_SCENARIOS_TITLE,
  playoffStatusLabel,
  plausibilityText,
  scenarioConditionText,
  scenarioGoalText,
  seedRangeText,
  type PlayoffStatus,
} from "@/lib/platform";

type Standings = components["schemas"]["Standings"];
type StandingRow = components["schemas"]["StandingRow"];
type PlayoffScenario = components["schemas"]["PlayoffScenario"];
type ScenarioPath = components["schemas"]["ScenarioPath"];

/** Paths shown before "All paths": Sleeper shows a short list, fewest conditions first. */
const SHORT_LIST = 3;

export function PlayoffStatusBadge({ row, field }: { row: StandingRow; field: number | null | undefined }) {
  const label = playoffStatusLabel(row.playoff_status as PlayoffStatus | null);
  if (!label) return null;
  const variant = row.playoff_status === "eliminated" ? "loss" : "win";
  return (
    <span title={seedRangeText(row.seed_range, field) ?? undefined}>
      <Badge variant={variant}>{label}</Badge>
    </span>
  );
}

export function SeedCell({ row, field }: { row: StandingRow; field: number | null | undefined }) {
  return <span title={seedRangeText(row.seed_range, field) ?? undefined}>{row.seed ?? "—"}</span>;
}

/** "early" phase: a quiet note plus an opt-in, collapsed look at the (wide) seed ranges. */
export function EarlyLook({ data }: { data: Standings }) {
  if (data.playoff_race_phase !== "early") return null;
  const ranged = data.rows.filter((r) => r.seed_range);
  return (
    <div className="space-y-1 text-[var(--fs-sm)] text-muted" role="note">
      <p>{PLAYOFF_EARLY_TEXT}</p>
      {ranged.length > 0 && (
        <details>
          <summary className="cursor-pointer">Early look</summary>
          <p className="mt-1">{PLAYOFF_EARLY_LOOK_TEXT}</p>
          <ul className="mt-1 space-y-0.5">
            {ranged.map((r) => (
              <li key={r.team_id}>
                {r.team_name ?? r.owner_name}: {seedRangeText(r.seed_range, data.playoff_field_size)}
              </li>
            ))}
          </ul>
        </details>
      )}
    </div>
  );
}

function PathLine({
  path,
  nameOf,
  selfId,
}: {
  path: ScenarioPath;
  nameOf: (id: number) => string;
  selfId: number;
}) {
  const p = plausibilityText(path.plausibility);
  return (
    <li>
      {path.conditions.map((c) => scenarioConditionText(c, nameOf, selfId)).join(" · ")}
      {p && <span className="ml-2 text-faint">({p})</span>}
    </li>
  );
}

function ScenarioCard({ entry, nameOf }: { entry: PlayoffScenario; nameOf: (id: number) => string }) {
  const main = entry.paths.filter((p) => !p.long_shot);
  const longShots = entry.paths.filter((p) => p.long_shot);
  const shown = main.slice(0, SHORT_LIST);
  const more = main.slice(SHORT_LIST);
  const shared = (entry.shared ?? []).map((c) => scenarioConditionText(c, nameOf, entry.team_id));
  const onlyShared = entry.paths.length === 1 && entry.paths[0].conditions.length === 0;
  return (
    <div className="rounded-[var(--radius-md)] border border-[var(--border)] p-4" data-testid="scenario-card">
      <div className="font-semibold">{nameOf(entry.team_id)}</div>
      <div className="dz-eyebrow mt-1">{scenarioGoalText(entry.goal)}</div>
      {shared.length > 0 && <p className="mt-1">{shared.join(" · ")}</p>}
      {!onlyShared && (
        <>
          {shared.length > 0 && <p className="mt-2 text-muted">Plus any one of these:</p>}
          <ol className="mt-1 list-decimal space-y-0.5 pl-5">
            {shown.map((p, i) => (
              <PathLine key={i} path={p} nameOf={nameOf} selfId={entry.team_id} />
            ))}
          </ol>
          {more.length > 0 && (
            <details className="mt-1">
              <summary className="cursor-pointer text-muted">All paths ({main.length})</summary>
              <ol className="mt-1 list-decimal space-y-0.5 pl-5" start={SHORT_LIST + 1}>
                {more.map((p, i) => (
                  <PathLine key={i} path={p} nameOf={nameOf} selfId={entry.team_id} />
                ))}
              </ol>
            </details>
          )}
          {longShots.length > 0 && (
            <details className="mt-1">
              <summary className="cursor-pointer text-faint">{longShotText(longShots.length)}</summary>
              <ol className="mt-1 list-decimal space-y-0.5 pl-5">
                {longShots.map((p, i) => (
                  <PathLine key={i} path={p} nameOf={nameOf} selfId={entry.team_id} />
                ))}
              </ol>
            </details>
          )}
        </>
      )}
    </div>
  );
}

/** "open" phase + exact method only (the BFF sends `playoff_scenarios` null otherwise). */
export function PlayoffScenariosPanel({ data }: { data: Standings }) {
  const entries = data.playoff_scenarios;
  if (data.playoff_race_phase !== "open" || !entries || entries.length === 0) return null;
  const names = new Map(
    data.rows.map((r) => [r.team_id, r.team_name ?? r.owner_name ?? `Team ${r.team_id}`]),
  );
  const nameOf = (id: number) => names.get(id) ?? `Team ${id}`;
  const teams = new Set(entries.map((e) => e.team_id)).size;
  return (
    <Card>
      <CardHeader
        eyebrow={teams === 1 ? "1 team can clinch this week" : `${teams} teams can clinch this week`}
        title={PLAYOFF_SCENARIOS_TITLE}
      />
      <div className="grid gap-3 px-5 pb-5 md:grid-cols-2">
        {entries.map((e) => (
          <ScenarioCard key={`${e.team_id}-${e.goal}`} entry={e} nameOf={nameOf} />
        ))}
      </div>
    </Card>
  );
}
