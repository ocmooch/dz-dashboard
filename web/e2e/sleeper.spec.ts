import { expect, test } from "@playwright/test";

import { settle } from "./helpers";

// Sleeper-era journeys (D3) on the mixed-era fixture: weeks 1-8 of 2026 are final, week 9 is
// unfinished. The unfinished week is unscored: pairings only, "Awaiting final", never a score.

test("home → this week's matchup → box score", async ({ page }) => {
  await page.goto("/");
  await settle(page);
  const thisWeek = page.locator(".dz-card", { has: page.getByRole("heading", { name: "This week" }) });
  await expect(thisWeek).toBeVisible();
  await expect(thisWeek.getByText(/through week 8 · week 9 awaiting final/)).toBeVisible();
  await expect(thisWeek.getByText("Week 8 results")).toBeVisible();
  await expect(thisWeek.getByText("Awaiting final").first()).toBeVisible();

  // Pending pairings show no live score.
  await expect(thisWeek.getByLabel("No score yet").first()).toBeVisible();

  // A finalized result deep-links to its box score.
  await thisWeek.getByTestId("this-week-results").locator('a[href^="/matchups/"]').first().click();
  await expect(page).toHaveURL(/\/matchups\/\d+$/);
  await expect(page.getByRole("heading", { name: "Box Score" })).toBeVisible();
  await expect(page.getByText(/2026 · week 8/)).toBeVisible();
});

test("an unfinished week's box score is a gap, not live points", async ({ page }) => {
  await page.goto("/");
  await settle(page);
  const thisWeek = page.locator(".dz-card", { has: page.getByRole("heading", { name: "This week" }) });
  await thisWeek.getByTestId("this-week-pending").locator('a[href^="/matchups/"]').first().click();
  await expect(page.getByText(/This week isn.t final yet/)).toBeVisible();
});

test("standings and matchups mark the unfinished week", async ({ page }) => {
  await page.goto("/standings");
  await settle(page);
  await expect(page.getByText(/Standings through week 8 · week 9 awaiting final/)).toBeVisible();
  // M3: seeds, the playoff line and the quiet early-phase note (no badges: nobody is decided).
  await expect(page.getByRole("columnheader", { name: "Seed" })).toBeVisible();
  await expect(page.getByTestId("playoff-line")).toBeVisible();
  await expect(page.getByText("Playoff scenarios open as the race takes shape.")).toBeVisible();
  await expect(page.getByText(/Week 9 is awaiting final; the race counts it as still to play/)).toBeVisible();

  await page.goto("/matchups?week=9");
  await settle(page);
  await expect(page.getByText(/Week 9 isn.t final yet/)).toBeVisible();
  await expect(page.getByText("Awaiting final").first()).toBeVisible();
});

test("playoffs show the official bracket's current seeds; standings show potential points", async ({
  page,
}) => {
  await page.goto("/playoffs");
  await expect(page.getByRole("heading", { name: "Playoffs" })).toBeVisible();
  await expect(page.getByText("Official bracket, as recorded by Sleeper.")).toBeVisible();
  await expect(page.getByText(/may change until the playoffs are decided/)).toBeVisible();
  await expect(page.getByText("Championship Bracket")).toBeVisible();
  await expect(page.getByText("TBD").first()).toBeVisible();
  // M3: the pre-generated bracket carries the standings seeds (4v5, 6v3; byes 1 and 2).
  await expect(page.getByText(/^\(1\) /).first()).toBeVisible();
  await expect(page.getByText(/^\(6\) /).first()).toBeVisible();

  await page.goto("/standings");
  await expect(page.getByRole("columnheader", { name: "Potential" })).toBeVisible();
  await expect(page.getByText(/Weeks 1–8: an injured-reserve player may sit on the bench/)).toBeVisible();
});

test("a 2026 trade shows every asset; the FAAB market shows bid wars", async ({ page }) => {
  // Team 17 = the mixed fixture's pick + FAAB trade sender (deterministic fixture build).
  await page.goto("/teams/17");
  await page.getByRole("button", { name: /^Week 1\b/ }).click(); // the trade is in week 1
  await expect(page.getByText(/Got .*\$7 FAAB · gave .*2027 R2 pick/)).toBeVisible();
  await expect(page.getByText("Lost bids")).toBeVisible();

  await page.goto("/stats");
  await page.getByRole("tab", { name: "FAAB market" }).click();
  await expect(page.getByText("Bid wars")).toBeVisible();
  await expect(page.getByText(/won by \$\d+/).first()).toBeVisible();

  await page.goto("/draft");
  await expect(page.getByText("2027 R2")).toBeVisible();
});

// D7: the Player detail status timeline reads the weekly Sleeper snapshot as of each kickoff; this
// player's only capture is before week 7, so weeks 8-9 are past the 7-day cutoff (a gap).
test("player status timeline shows the snapshot and the stale-capture gap", async ({ page }) => {
  await page.goto("/players");
  await settle(page);
  await page.getByLabel("Search players by name").fill("Davante Adams");
  await page
    .getByRole("link", { name: /Davante Adams/ })
    .first()
    .click();
  await expect(page).toHaveURL(/\/players\/\d+$/);
  const status = page.locator(".dz-card", { has: page.getByRole("heading", { name: "Status" }) });
  await expect(status.getByText("Sleeper snapshot").first()).toBeVisible();
  const wk7 = status.locator("tr", { has: page.getByText("wk7", { exact: true }) });
  await expect(wk7.getByText("IR", { exact: true })).toBeVisible();
  const wk9 = status.locator("tr", { has: page.getByText("wk9", { exact: true }) });
  await expect(wk9.getByText("No status capture within 7 days of kickoff")).toBeVisible();
  await expect(wk9.getByText("Injury report not loaded for this week yet")).toBeVisible();
});
