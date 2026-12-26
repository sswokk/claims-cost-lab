# Claims Cost Lab

**Inpatient care accounted for 7.26% of claims and 73.56% of net payments.** This analysis uses 347,589 synthetic Medicare claims to explore why claim counts and payments tell such different stories. The data comes from the 2009 portion of CMS Medicare DE-SynPUF Sample 1.

**[Open the live dashboard](https://sswokk.github.io/claims-cost-lab/)** · [SQL analyses](sql/) · [Database schema](sql/00_schema.sql) · [Power BI report](powerbi/) · [Data sources](#provenance-and-verification)

![Monthly payments and the inpatient share of claims and payments](assets/overview.png)

## Explore the dashboard

Open `docs/index.html` in a browser after downloading the project. The dashboard runs offline. No account or Python installation is needed to explore it.

1. Switch between **Payments** and **Claims** to compare inpatient and outpatient care. Select a month or an age group to narrow the comparison.
2. In **SQL practice**, run the first query. The in-browser table contains 96 grouped rows. Use `SUM(claim_count)` to count claims. The 12 full database queries include result previews.
3. In **Data checks**, compare the total after joining every diagnosis with the total after retaining one row per claim.

All amounts are net claim payments in US dollars. The data is synthetic. These examples cannot establish actual Medicare expenditure, costs of care or improper billing.

## Findings

| 2009 setting | Claims | Share of claims | Net payments | Share of payments | Mean per claim |
| --- | ---: | ---: | ---: | ---: | ---: |
| Inpatient | 25,231 | 7.26% | $244,810,270 | 73.56% | $9,702.76 |
| Outpatient | 322,358 | 92.74% | $87,972,330 | 26.44% | $272.90 |
| Combined | 347,589 | 100% | $332,782,600 | 100% | $957.40 |

The mean inpatient payment was 35.6 times the outpatient average. This explains how a small proportion of claims accounts for most of the payments. The two groups can differ in case mix and services, so this comparison alone says nothing about efficiency.

**February to March.** Net payments rose by $2,780,720, or 10.32%. Claim volume rose from 27,985 to 30,725 and the average payment rose from $962.81 to $967.45. Holding the February mean constant, volume explains $2,638,104.51 of the change. Repricing March's volume at the March mean explains the other $142,615.49. Use unrounded means in the calculation. The decomposition describes the arithmetic and does not identify causes.

**Double-counting.** Attaching every diagnosis to its claim and adding the repeated payments yields $2,323,115,870. The first-diagnosis view preserves the correct $332,782,600 across 347,589 claims. Query 12 deliberately shows the incorrect join alongside both controls.

## Reproduce the analysis

The repository includes a working dashboard, the aggregate results and Power BI project. To rebuild all five tables and run the 12 analyses on the underlying synthetic records, use Python 3.12. Run the following from the repository root in a virtual environment.

```sh
python -m pip install pandas==2.2.3
python prepare.py
python build.py
python -W default -m unittest discover -s tests -v
```

The preparation step downloads three public CMS archives once and verifies their checksums. To reuse existing downloads, pass `--raw path_to_folder` to `prepare.py`. The local extract, full claim-level payment screen and database are excluded from version control. The dashboard includes only short previews of the screen with abbreviated synthetic claim IDs.

The SQLite build runs offline after preparation. It reconciles claim counts and payments, writes 12 CSVs and regenerates `docs/index.html` and the Power BI definitions. Use `python build.py --refresh` to rerun the analyses against an existing database. Keep separate copies of any hand-edited reports before refreshing.

To practise on the detailed tables, run `python -m sqlite3 work/claims.db` from this folder with Python 3.12. Start with the following query. The same SELECT works in MySQL Workbench after the optional MySQL import.

```sql
SELECT care_type,
       COUNT(*) AS claim_count,
       SUM(paid_cents) / 100.0 AS net_usd,
       ROUND(AVG(paid_cents) / 100.0, 2) AS mean_usd
FROM claims
GROUP BY care_type
ORDER BY net_usd DESC;
```

### Optional MySQL 8 route

Use an empty local database named `claims_lab`. A user needs table, index, view, insert and read privileges in that database. If you can create a fresh database, run `CREATE DATABASE claims_lab;` in MySQL Workbench. If you already have a dedicated empty database, use its name in the environment variable below. Do not point the loader at a production database.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:MYSQL_DATABASE = "claims_lab"
.\.venv\Scripts\python.exe build.py --mysql
```

The script prompts for the username and password. It also accepts MYSQL_HOST, MYSQL_PORT and MYSQL_USER. It writes the 12 exports to `work/mysql_results/`. Add `--refresh` after `--mysql` to run only the queries. The analytical SQL files are identical on both engines. The MySQL view uses SQL SECURITY INVOKER.

In MySQL Workbench, select the loaded schema and open any SQL file numbered 01 through 12. The schema file is used by the loader. Running it manually a second time creates table conflicts.

### Power BI

Open `powerbi/Claims.pbip` using Power BI Desktop on Windows. Keep its sibling folders beside it. Choose **Refresh** to populate the model if needed. The included report has four measures displayed as cards, two slicers, two charts and a table. A portable Power Query expression embeds all 96 aggregate rows from query 11. Individual claim records stay outside the Power BI model.

See [the Power BI guide](powerbi/README.md) for the model, expected numbers and an alternative import method. The report definitions were checked against Microsoft's JSON schemas. Power BI Desktop rendering was not available in the build environment.

## Schema and data decisions

| Table | One row represents | Key | Rows |
| --- | --- | --- | ---: |
| beneficiaries | An annual synthetic beneficiary | member_id | 114,538 |
| providers | An observed provider identifier | provider_id | 6,482 |
| claims | An included inpatient or outpatient claim | claim_id | 347,589 |
| diagnoses | An observed ICD-9 code, retained as text | dx_code | 10,933 |
| claim_diagnoses | A diagnosis position on an included claim | claim_id, slot | 1,066,988 |

Each member and each provider can link to many claims. A claim can have multiple diagnoses and a diagnosis can appear on many claims. The bridge records their positions. `claim_facts` is a view with a single record per claim and its first listed diagnosis.

- **Period.** Claims enter by CLM_FROM_DT, the start date. Among 66,773 inpatient rows, 68 have no start date and 41,474 start outside 2009. Among 790,790 outpatient rows, 11,253 have no start date and 457,179 start outside 2009. No attempt was made to impute those dates.
- **Join keys.** DESYNPUF_ID connects the roster to claims. All included claims link to a roster record. CLM_ID was unique across these two filtered files and every included SEGMENT was 1. Verify this for other samples before adopting the same key.
- **Amounts.** CLM_PMT_AMT is converted to integer cents before summing. The analysis retains 12,968 zero payments and 1,071 negative amounts. The records alone do not establish the reason for a negative payment.
- **Age bands.** Calendar year minus birth year gives age reached during 2009. Exact age on the service date may differ. The extract omits dates of birth. IDs and ICD codes remain strings to preserve leading zeroes.
- **Attribution.** Use position 1 only for spending by diagnosis. Put the 20 claims missing the first code in Unknown. The full bridge remains available for other questions.
- **Non-use.** 40,492 beneficiaries have no included inpatient or outpatient claim. This excludes other files such as prescription drugs or carrier claims.
- **Payment review.** Query 7 flags 15,732 payments. It compares positive payments within the same first diagnosis and setting, requires 30 positive claims, and selects amounts strictly above three times their group mean. The threshold is a chosen heuristic. It has no labelled fraud outcome and does not establish wrongdoing.
- **Duplicate check.** No two distinct claims match the full signature in query 10. Alternative signatures can produce other results. No claims were dropped by this check.

## SQL practice map

| Query | Question | Key technique |
| --- | --- | --- |
| 01 | What was paid each month? | GROUP BY and AVG |
| 02 | Which ten providers received the largest totals? | ROW_NUMBER and tie ordering |
| 03 | How does volume compare with payment share? | SUM OVER and ratios |
| 04 | How many members have repeated claims? | HAVING and CASE |
| 05 | What explains changes between months? | LAG and NULLIF |
| 06 | Which first diagnoses account for most payments? | DENSE_RANK |
| 07 | Which payments warrant further review? | PARTITION BY |
| 08 | How do payments accumulate during the year? | Explicit window frame |
| 09 | Which age groups have members without included claims? | LEFT JOIN and distinct keys |
| 10 | Do different IDs describe identical billing details? | Multi-column grouping |
| 11 | What can be safely summed in a dashboard? | Additive measures and dimensions |
| 12 | Did the join change total payments? | UNION ALL and reconciliation |

## Data preparation

[prepare.py](prepare.py) selects the 2009 beneficiary summary and 2008–2010 inpatient and outpatient archives from Sample 1. It reads selected fields in chunks, filters claims by start year and validates keys. The [manifest](data/manifest.json) records source URLs, archive and CSV digests, exclusions and totals. The Python scripts generate the SQLite database on the local computer.

## Provenance and verification

- [CMS Medicare DE-SynPUF overview](https://www.cms.gov/data-research/statistics-trends-and-reports/medicare-claims-synthetic-public-use-files/cms-2008-2010-data-entrepreneurs-synthetic-public-use-file-de-synpuf), [Sample 1 downloads](https://www.cms.gov/data-research/statistics-trends-and-reports/medicare-claims-synthetic-public-use-files/cms-2008-2010-data-entrepreneurs-synthetic-public-use-file-de-synpuf/de10-sample-1), [CMS user guide](https://www.cms.gov/Research-Statistics-Data-and-Systems/Downloadable-Public-Use-Files/SynPUFs/Downloads/SynPUF_DUG.pdf). These public synthetic files were filtered, reshaped and aggregated for this analysis.
- [sql.js 1.13.0](https://github.com/sql-js/sql.js) provides the browser's local SQLite engine. Its license and author credits are included in `vendor/`.
- The SQLite test suite checks source integrity, foreign keys, payment reconciliation, query results and the structure of the Power BI report.
