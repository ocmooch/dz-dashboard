import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { BoxScorePage } from "./BoxScorePage";
import { MatchupsPage } from "./MatchupsPage";

// The SPA reaches data only through the generated client; mocking it keeps these
// as pure presentation tests — no network, no business logic under test.
const get = vi.fn();
vi.mock("@/lib/api/client", () => ({ api: { GET: (...args: unknown[]) => get(...args) } }));

// Pin the active season so we don't depend on SeasonProvider's load timing.
vi.mock("@/app/shell/SeasonContext", () => ({
  useSeasons: () => ({
    current: { season_id: 1, season_year: 2017, is_scored: true },
    seasons: [{ season_id: 1, season_year: 2017, is_scored: true }],
    setSeasonId: vi.fn(),
    isLoading: false,
  }),
}));

const envelope = (data: unknown) => ({ data: { data, meta: {} }, error: undefined });

const SEASON_SUMMARY = { season_id: 1, season_year: 2017, regular_season_weeks: 14, playoff_weeks: 3 };

const WEEK_GAMES = {
  season_id: 1,
  season_year: 2017,
  week: 1,
  is_scored: true,
  games: [
    {
      matchup_id: 712,
      is_playoff: false,
      team_a: { team_id: 10, team_name: "Iceman 2017", owner_name: "Iceman", score: 130, is_winner: true },
      team_b: { team_id: 11, team_name: "Goose 2017", owner_name: "Goose", score: 125, is_winner: false },
      margin: 5,
      flags: [
        { kind: "nailbiter", label: "Nailbiter", tone: "accent", team_id: null, detail: "decided by 5.0" },
      ],
      winner_team_id: 10,
    },
    {
      matchup_id: 713,
      is_playoff: false,
      team_a: { team_id: 12, team_name: "Mav 2017", owner_name: "Maverick", score: 180.4, is_winner: true },
      team_b: { team_id: 13, team_name: "Viper 2017", owner_name: "Viper", score: 120, is_winner: false },
      margin: 60.4,
      flags: [
        { kind: "blowout", label: "Blowout", tone: "loss", team_id: null, detail: "60.4-point margin" },
      ],
      winner_team_id: 12,
    },
  ],
};

const BOX = {
  matchup_id: 712,
  season_year: 2017,
  week: 1,
  available: true,
  is_playoff: false,
  winner_team_id: 10,
  margin: 5,
  flags: [{ kind: "nailbiter", label: "Nailbiter", tone: "accent", team_id: null, detail: "decided by 5.0" }],
  home: {
    team_id: 10,
    team_name: "Iceman 2017",
    owner_name: "Iceman",
    total_score: 130,
    starter_points: 104,
    bench_points: 51,
    optimal_total: 117,
    points_left_on_bench: 13,
    beat_projection_by: null,
    lineup: [
      {
        roster_slot: "QB",
        player_id: 1,
        player_name: "Ice QB One",
        position: "QB",
        league_points: 24,
        is_starter: true,
        breakdown: { passing: 24 },
        projection: null,
        projection_delta: null,
        lineup_value: null,
        available: true,
        reason: null,
      },
      {
        roster_slot: "DEF",
        player_id: 2,
        player_name: "Ice D/ST",
        position: "DEF",
        league_points: null,
        is_starter: true,
        breakdown: {},
        projection: null,
        available: false,
        reason: "team_defense_not_scored",
      },
      {
        roster_slot: "BN",
        player_id: 3,
        player_name: "Ice QB Two",
        position: "QB",
        league_points: 26,
        is_starter: false,
        breakdown: { passing: 26 },
        projection: null,
        available: true,
        reason: null,
      },
    ],
  },
  away: {
    team_id: 11,
    team_name: "Goose 2017",
    owner_name: "Goose",
    total_score: 125,
    starter_points: 125,
    bench_points: 10,
    optimal_total: 125,
    points_left_on_bench: 0,
    beat_projection_by: null,
    lineup: [
      {
        roster_slot: "QB",
        player_id: 4,
        player_name: "Goose QB",
        position: "QB",
        league_points: 30,
        is_starter: true,
        breakdown: { passing: 30 },
        projection: null,
        available: true,
        reason: null,
      },
    ],
  },
};

function renderWithProviders(ui: React.ReactNode, initialPath = "/matchups?week=1") {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={client}>
      <MemoryRouter initialEntries={[initialPath]}>
        <Routes>
          <Route path="/matchups" element={ui} />
          <Route path="/matchups/:matchupId" element={ui} />
        </Routes>
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

function routeByPath(path: string) {
  if (path === "/v1/seasons/{season_id}") return envelope(SEASON_SUMMARY);
  if (path === "/v1/seasons/current") return envelope({ available: false });
  if (path === "/v1/seasons/{season_id}/weeks/{week}/matchups") return envelope(WEEK_GAMES);
  if (path === "/v1/matchups/{matchup_id}/box-score") return envelope(BOX);
  throw new Error(`unexpected path ${path}`);
}

beforeEach(() => {
  get.mockReset();
  get.mockImplementation((path: string) => Promise.resolve(routeByPath(path)));
});

afterEach(() => vi.clearAllMocks());

describe("MatchupsPage", () => {
  it("renders one card per deduped game with the winner's score emphasized", async () => {
    renderWithProviders(<MatchupsPage />);
    const ice = await screen.findByText("Iceman 2017");
    expect(ice).toBeInTheDocument();
    expect(screen.getByText("Goose 2017")).toBeInTheDocument();
    // Two games -> two box-score deep links.
    const links = screen.getAllByRole("link");
    expect(links.filter((a) => a.getAttribute("href")?.startsWith("/matchups/"))).toHaveLength(2);
    expect(screen.getByText("130.00")).toBeInTheDocument();
  });

  it("shows the blowout superlative flag on a lopsided game", async () => {
    renderWithProviders(<MatchupsPage />);
    await screen.findByText("Mav 2017");
    const flag = screen.getByText("Blowout");
    expect(flag).toBeInTheDocument();
    expect(flag.closest(".dz-flag")).toHaveClass("dz-flag--loss");
  });

  it("colors each side's margin with a signed winner and loser value", async () => {
    renderWithProviders(<MatchupsPage />);
    await screen.findByText("Iceman 2017");
    expect(screen.getByText("+5.00")).toHaveClass("text-win");
    expect(screen.getByText("-5.00")).toHaveClass("text-loss");
  });

  it("deep-links each card to its box score", async () => {
    renderWithProviders(<MatchupsPage />);
    await screen.findByText("Iceman 2017");
    const link = screen.getAllByRole("link").find((a) => a.getAttribute("href") === "/matchups/712");
    expect(link).toBeDefined();
  });

  it("steps the week and refetches for the new week", async () => {
    renderWithProviders(<MatchupsPage />);
    await screen.findByText("Iceman 2017");
    await userEvent.click(screen.getByRole("button", { name: "Next week" }));
    await waitFor(() => {
      const matchupCalls = get.mock.calls.filter(
        (c) => c[0] === "/v1/seasons/{season_id}/weeks/{week}/matchups",
      );
      expect(matchupCalls.some((c) => (c[1] as any).params.path.week === 2)).toBe(true);
    });
  });

  it("surfaces an unscored-season gap badge instead of faking scores", async () => {
    get.mockImplementation((path: string) => {
      if (path === "/v1/seasons/{season_id}/weeks/{week}/matchups")
        return Promise.resolve(envelope({ ...WEEK_GAMES, is_scored: false }));
      return Promise.resolve(routeByPath(path));
    });
    renderWithProviders(<MatchupsPage />);
    // The affordance scopes the gap to per-player scoring for the season, and is
    // year-agnostic (the pre-2016 reconstruction has landed; F-51) — it never
    // labels the team-level grid incomplete.
    const banner = await screen.findByText(/per-player fantasy scoring isn't available for this season/i);
    expect(banner).toBeInTheDocument();
  });
});

describe("MatchupsPage default week (review H3/L6)", () => {
  const weeksFetched = () =>
    get.mock.calls
      .filter((c) => c[0] === "/v1/seasons/{season_id}/weeks/{week}/matchups")
      .map((c) => (c[1] as any).params.path.week);
  const withCurrent = (current: unknown) =>
    get.mockImplementation((path: string) =>
      Promise.resolve(path === "/v1/seasons/current" ? envelope(current) : routeByPath(path)),
    );

  it("opens the in-progress season on its pending week, never flashing week 1", async () => {
    withCurrent({ available: true, season_id: 1, pending_week: 9, last_finalized_week: 8 });
    renderWithProviders(<MatchupsPage />, "/matchups");
    await screen.findByText("Iceman 2017");
    expect(weeksFetched()).toEqual([9]);
    expect(screen.getByText("week 9")).toBeInTheDocument();
  });

  it("opens a completed season on its last week", async () => {
    withCurrent({ available: true, season_id: 99, pending_week: 9, last_finalized_week: 8 });
    renderWithProviders(<MatchupsPage />, "/matchups");
    await screen.findByText("Iceman 2017");
    // SEASON_SUMMARY: 14 regular + 3 playoff weeks.
    expect(weeksFetched()).toEqual([17]);
  });

  it("keeps ?week= authoritative over both defaults", async () => {
    withCurrent({ available: true, season_id: 1, pending_week: 9, last_finalized_week: 8 });
    renderWithProviders(<MatchupsPage />, "/matchups?week=3");
    await screen.findByText("Iceman 2017");
    expect(weeksFetched()).toEqual([3]);
    expect(get.mock.calls.some((c) => c[0] === "/v1/seasons/current")).toBe(false);
  });

  it("points an empty postseason week at the Playoffs page", async () => {
    get.mockImplementation((path: string) => {
      if (path === "/v1/seasons/{season_id}/weeks/{week}/matchups")
        return Promise.resolve(envelope({ ...WEEK_GAMES, games: [] }));
      return Promise.resolve(routeByPath(path));
    });
    renderWithProviders(<MatchupsPage />, "/matchups?week=15");
    const link = await screen.findByRole("link", { name: /view playoffs/i });
    expect(link).toHaveAttribute("href", "/playoffs");
    expect(screen.queryByText("No games this week")).not.toBeInTheDocument();
  });
});

describe("BoxScorePage", () => {
  it("renders both teams with starter/optimal/bench/left-on-bench stats", async () => {
    renderWithProviders(<BoxScorePage />, "/matchups/712");
    await screen.findByText("Iceman 2017");
    expect(screen.getByText("Goose 2017")).toBeInTheDocument();
    expect(screen.getAllByText("Starters").length).toBeGreaterThan(0);
    expect(screen.getByText("104.00")).toBeInTheDocument(); // home starters
    expect(screen.getByText("117.00")).toBeInTheDocument(); // home optimal
    expect(screen.getByText("13.00")).toBeInTheDocument(); // points left on bench
  });

  it("renders a DST starter as a DataGap, never a zero", async () => {
    renderWithProviders(<BoxScorePage />, "/matchups/712");
    await screen.findByText("Ice D/ST");
    const gap = screen.getByText(/team defense not scored/i);
    expect(gap).toBeInTheDocument();
    expect(gap.textContent).not.toMatch(/\b0\b/);
  });

  it("separates bench players from starters", async () => {
    renderWithProviders(<BoxScorePage />, "/matchups/712");
    await screen.findByText("Ice QB Two");
    expect(screen.getByText("bench")).toBeInTheDocument();
  });

  it("shows the no-contest resolution banner and the Wk17+19 badge", async () => {
    get.mockImplementation(() =>
      Promise.resolve(
        envelope({
          matchup_id: 555,
          season_year: 2022,
          week: 17,
          available: true,
          is_playoff: true,
          bracket_tier: "championship",
          game_label: "Championship",
          winner_team_id: 20,
          margin: 38.54,
          resolution_note:
            "The 2022 NFL Week-17 Bills@Bengals game was suspended after Damar Hamlin's " +
            "cardiac arrest and ruled a no-contest by the NFL (never replayed).",
          home: {
            team_id: 20,
            team_name: "Team 135",
            owner_name: "Owner 10",
            total_score: 139.54,
            starter_points: 139.54,
            bench_points: 0,
            optimal_total: 139.54,
            points_left_on_bench: 0,
            beat_projection_by: null,
            lineup: [
              {
                roster_slot: "QB",
                player_id: 1,
                player_name: "Joe Burrow",
                position: "QB",
                league_points: 27.34,
                is_starter: true,
                breakdown: { passing: 20.44, rushing: 6.9 },
                projection: null,
                projection_delta: null,
                lineup_value: null,
                available: true,
                reason: null,
                context_label: "Wk17+19",
                context_detail: "Game cancelled (Hamlin no-contest).",
                hamlin_substitute: {
                  basis: "no_contest_wk17partial_plus_wk19",
                  league_points: 27.34,
                  wk17_partial: { points: 6.08, raw_stats: { passing_yards: 52 } },
                  wk19: { points: 21.26, raw_stats: { passing_yards: 209 } },
                },
              },
            ],
          },
          away: null,
        }),
      ),
    );
    renderWithProviders(<BoxScorePage />, "/matchups/555");
    await screen.findByText("Team 135");
    expect(screen.getByText(/no-contest resolution/i)).toBeInTheDocument();
    expect(screen.getByText(/ruled a no-contest/i)).toBeInTheDocument();
    expect(screen.getByText("Wk17+19")).toBeInTheDocument();
    // The title game carries its own Championship badge, not a generic "playoff" one.
    expect(screen.getByText(/🏆 Championship/)).toBeInTheDocument();
    expect(screen.queryByText("playoff")).not.toBeInTheDocument();
  });

  it("shows an unscored-season box score as a gap, not zeros", async () => {
    get.mockImplementation(() =>
      Promise.resolve(
        envelope({
          matchup_id: 99,
          season_year: 2026,
          week: 1,
          available: false,
          reason: "season_unscored",
          is_playoff: false,
          home: null,
          away: null,
          winner_team_id: null,
        }),
      ),
    );
    renderWithProviders(<BoxScorePage />, "/matchups/99");
    expect(await screen.findByText(/Per-player scoring not available for this season/i)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /View week 1 matchups/i })).toHaveAttribute(
      "href",
      "/matchups?week=1",
    );
  });

  it("labels did-not-play zeroes as DNP unless the backend provides an Out context", async () => {
    get.mockImplementation(() =>
      Promise.resolve(
        envelope({
          matchup_id: 77,
          season_year: 2017,
          week: 5,
          available: true,
          is_playoff: false,
          winner_team_id: 20,
          home: {
            team_id: 20,
            team_name: "Maverick 2017",
            owner_name: "Maverick",
            total_score: 100,
            starter_points: 100,
            bench_points: 0,
            optimal_total: 100,
            points_left_on_bench: 0,
            beat_projection_by: null,
            lineup: [
              {
                roster_slot: "IR",
                player_id: 30,
                player_name: "Hurt Hero",
                position: "WR",
                league_points: 0,
                is_starter: false,
                breakdown: {},
                projection: null,
                projection_delta: null,
                available: true,
                reason: null,
                zero_reason: "did_not_play",
                zero_detail: null,
                context_label: "Out",
                context_detail: "Ruled out - hamstring.",
              },
              {
                roster_slot: "BN",
                player_id: 31,
                player_name: "Bye Week Body",
                position: "RB",
                league_points: 0,
                is_starter: false,
                breakdown: {},
                projection: null,
                projection_delta: null,
                available: true,
                reason: null,
                zero_reason: "did_not_play",
                zero_detail: null,
                context_label: "DNP",
                context_detail: "Team played but no stat/scored row was recorded.",
              },
            ],
          },
          away: null,
        }),
      ),
    );
    renderWithProviders(<BoxScorePage />, "/matchups/77");
    const irRow = (await screen.findByText("Hurt Hero")).closest("tr")!;
    const irCells = within(irRow).getAllByRole("cell");
    expect(irCells[irCells.length - 1]).toHaveTextContent("Out");
    const byeRow = screen.getByText("Bye Week Body").closest("tr")!;
    const byeCells = within(byeRow).getAllByRole("cell");
    expect(byeCells[byeCells.length - 1]).toHaveTextContent("DNP");
    // Neither is the amber honesty/data-gap affordance.
    expect(screen.queryByText(/Data not available/i)).not.toBeInTheDocument();
  });

  it("uses the signed value color without repeating hit or miss copy", async () => {
    get.mockImplementation(() =>
      Promise.resolve(
        envelope({
          ...BOX,
          home: {
            ...BOX.home,
            lineup: [
              {
                ...BOX.home.lineup[0],
                projection: 20,
                projection_delta: 4,
                lineup_value: "starter_hit",
              },
              {
                ...BOX.home.lineup[1],
                projection: 3,
                projection_delta: -3,
                lineup_value: "starter_miss",
              },
            ],
          },
        }),
      ),
    );
    renderWithProviders(<BoxScorePage />, "/matchups/712");

    const positive = await screen.findByText("+4.00");
    const negative = await screen.findByText("-3.00");
    expect(positive).toHaveClass("text-win");
    expect(negative).toHaveClass("text-loss");
    expect(screen.queryByText("hit")).not.toBeInTheDocument();
    expect(screen.queryByText("miss")).not.toBeInTheDocument();
  });

  it("labels an ESPN gap-fill projection and leaves Sleeper projections unlabelled", async () => {
    get.mockImplementation(() =>
      Promise.resolve(
        envelope({
          ...BOX,
          home: {
            ...BOX.home,
            lineup: [
              {
                ...BOX.home.lineup[0],
                projection: 11.77,
                projection_source: "espn",
                projection_delta: 12.23,
              },
              { ...BOX.home.lineup[2], projection: 14, projection_source: "sleeper", projection_delta: 12 },
            ],
          },
        }),
      ),
    );
    renderWithProviders(<BoxScorePage />, "/matchups/712");

    const badge = await screen.findByText("ESPN");
    expect(badge).toHaveAttribute("title", expect.stringMatching(/Sleeper had none/));
    expect(screen.getAllByText("ESPN")).toHaveLength(1);
  });

  it("shows one top-level note (not per-row gaps) when the season has no projections", async () => {
    get.mockImplementation(() =>
      Promise.resolve(
        envelope({
          ...BOX,
          season_year: 2017,
          projections_available: false,
          projection_reason: "projections_not_captured",
        }),
      ),
    );
    renderWithProviders(<BoxScorePage />, "/matchups/712");

    // A single page-level note explains the blank columns…
    expect(
      await screen.findByText(/Projection data isn.t available for the 2017 season/),
    ).toBeInTheDocument();
    // …and no per-player projection gap chip is rendered.
    expect(screen.queryByText("Projections not captured for this season/week")).toBeNull();
  });

  it("explains a 0 by context: bye / DNP label, an unexpected flag, or a bare 0", async () => {
    get.mockImplementation(() =>
      Promise.resolve(
        envelope({
          matchup_id: 88,
          season_year: 2022,
          week: 14,
          available: true,
          is_playoff: false,
          winner_team_id: 40,
          home: {
            team_id: 40,
            team_name: "Zeroes 2022",
            owner_name: "Zed",
            total_score: 0,
            starter_points: 0,
            bench_points: 0,
            optimal_total: 0,
            points_left_on_bench: 0,
            beat_projection_by: null,
            lineup: [
              {
                roster_slot: "WR",
                player_id: 50,
                player_name: "Bye Guy",
                position: "WR",
                league_points: 0,
                is_starter: true,
                breakdown: {},
                projection: null,
                available: true,
                reason: null,
                zero_reason: "bye",
                zero_detail: null,
                context_label: "Bye",
                context_detail: "NFL team was on bye; zero is expected.",
              },
              {
                roster_slot: "WR",
                player_id: 51,
                player_name: "Scratch Guy",
                position: "WR",
                league_points: 0,
                is_starter: true,
                breakdown: {},
                projection: null,
                available: true,
                reason: null,
                zero_reason: "did_not_play",
                zero_detail: null,
                context_label: "DNP",
                context_detail: "Team played but no stat/scored row was recorded.",
              },
              {
                roster_slot: "WR",
                player_id: 52,
                player_name: "Mismatch Guy",
                position: "WR",
                league_points: 0,
                is_starter: true,
                breakdown: {},
                projection: null,
                available: true,
                reason: null,
                zero_reason: "unexpected",
                zero_detail: "nflverse credits 8 pts but the league scored 0 — likely a scratch.",
                context_label: "Check",
                context_detail: "nflverse credits 8 pts but the league scored 0 — likely a scratch.",
              },
              {
                roster_slot: "WR",
                player_id: 53,
                player_name: "Goose Egg",
                position: "WR",
                league_points: 0,
                is_starter: true,
                breakdown: {},
                projection: null,
                available: true,
                reason: null,
                zero_reason: null,
                zero_detail: null,
              },
              {
                roster_slot: "RES",
                player_id: 54,
                player_name: "Reserve Scorer",
                position: "WR",
                league_points: 12.1,
                is_starter: false,
                breakdown: {},
                projection: null,
                available: true,
                reason: null,
                zero_reason: null,
                zero_detail: null,
                context_label: "RES + pts",
                context_detail: "Recorded in RES while also credited with points.",
              },
            ],
          },
          away: null,
        }),
      ),
    );
    renderWithProviders(<BoxScorePage />, "/matchups/88");

    const ptsCell = async (name: string) => {
      const row = (await screen.findByText(name)).closest("tr")!;
      const cells = within(row).getAllByRole("cell");
      return cells[cells.length - 1];
    };

    expect(await ptsCell("Bye Guy")).toHaveTextContent("Bye");
    expect(await ptsCell("Scratch Guy")).toHaveTextContent("DNP");
    expect(await ptsCell("Mismatch Guy")).toHaveTextContent("!");
    // The clean played-0 shows a bare number with no status tag or warning.
    const clean = await ptsCell("Goose Egg");
    expect(clean).toHaveTextContent("0");
    expect(clean).not.toHaveTextContent(/Bye|DNP|Check|!/);
    const reserve = await ptsCell("Reserve Scorer");
    expect(reserve).toHaveTextContent("12.10");
    const reserveRow = screen.getByText("Reserve Scorer").closest("tr")!;
    expect(reserveRow).toHaveTextContent("RES");
  });

  it("shows one reconstruction caveat for an audit-snapshot week instead of per-player DATA badges", async () => {
    get.mockImplementation(() =>
      Promise.resolve(
        envelope({
          matchup_id: 193,
          season_year: 2025,
          week: 1,
          available: true,
          is_playoff: false,
          winner_team_id: 4,
          home: {
            team_id: 4,
            team_name: "Reconstructed Squad",
            owner_name: "Audit",
            total_score: 100,
            starter_points: 100,
            bench_points: 0,
            optimal_total: 100,
            points_left_on_bench: 0,
            beat_projection_by: null,
            roster_reconstructed: true,
            roster_reconstructed_note:
              "Week-1 lineup is reconstructed from a roster-audit snapshot; " +
              "player-to-team attribution and lineup slots are approximate.",
            lineup: [
              {
                roster_slot: "QB",
                player_id: 60,
                player_name: "Drifted Starter",
                position: "QB",
                league_points: 20,
                is_starter: true,
                breakdown: {},
                projection: null,
                available: true,
                reason: null,
                zero_reason: null,
                zero_detail: null,
                // The backend suppresses DATA on reconstructed weeks; the row
                // carries no context_label even though it drifts from txns.
                context_label: null,
                context_detail: null,
              },
            ],
          },
          away: null,
        }),
      ),
    );
    renderWithProviders(<BoxScorePage />, "/matchups/193");

    expect(await screen.findByText(/reconstructed from a roster-audit snapshot/i)).toBeInTheDocument();
    // No per-player DATA badge anywhere on a reconstructed week.
    expect(screen.queryByText("DATA")).not.toBeInTheDocument();
  });

  it("emphasizes the winning team's total score", async () => {
    renderWithProviders(<BoxScorePage />, "/matchups/712");
    await screen.findByText("Iceman 2017");
    const winnerScore = screen.getByText("130.00");
    expect(winnerScore).toHaveClass("text-win");
    // The loser's total appears muted (other 125.00s are stat values, not the header).
    expect(screen.getAllByText("125.00").some((el) => el.classList.contains("text-muted"))).toBe(true);
  });

  it("shows the same superlative flags and a signed margin as the weekly grid", async () => {
    renderWithProviders(<BoxScorePage />, "/matchups/712");
    await screen.findByText("Iceman 2017");
    expect(screen.getByText("Nailbiter")).toBeInTheDocument();
    // Winner +5, loser −5 beside each total.
    expect(screen.getByText("+5.00")).toHaveClass("text-win");
    expect(screen.getByText("-5.00")).toHaveClass("text-loss");
  });
});

describe("Sleeper D3: unfinished week and Sleeper box scores", () => {
  const pendingTeam = (team_id: number, team_name: string) => ({
    team_id,
    team_name,
    owner_name: null,
    score: null,
    is_winner: false,
    is_sacko: false,
    entering_record: { wins: 4, losses: 4, ties: 0 },
  });

  it("shows a pending week as pairings awaiting final, with no scores", async () => {
    get.mockImplementation((path: string) => {
      if (path === "/v1/seasons/{season_id}/weeks/{week}/matchups")
        return Promise.resolve(
          envelope({
            season_id: 1,
            season_year: 2026,
            week: 9,
            is_scored: true,
            pending: true,
            games: [
              {
                matchup_id: 125,
                is_playoff: false,
                pending: true,
                team_a: pendingTeam(30, "Charlie"),
                team_b: pendingTeam(31, "Delta"),
                margin: null,
                winner_team_id: null,
                flags: [],
              },
            ],
          }),
        );
      return Promise.resolve(routeByPath(path));
    });
    renderWithProviders(<MatchupsPage />, "/matchups?week=9");
    expect(await screen.findByText("Charlie")).toBeInTheDocument();
    expect(screen.getByText("Awaiting final")).toBeInTheDocument();
    expect(screen.getByText(/isn.t final yet/)).toBeInTheDocument();
    expect(screen.getAllByLabelText("No score yet")).toHaveLength(2);
    expect(screen.queryByText("0.00")).not.toBeInTheDocument();
  });

  it("shows a pending week's box score as a week_pending gap", async () => {
    get.mockImplementation(() =>
      Promise.resolve(
        envelope({
          matchup_id: 125,
          season_year: 2026,
          week: 9,
          available: false,
          reason: "week_pending",
          is_playoff: false,
          official_points_source: "sleeper",
          commissioner_override: null,
        }),
      ),
    );
    renderWithProviders(<BoxScorePage />, "/matchups/125");
    expect(await screen.findByText(/This week isn.t final yet/)).toBeInTheDocument();
    expect(screen.queryByText(/Team totals can still be reviewed/)).not.toBeInTheDocument();
  });

  it("notes a commissioner override and the official points source", async () => {
    get.mockImplementation(() =>
      Promise.resolve(
        envelope({
          ...BOX,
          season_year: 2026,
          official_points_source: "sleeper",
          commissioner_override: { official: 112.46, custom: 117.46 },
          home: {
            ...BOX.home,
            lineup: BOX.home.lineup.map((p) =>
              p.roster_slot === "BN" ? { ...p, slot_note: "bench_or_reserve" } : p,
            ),
          },
        }),
      ),
    );
    renderWithProviders(<BoxScorePage />, "/matchups/712");
    expect(
      await screen.findByText(/Sleeper scored this team 112.46; the commissioner awarded 117.46/),
    ).toBeInTheDocument();
    expect(screen.getByText(/Official player points from Sleeper\./)).toBeInTheDocument();
    expect(screen.getAllByLabelText(/Bench or reserve/).length).toBeGreaterThan(0);
  });
});
