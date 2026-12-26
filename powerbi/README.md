# Power BI Desktop guide

The editable entry point is **Claims.pbip**. Open it from the extracted folder and keep Claims.Report and Claims.SemanticModel beside it. Use a current version of Microsoft Power BI Desktop on Windows. If your version requires a preview setting for Power BI projects or the enhanced report format, enable it under File → Options and settings → Options → Preview features and restart Desktop.

1. Open the PBIP file and choose **Refresh**. This loads 96 aggregate rows from the embedded Power Query expression. No database credential or absolute file path is required.
2. Leave both slicers clear. Confirm 347,589 claims, net payments of $332,782,600 and a mean of $957.40 before visual rounding.
3. Select **Inpatient**. The same measures should give 25,231 claims and $244,810,270. Select age groups and check that the charts change.
4. Clear the slicers before presenting. You can use **Save As** to create your own PBIX from Desktop.

## How the report works

Query 11 produces exactly one row per month × care setting × age band. The table contains aggregate rows, so COUNTROWS would return 96 at full scope. Claim count is the sum of the stored counts. The measure for mean payment divides the selected net payments by the selected claim count.

The report uses a portable snapshot. Changing the underlying database does not trigger an automatic refresh. Regenerate query 11 and run `python make_powerbi.py` to embed the updated SQLite export. For a custom MySQL result, replace `results/11_age_mix.csv` with your corresponding export before regenerating. Make a copy of the project before editing report layouts manually.

## Alternative import in a blank report

If Desktop cannot read the project format, create a blank report. Choose **Transform data → New Source → Blank Query**, open **Advanced Editor** and paste the contents of Aggregate.pq. Rename the query **Claims**, apply the changes and add each definition from Measures.dax separately using **New measure**.

| Visual | Fields |
| --- | --- |
| Cards | Net payments, Claim count, Mean payment, Zero or negative share |
| Slicers | Setting, Age band |
| Stacked column chart | Month on the X axis, Net payments on the Y axis, Setting as legend |
| Clustered bar chart | Age band, Claim count, Setting as legend |
| Table | Setting, Claim count, Net payments, Mean payment, Zero payments, Negative payments |

Store currency and percentage formats on the measures. Sort Month in ascending order. The YYYY-MM format makes text order chronological.

## Verification scope

The 16 PBIP, PBIR, PBISM and report definition files that declare JSON schemas passed validation against the corresponding public Microsoft schemas. Model fields, six measure definitions, the embedded aggregate input and the nine visual references were checked structurally. Desktop visual rendering and DAX execution still need a Windows Desktop run.

[Microsoft Power BI projects](https://learn.microsoft.com/en-us/power-bi/developer/projects/projects-overview) · [Report format](https://learn.microsoft.com/en-us/power-bi/developer/projects/projects-report) · [Semantic model format](https://learn.microsoft.com/en-us/power-bi/developer/projects/projects-dataset)
