// Display-only formatting. No business logic — every number already arrives
// computed from the BFF; we only render it.

export function record(wins: number, losses: number, ties: number): string {
  return ties > 0 ? `${wins}-${losses}-${ties}` : `${wins}-${losses}`;
}

export function num(value: number | null | undefined, dp = 2): string {
  if (value === null || value === undefined) return "—";
  // A value that rounds to zero prints as "0.00", never "-0.00".
  const shown = Number(value.toFixed(dp)) === 0 ? 0 : value;
  return shown.toLocaleString("en-US", {
    minimumFractionDigits: dp,
    maximumFractionDigits: dp,
  });
}

/** Like `num`, but a whole number (a count of games, wins, names) prints without decimals. */
export function count(value: number | null | undefined, dp = 2): string {
  if (value === null || value === undefined) return "—";
  // Judge wholeness after rounding, so float noise (3.0000001) still reads "3".
  return num(value, Number.isInteger(Number(value.toFixed(dp))) ? 0 : dp);
}

export function pct(value: number | null | undefined): string {
  if (value === null || value === undefined) return "—";
  return `${(value * 100).toFixed(0)}%`;
}

export function ordinal(n: number | null | undefined): string {
  if (n === null || n === undefined) return "—";
  const s = ["th", "st", "nd", "rd"];
  const v = n % 100;
  return n + (s[(v - 20) % 10] ?? s[v] ?? s[0]);
}

export function initials(name: string | null | undefined): string {
  if (!name) return "··";
  const parts = name.trim().split(/\s+/);
  return (parts[0]?.[0] ?? "") + (parts[1]?.[0] ?? parts[0]?.[1] ?? "");
}

const NAME_SUFFIXES = new Set(["jr", "sr", "ii", "iii", "iv", "v"]);
const DEFENSE_POSITIONS = new Set(["DEF", "DST", "D/ST"]);

/** A player's name for a tight chart label: "B. Robinson", or the surname alone
 *  with `initial: false`. Suffixes are skipped ("M. Harrison", not "M. Jr."), and a
 *  team defense reads as its nickname ("Broncos", not "D. Broncos"). */
export function shortPlayerName(
  name: string | null | undefined,
  position?: string | null,
  { initial = true }: { initial?: boolean } = {},
): string {
  if (!name) return "—";
  const parts = name.trim().split(/\s+/);
  if (parts.length < 2) return name.trim();
  const last = parts[parts.length - 1];
  if (position && DEFENSE_POSITIONS.has(position.toUpperCase())) return last;
  const words = NAME_SUFFIXES.has(last.replace(/\./g, "").toLowerCase()) ? parts.slice(0, -1) : parts;
  const surname = words[words.length - 1];
  return initial && words.length > 1 ? `${words[0][0]}. ${surname}` : surname;
}

/** URL for a team's season logo, streamed by the BFF from Phase 1's asset
 *  store. `<Chip avatarUrl=…>` renders it and falls back to the name monogram
 *  on a missing avatar / 404 (Q11). Returns undefined when there's no team id. */
export function teamAvatarUrl(teamId: number | null | undefined): string | undefined {
  return teamId == null ? undefined : `/v1/teams/${teamId}/avatar`;
}
