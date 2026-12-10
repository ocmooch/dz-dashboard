import { fireEvent, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { renderWithProviders } from "@/test/render";

import { LeagueHistoryPage } from "./LeagueHistoryPage";
import { StoriesPage } from "./StoriesPage";

vi.mock("@/lib/api/client", () => ({ api: { GET: vi.fn() } }));
import { api } from "@/lib/api/client";
const mockGet = api.GET as unknown as ReturnType<typeof vi.fn>;

const envelope = (data: unknown) => ({ data: { data, meta: {} }, error: undefined });

const CHANGE_DEFAULTS = {
  changed_at: null,
  participants_joined: null,
  participants_left: null,
  description_gap: false,
};

const TIMELINE = {
  league: {
    league_id: "DZTEST",
    name: "Danger Zone Test League",
    platform: "nfl_com",
    start_year: 2015,
    current_year: 2017,
    season_count: 3,
  },
  seasons: [
    {
      season_id: 1,
      season_year: 2015,
      status: "completed",
      league_size: 4,
      regular_season_weeks: 2,
      playoff_weeks: 1,
      championship_week: 3,
      champion: { team_id: 1, team_name: "Dynasty Crew", owner_id: 4, owner_name: "Slider" },
      runner_up: null,
      last_place: null,
      is_scored: false,
      schedule_source: "scraped",
      scoring_provenance: "nfl_com_authoritative_total",
      verification_status: "known_source_gap",
      source: "team_totals_without_player_reconstruction",
      era_id: "era-1",
      changes: {
        league_size_changed: false,
        schedule_changed: false,
        scoring_availability_changed: false,
        details: [],
      },
    },
    {
      season_id: 2,
      season_year: 2016,
      status: "completed",
      league_size: 4,
      regular_season_weeks: 2,
      playoff_weeks: 1,
      championship_week: 3,
      champion: { team_id: 2, team_name: "Maverick 2016", owner_id: 1, owner_name: "Maverick" },
      runner_up: null,
      last_place: null,
      is_scored: true,
      schedule_source: "scraped",
      scoring_provenance: "nflverse_reconstructed",
      verification_status: "verification_pending",
      source: "computed_from_scored_player_rows",
      era_id: "era-2",
      changes: {
        league_size_changed: false,
        schedule_changed: false,
        scoring_availability_changed: true,
        details: [
          {
            ...CHANGE_DEFAULTS,
            category: "scoring_rules",
            title: "Scoring rule changed",
            summary: "Receptions",
            before: "1 point per 2 receptions",
            after: "1 point per reception",
            source: "derived_from_db",
            certainty: "verified",
          },
          {
            ...CHANGE_DEFAULTS,
            category: "scoring_rules",
            title: "Scoring rule added",
            summary: "D/ST blocked kicks",
            before: null,
            after: "2 points per blocked kick",
            source: "derived_from_db",
            certainty: "verified",
          },
        ],
      },
    },
  ],
};

const ERAS = {
  league: TIMELINE.league,
  eras: [
    {
      era_id: "era-1",
      label: "Half PPR · No flex · Standings-order waivers",
      defining_change: "Earliest recorded ruleset",
      start_year: 2015,
      end_year: 2015,
      season_years: [2015],
      ppr: "Half PPR",
      lineup: "No flex",
      waiver_system: "Standings-order waivers",
      league_size: 4,
      regular_season_weeks: 2,
      playoff_weeks: 1,
      scoring_provenance: "nfl_com_authoritative_total",
      verification_status: "known_source_gap",
      certainty: "scraped",
    },
    {
      era_id: "era-2",
      label: "Full PPR · WR/RB flex · FAAB budget",
      defining_change: "Full PPR scoring; FAAB budget",
      start_year: 2016,
      end_year: 2017,
      season_years: [2016, 2017],
      ppr: "Full PPR",
      lineup: "WR/RB flex",
      waiver_system: "FAAB budget",
      league_size: 4,
      regular_season_weeks: 2,
      playoff_weeks: 1,
      scoring_provenance: "nflverse_reconstructed",
      verification_status: "verification_pending",
      certainty: "scraped",
    },
  ],
  changes: [],
};

const STORIES = {
  stories: [
    {
      story_id: "biggest-blowout",
      title: "Biggest blowout",
      available: true,
      season_year: 2016,
      week: 1,
      matchup_id: 99,
      metric_label: "Margin",
      metric_value: 70,
      metric_unit: "points",
      primary_team: { team_id: 1, team_name: "Maverick 2016", owner_id: 1, owner_name: "Maverick" },
      secondary_team: { team_id: 2, team_name: "Iceman 2016", owner_id: 2, owner_name: "Iceman" },
      caveat: null,
    },
    {
      story_id: "team-name-hall",
      title: "Team-name hall of fame",
      available: true,
      metric_label: "Repeated names",
      metric_value: 1,
      metric_unit: "count",
      items: [{ team_name: "Dynasty Crew", seasons: 2 }],
      caveat: "Counts season-scoped team names, not durable manager identity.",
    },
  ],
};

beforeEach(() => {
  mockGet.mockReset();
  mockGet.mockImplementation((path: string) => {
    if (path === "/v1/league/timeline") return Promise.resolve(envelope(TIMELINE));
    if (path === "/v1/league/eras") return Promise.resolve(envelope(ERAS));
    if (path === "/v1/league/stories") return Promise.resolve(envelope(STORIES));
    return Promise.resolve(envelope({}));
  });
});

describe("LeagueHistoryPage", () => {
  it("renders the move to Sleeper as a Timeline boundary, even before 2026 has games", async () => {
    const moved = {
      season_year: 2026,
      platform_changed: true,
      details: [
        {
          category: "platform",
          title: "Moved to Sleeper",
          summary: "The league moved from NFL.com to Sleeper.",
          before: "NFL.com",
          after: "Sleeper",
          source: "seasons.platform",
          certainty: "verified",
          changed_at: null,
        },
      ],
    };
    mockGet.mockImplementation((path: string) => {
      if (path === "/v1/league/timeline") return Promise.resolve(envelope(TIMELINE));
      if (path === "/v1/league/eras")
        return Promise.resolve(envelope({ ...ERAS, changes: [...(ERAS.changes ?? []), moved] }));
      return Promise.resolve(envelope({}));
    });
    renderWithProviders(<LeagueHistoryPage />, ["/timeline"]);
    const boundary = await screen.findByTestId("platform-boundary");
    expect(boundary).toHaveTextContent("Moved to Sleeper — 2026");
    expect(boundary.querySelector(".dz-era-marker")).toHaveTextContent("Sleeper");
    expect(screen.getAllByTestId("platform-boundary")).toHaveLength(1);
  });

  it("labels an in-progress season's missing results, not as a raw reason (D8)", async () => {
    const live = {
      ...TIMELINE.seasons[0],
      season_id: 9,
      season_year: 2026,
      status: "in_progress",
      champion: null,
    };
    const done = { ...TIMELINE.seasons[0], season_id: 8, season_year: 2014, champion: null };
    mockGet.mockImplementation((path: string) => {
      if (path === "/v1/league/timeline")
        return Promise.resolve(envelope({ ...TIMELINE, seasons: [live, done, ...TIMELINE.seasons] }));
      if (path === "/v1/league/eras") return Promise.resolve(envelope(ERAS));
      return Promise.resolve(envelope({}));
    });
    renderWithProviders(<LeagueHistoryPage />, ["/timeline"]);
    expect(await screen.findByText(/Season in progress — final results come after/)).toBeInTheDocument();
    expect(screen.getByText("Final results weren't recorded for this season")).toBeInTheDocument();
    expect(screen.queryByText("champion_unavailable")).toBeNull();
  });

  it("renders seasons with champion and change detail", async () => {
    renderWithProviders(<LeagueHistoryPage />, ["/timeline"]);
    expect(await screen.findByText("League Timeline")).toBeInTheDocument();
    // The rich timeline change detail is intact (await the async timeline query).
    expect(await screen.findByText("Scoring rule changed")).toBeInTheDocument();
    // A scoring rule shows its name AND its measured values (H1): never one without the other.
    expect(screen.getByText("Receptions")).toBeInTheDocument();
    expect(screen.getByText("1 point per 2 receptions")).toBeInTheDocument();
    expect(screen.getByText("1 point per reception")).toBeInTheDocument();
    expect(screen.getByText("D/ST blocked kicks")).toBeInTheDocument();
    expect(screen.getByText("2 points per blocked kick")).toBeInTheDocument();
    expect(screen.getByText("Dynasty Crew")).toBeInTheDocument();
    expect(screen.getByText("Champion · Slider")).toBeInTheDocument();
  });

  it("renders tiers, the in-season marker, missing-context, and expandable members", async () => {
    const member = {
      ...CHANGE_DEFAULTS,
      category: "divisions",
      title: "Division assignment",
      human_label: "Division assignment",
      summary: "changed Alpha Squad's Division from '1' to '2'",
      before: "1",
      after: "2",
      source: "nfl_com_transaction_log",
      certainty: "source_limited",
      tier: "T3",
      phase: "off_season",
      missing_context: false,
      members: [],
      canonical_type: "division_assignment",
    };
    const tiered = {
      league: TIMELINE.league,
      seasons: [
        {
          ...TIMELINE.seasons[1],
          season_id: 9,
          season_year: 2018,
          changes: {
            league_size_changed: false,
            schedule_changed: false,
            scoring_availability_changed: false,
            details: [
              {
                ...CHANGE_DEFAULTS,
                category: "divisions",
                title: "Division realignment",
                human_label: "Division realignment",
                summary: "Division realignment — 1 team reassigned.",
                source: "nfl_com_transaction_log",
                certainty: "verified",
                tier: "T1",
                phase: "off_season",
                missing_context: false,
                members: [member],
                canonical_type: "division_assignment",
              },
              {
                ...CHANGE_DEFAULTS,
                category: "playoffs",
                title: "Playoff field",
                human_label: "Playoff field",
                summary: "Owner 20 finalized the playoff field on 2018-12-02.",
                source: "nfl_com_transaction_log",
                certainty: "source_limited",
                tier: "T2",
                phase: "in_season",
                missing_context: true,
                members: [],
                canonical_type: "playoff_teams",
              },
            ],
          },
        },
      ],
    };
    mockGet.mockImplementation((path: string) => {
      if (path === "/v1/league/timeline") return Promise.resolve(envelope(tiered));
      return Promise.resolve(envelope({}));
    });

    renderWithProviders(<LeagueHistoryPage />, ["/timeline"]);
    // Wait for the async timeline to render an event before asserting on it.
    expect(await screen.findByText("Division realignment")).toBeInTheDocument();
    // T1 "Major" badge (legend + the event) and in-season marker (legend + event).
    expect(screen.getAllByText("Major").length).toBeGreaterThan(0);
    expect(screen.getAllByText("in-season").length).toBeGreaterThan(0);
    // Missing-context affordance — never a fabricated value.
    expect(screen.getByText(/Context not recorded/)).toBeInTheDocument();
    // Members are collapsed until expanded.
    expect(screen.queryByText(/changed Alpha Squad/)).not.toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /Show 1/ }));
    expect(screen.getByText(/changed Alpha Squad/)).toBeInTheDocument();
  });
});

describe("playstyle eras strip", () => {
  it("renders eras defined by playstyle traits and the change that opens each", async () => {
    renderWithProviders(<LeagueHistoryPage />, ["/timeline"]);
    // Span label for a multi-season era.
    expect(await screen.findByText("2016–2017")).toBeInTheDocument();
    // The defining playstyle traits surface as chips (Full PPR appears once per era).
    expect(screen.getByText("WR/RB flex")).toBeInTheDocument();
    expect(screen.getByText("FAAB budget")).toBeInTheDocument();
    // The boundary's defining change is named, not invented.
    expect(screen.getByText(/Full PPR scoring; FAAB budget/)).toBeInTheDocument();
    expect(screen.getByText("Earliest recorded ruleset")).toBeInTheDocument();
  });
});

describe("StoriesPage", () => {
  it("renders story cards without frontend metric computation", async () => {
    renderWithProviders(<StoriesPage />, ["/stories"]);
    expect(await screen.findByText("Biggest blowout")).toBeInTheDocument();
    expect(screen.getByText("70.00")).toBeInTheDocument();
    // A count prints as a whole number, not "1.00".
    expect(screen.queryByText("1.00")).not.toBeInTheDocument();
    expect(screen.getByText("Dynasty Crew")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Box score" })).toHaveAttribute("href", "/matchups/99");
  });
});
