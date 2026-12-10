import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { PlayoffsPage } from "./PlayoffsPage";

const get = vi.fn();
vi.mock("@/lib/api/client", () => ({ api: { GET: (...args: unknown[]) => get(...args) } }));

const seasonState = vi.hoisted(() => ({ status: undefined as string | undefined }));
vi.mock("@/app/shell/SeasonContext", () => ({
  useSeasons: () => ({
    current: { season_id: 1, season_year: 2015, is_scored: false, status: seasonState.status },
    seasons: [{ season_id: 1, season_year: 2015, is_scored: false }],
    setSeasonId: vi.fn(),
    isLoading: false,
  }),
}));

const envelope = (data: unknown) => ({ data: { data, meta: {} }, error: undefined });

const BRACKET = {
  season_id: 1,
  season_year: 2015,
  regular_season_weeks: 13,
  available: true,
  reason: null,
  caveat:
    "Post-regular-season matchups from the source data. Championship versus consolation structure is shown only when source flags distinguish it.",
  consolation_distinguished: true,
  playoff_bracket: {
    size: 6,
    bye_teams: [{ team_id: 1, team_name: "Slider 2015", owner_id: 1, owner_name: "Slider" }],
    rounds: [
      {
        round_num: 1,
        round_label: "First Round",
        bye_teams: [{ team_id: 1, team_name: "Slider 2015", owner_id: 1, owner_name: "Slider" }],
        games: [
          {
            matchup_id: 10,
            is_playoff: true,
            is_consolation: false,
            game_label: null,
            winner_team_id: 2,
            team_a: {
              team_id: 2,
              team_name: "Maverick 2015",
              owner_id: 2,
              owner_name: "Maverick",
              score: 130,
              is_winner: true,
            },
            team_b: {
              team_id: 3,
              team_name: "Goose 2015",
              owner_id: 3,
              owner_name: "Goose",
              score: 110,
              is_winner: false,
            },
          },
        ],
      },
      {
        round_num: 2,
        round_label: "Semifinals",
        bye_teams: [],
        games: [
          {
            matchup_id: 20,
            is_playoff: true,
            is_consolation: false,
            game_label: null,
            winner_team_id: 1,
            team_a: {
              team_id: 1,
              team_name: "Slider 2015",
              owner_id: 1,
              owner_name: "Slider",
              score: 120,
              is_winner: true,
            },
            team_b: {
              team_id: 2,
              team_name: "Maverick 2015",
              owner_id: 2,
              owner_name: "Maverick",
              score: 110,
              is_winner: false,
            },
          },
        ],
      },
      {
        round_num: 3,
        round_label: "Finals",
        bye_teams: [],
        games: [
          {
            matchup_id: 30,
            is_playoff: true,
            is_consolation: false,
            game_label: "Championship",
            winner_team_id: 1,
            team_a: {
              team_id: 1,
              team_name: "Slider 2015",
              owner_id: 1,
              owner_name: "Slider",
              score: 140,
              is_winner: true,
            },
            team_b: {
              team_id: 4,
              team_name: "Iceman 2015",
              owner_id: 4,
              owner_name: "Iceman",
              score: 100,
              is_winner: false,
            },
          },
        ],
      },
    ],
  },
  consolation_bracket: {
    size: 6,
    bye_teams: [],
    rounds: [
      {
        round_num: 1,
        round_label: "First Round",
        bye_teams: [],
        games: [
          {
            matchup_id: 12,
            is_playoff: true,
            is_consolation: true,
            game_label: null,
            winner_team_id: 5,
            team_a: {
              team_id: 5,
              team_name: "Viper 2015",
              owner_id: 5,
              owner_name: "Viper",
              score: 90,
              is_winner: true,
            },
            team_b: {
              team_id: 6,
              team_name: "Rooster 2015",
              owner_id: 6,
              owner_name: "Rooster",
              score: 50,
              is_winner: false,
            },
          },
        ],
      },
    ],
  },
};

const POWER = {
  season_id: 1,
  season_year: 2015,
  through_week: 13,
  regular_season_weeks: 13,
  weights: {
    points_for_per_game: 0.4,
    all_play_win_pct: 0.25,
    win_pct: 0.2,
    recent_points_for_per_game: 0.15,
  },
  explainer: "Power score blends four within-season z-scores per the documented weights.",
  rows: [
    {
      rank: 1,
      team_id: 1,
      team_name: "Slider 2015",
      owner_id: 1,
      owner_name: "Slider",
      wins: 11,
      losses: 2,
      ties: 0,
      points_for: 1500,
      power_score: 1.42,
      points_for_per_game: 115,
      all_play_win_pct: 0.82,
      win_pct: 0.846,
      recent_points_for_per_game: 120,
      z_points_for: 1.3,
      z_all_play_win_pct: 1.2,
      z_win_pct: 1.1,
      z_recent: 1.0,
      standings_rank: 1,
      rank_delta: 0,
    },
  ],
};

let bracketResponse: unknown = BRACKET;

function routeByPath(path: string) {
  if (path === "/v1/seasons/{season_id}/bracket") return envelope(bracketResponse);
  if (path === "/v1/seasons/{season_id}/power") return envelope(POWER);
  throw new Error(`unexpected path ${path}`);
}

function renderPage() {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={client}>
      <MemoryRouter initialEntries={["/playoffs"]}>
        <PlayoffsPage />
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

beforeEach(() => {
  bracketResponse = BRACKET;
  get.mockReset();
  get.mockImplementation((path: string) => Promise.resolve(routeByPath(path)));
});

afterEach(() => vi.clearAllMocks());

describe("PlayoffsPage", () => {
  it("renders playoff and consolation brackets with round labels", async () => {
    renderPage();
    expect(await screen.findByText("Playoffs")).toBeInTheDocument();
    expect(await screen.findByText(/Post-regular-season matchups/i)).toBeInTheDocument();
    expect(screen.getByText("Championship Bracket")).toBeInTheDocument();
    expect(screen.getByText("Consolation Bracket")).toBeInTheDocument();
    expect(screen.getAllByText("First Round").length).toBeGreaterThan(0);
    expect(screen.getByText("Championship")).toBeInTheDocument();
    expect(screen.getAllByText("Slider").length).toBeGreaterThan(0);
    expect(screen.getAllByText(/bye/i).length).toBeGreaterThan(0);
    expect(screen.getAllByRole("link").some((a) => a.getAttribute("href") === "/matchups/30")).toBe(true);
  });

  it("renders a DataGap when no bracket rows are available", async () => {
    bracketResponse = {
      ...BRACKET,
      available: false,
      reason: "bracket_unavailable",
      playoff_bracket: null,
      consolation_bracket: null,
    };

    renderPage();
    expect(await screen.findByText(/Bracket data isn't available/i)).toBeInTheDocument();
    expect(screen.queryByText("Championship Bracket")).not.toBeInTheDocument();
  });

  it("surfaces the 'Power at playoff entry' snapshot linking to the week-by-week lens", async () => {
    renderPage();
    expect(await screen.findByText("Power at playoff entry")).toBeInTheDocument();
    const lensLink = screen.getByText(/week-by-week lens/i).closest("a");
    expect(lensLink).toHaveAttribute("href", "/standings?lens=power");
  });

  it("says 'so far' for the power snapshot while the season is in progress", async () => {
    seasonState.status = "in_progress";
    try {
      renderPage();
      expect(await screen.findByText("Power so far")).toBeInTheDocument();
      expect(screen.queryByText("Power at playoff entry")).not.toBeInTheDocument();
    } finally {
      seasonState.status = undefined;
    }
  });

  it("marks a legacy bracket as derived", async () => {
    renderPage();
    expect(await screen.findByText("Bracket derived from who played whom.")).toBeInTheDocument();
    expect(screen.queryByText(/may change until the playoffs are decided/i)).not.toBeInTheDocument();
  });

  it("renders an undecided official bracket as provisional seeds", async () => {
    const seeded = (matchup_id: number | null, week_pending = false) => ({
      matchup_id,
      is_playoff: true,
      is_consolation: false,
      game_label: "Championship",
      placement: 1,
      week_pending,
      winner_team_id: null,
      team_a: {
        team_id: 2,
        team_name: "Maverick 2026",
        owner_id: 2,
        owner_name: "Maverick",
        is_winner: false,
      },
      team_b: null,
    });
    bracketResponse = {
      ...BRACKET,
      source: "official",
      is_provisional: true,
      playoff_bracket: {
        size: 2,
        bye_teams: [],
        rounds: [{ round_num: 1, round_label: "Finals", bye_teams: [], games: [seeded(null)] }],
      },
      consolation_bracket: {
        size: 2,
        bye_teams: [],
        rounds: [{ round_num: 1, round_label: "Finals", bye_teams: [], games: [seeded(77, true)] }],
      },
    };
    renderPage();
    expect(await screen.findByText(/may change until the playoffs are decided/i)).toBeInTheDocument();
    expect(screen.getByText("Official bracket.")).toBeInTheDocument();
    // one footnote only: the derived-bracket caveat is not repeated under an official bracket (D8)
    expect(screen.queryByText(BRACKET.caveat)).toBeNull();
    expect(screen.getAllByText("TBD")).toHaveLength(2);
    expect(screen.getByText("Awaiting final")).toBeInTheDocument();
    // an unplayed official game has no matchup to open; a played (pending) one does
    const hrefs = screen.getAllByRole("link").map((a) => a.getAttribute("href"));
    expect(hrefs).toContain("/matchups/77");
    expect(hrefs).not.toContain("/matchups/null");
  });

  it("prefixes the BFF seed on bracket and bye names, and only when there is one", async () => {
    const team = (team_id: number, name: string, seed: number | null) => ({
      team_id,
      team_name: name,
      owner_id: team_id,
      owner_name: `Owner ${team_id}`,
      is_winner: false,
      seed,
    });
    const game = (a: ReturnType<typeof team>, b: ReturnType<typeof team>) => ({
      matchup_id: null,
      is_playoff: true,
      is_consolation: false,
      game_label: null,
      placement: null,
      week_pending: false,
      winner_team_id: null,
      team_a: a,
      team_b: b,
    });
    const bye = { team_id: 9, team_name: "Bye Team", owner_id: 9, owner_name: "Owner 9", seed: 1 };
    bracketResponse = {
      ...BRACKET,
      source: "official",
      is_provisional: true,
      playoff_bracket: {
        size: 3,
        bye_teams: [bye],
        rounds: [
          {
            round_num: 1,
            round_label: "First Round",
            bye_teams: [bye],
            games: [game(team(2, "Second", 2), team(3, "Third", 3))],
          },
        ],
      },
      consolation_bracket: {
        size: 2,
        bye_teams: [],
        rounds: [
          {
            round_num: 1,
            round_label: "Finals",
            bye_teams: [],
            games: [game(team(4, "Unseeded A", null), team(5, "Unseeded B", null))],
          },
        ],
      },
    };
    renderPage();
    expect(await screen.findByText("(2) Second")).toBeInTheDocument();
    expect(screen.getByText("(3) Third")).toBeInTheDocument();
    expect(screen.getAllByText("(1) Bye Team").length).toBeGreaterThan(0);
    expect(screen.getByText("Unseeded A")).toBeInTheDocument();
    expect(screen.queryByText(/\(\d\) Unseeded/)).toBeNull();
  });
});
