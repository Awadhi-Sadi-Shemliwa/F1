# Power BI dashboard

**Data:** `f1_cost_cap_dashboard.xlsx` (sheets: Races and TeamGaps), written from the notebook outputs. **Theme:** `pencil_on_paper_theme.json` (View → Themes → Browse for themes), matching the charts and the video.

## Build (Power BI Desktop or app.powerbi.com → Create → Excel)

1. Get data → Excel workbook → `f1_cost_cap_dashboard.xlsx` → tick every sheet → Load.
2. Apply the theme. Page size 16:9, background #F6F3EC.
3. Visuals:
   * Clustered column: Races[year] on x, average Races[median_gap] on y, legend Races[era]; filter disrupted = FALSE
   * Line: Races[year] on x, average Races[contenders] on y
   * Matrix: TeamGaps[constructorId] rows, TeamGaps[year] columns, average gap_pct (conditional formatting, lower = darker)
   * Slicers: Races[circuitId], Races[era]
   * Cards: average median_gap for each era
4. Title text box: the project's one-line result from the README. Save as `dashboard.pbix` in this folder.
