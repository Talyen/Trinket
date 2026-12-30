# Ad creative testing

Standing procedure for running and ranking paid video tests. The
[marketing plan](../Plans/LaunchMarketing.md#ad-rules) owns the live round, budgets
and spending approval, and [Attribution](../../Attribution/README.md) owns Apple
reporting. Read results with the [marketing reports](../../Scripts/README.md#marketing-reports).

## Top-five review

1. Keep up to five proven edits and up to five finalists under review. Start with
   fewer if needed. Keep a separate queue of new challengers. Archive
   losing files and IDs for reporting. Never recycle them unchanged.
   Obtain owner approval for each script before recording new narration
   or capturing gameplay. Include the exact lines and visible payoff.
2. Run parallel, fixed-end short video tests with one ad per lifetime
   budget. Start at the lowest accepted amount of at least $10 per test.
   Use the platform minimum when higher.
   Aim for $10 to $25. Record actual limits and any minimum change.
   Count controls in the total. Never auto-recharge or assume unused caps
   are fresh credit. Reconcile the batch limit before funding any repeat.
   After duplication, verify each file, store destination, disclosure, audio,
   CTA and end date. Disable budget sharing, spending outside selected
   placements and automatic media edits. Check published IDs and lifetime
   limits against the plan by export or readback before counting delivery.
3. Run `python3 Scripts/creative_trials.py FILE.csv` on one round.
   Get the CSV header with `python3 Scripts/creative_trials.py --header`.
   Keep a row per platform and placement ID,
   a common control creative per matched cohort and one settings description
   per row. Record cumulative spend and counts once, leave missing data blank.
   Use USD for cap, minimum and spend. Enter the creative name of the
   reference edit in every control cell, including its own. Give settings
   variants distinct names and count their parent once in the final five.
   Use held for starts reaching the milestone, clicks for destination clicks
   and first for attributed first downloads. Compare spend per click and
   spend per first download alongside the script's rankings.
   Match audience, app destination, dates, placement, objective and age.
   Put the milestone and comparison name in cohort. Avoid competing duplicate groups.
4. Rank by matched Apple first downloads per dollar whenever they exist.
   Until then, screen by retained views per start at the same milestone within a
   network. Watch time compares openings and never justifies a renewal alone.
   Compare click and install goals separately. Before renewing click ads,
   check App referrer / Product page in `Attribution/measurement.py`. Use Video Insights to locate drop-offs and clicks. Check destination CTR with
   `--metric clicks`, CPC, then `--metric downloads` for mature, directly
   matched first downloads only. Use `mature=yes` after lag. Never divide
   pooled store counts among ads or combine Apple copies with network claims.
   Purchases and proceeds guide larger decisions after enough time.
5. Default evidence floors are 300 starts, 500 impressions or 20 matched
   clicks with five mature downloads. These are adjustable screening choices.
   Rank within each cohort by the lower end of a Wilson interval, which
   discounts small samples. For downloads the score estimates downloads
   per dollar. Treat these as screening estimates. Missing or sparse results
   stay on hold without new money. Review close calls against the control.
   Favor replicated results and credible lower acquisition costs. Choose
   up to five unique edits overall using within-network ranks and evidence.
   Do not pool incompatible rates. Pause non-winners, including old controls.
6. Give each retained winner one fresh minimum run on networks where it
   performed well. No automatic increases. Log cap, end, IDs and actual
   results. Fill challenger slots by changing one part of a winner, such as
   hero, companion, item, Homestead node, boss, timing or song entrance.
   Show the real consequence. Preserve the game's soundtrack and disclosures.
7. Keep a settings backlog. Compare one toggle on identical footage with
   matched delivery. Start with CTA enhancement, a manual display card,
   Spark identity and placement. Test automation over a long enough window.
   Adopt replicated gains on compatible tests, record exceptions and retest
   if downloads worsen. Never infer a setting win from mixed audiences.
   Check Trends for ideas that work with real game footage. Preview Auto-fix
   for specific defects and recheck the result. Test Smart Creative combinations,
   fatigue detection and refresh separately from individual edits. Require
   asset-level reporting before crediting a particular cut.
   Use separate Apple tags when available and prefer native store sheets.
8. Check the destination, device, dates, budget and saved state before
   enabling. For every copy and new ad, match the selected files and audio
   to the approved masters. On TikTok enable CTA enhancement where offered.
   Leave all other enhancements off, including generated ad cards and
   Music refresh. Disable Related media on Meta. Check for added music,
   translation, dubbing, quality changes and crops. Inspect both sound and
   picture. Document any uncertainty about what viewers actually received.
   Preview every placement for covered gameplay, labels and CTA. Reopen
   after submission and record saved settings separately from actual delivery.
   Label every clip as made with AI. After replacing a TikTok asset, select
   that file in the disclosure dialog and verify the preview label again.

At the end of each round, record the date, source, reporting window,
parent edit, hypothesis, outcome, decision and next change in the private
log. Check delayed results again before the next funding decision. Carry
incumbents forward for comparison. Repeat with new challengers in parallel,
scaling to dozens of small tests as budget and audience allow. Keep a
single top five across platforms. A platform rank alone never earns funding.
Count each repeat and challenger against the authorized total. Keep fixed
end dates, never use open-ended daily budgets and seek approval above $25
per test or beyond the funded batch.
