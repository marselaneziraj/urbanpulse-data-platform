# Data and evaluation notes

## Provenance

[NYC Open Data](https://data.cityofnewyork.us/d/erm2-nwe9) publishes 311 service requests. The [JSON endpoint](https://data.cityofnewyork.us/resource/erm2-nwe9.json) was queried by creation day from April 4 through May 29, 2025, inclusive. The archive contains the nine fields below, sorted by day and key. Each daily response fit in a single page. The reusable collector also supports pagination.

SHA-256 for the supplied data/nyc311.csv.gz archive

```text
db0951a23b9981bb58a96d1067a8d1c7039f20e8b8317c5490214a203e7b4d92
```

| Source | Warehouse | Interpretation |
| --- | --- | --- |
| unique_key | id | Text primary key. First accepted row wins. |
| created_date | created_at | Local creation time, required |
| closed_date | closed_at | Nullable administrative closure timestamp |
| agency | agency | Agency code |
| complaint_type | problem | Problem label as reported by the API |
| borough | borough | Title case, with Unspecified for blanks |
| latitude, longitude | lat, lon | Rounded to two decimals before storage |
| status | status | Status at retrieval |
| Derived | hours | Nonnegative elapsed clock hours for timed Closed records |

The warehouse contains no street addresses or descriptions. The coordinate grid is an approximate plot, with one point for each occupied 0.01-degree cell. It has no street or boundary layer. Activity reflects access to 311 and willingness to report. Several reports may refer to one underlying issue.

## Reconciliation

All 520,771 input keys were accepted, with no duplicate keys. The map omits 9,142 rows with missing or out-of-range coordinates. Invalid closure dates on 138 rows were cleared. These checks can overlap. The time statistics use 511,709 valid Closed records, including closures recorded after the creation window. The uncapped arithmetic mean is sensitive to long cases. Agency closure does not confirm a successful repair.

Loads use transactions and batches of 5,000. An empty or inconsistent import rolls back. Reporting runs after the database commit and requires 28 or more consecutive calendar days. A later reporting error can leave the prior dashboard alongside a newer database. Rerun the build with a valid window to reconcile them. Use a single writer. ID deduplication and model inputs use memory proportional to window size. This is a bounded batch pipeline.

## Closure experiment

1. Use borough and problem only. Status and closure date are used to construct labels and never as predictors. The category list includes all observed labels, with zero training weight for unseen groups.
2. Define the target as hours to a valid closure, capped at 168 hours. Assign 168 when no valid closure exists. This treats malformed records as unresolved, which can bias estimates upward.
3. Train on April 4 to May 8. Allow May 9–15 for label maturity. Evaluate cases created May 16–22 with May 23–29 reserved for follow-up. Later source edits and reopened cases cannot be reconstructed from a single snapshot.
4. One-hot encode the two categorical features. Collapse identical feature vectors to their mean log(1 + hours) and count. Fit a weighted regression tree with depth at most 18 and a minimum leaf weight of 0.2%. Return the median of the original capped hours within each leaf to reduce absolute error. The interactive lookup uses this same fitted tree and suppresses combinations with fewer than 30 training cases.
5. Compare against the global training median using mean absolute error over all test rows. The sample size displayed in the interface is for the selected combination. A leaf may pool several combinations.

## Demand experiment

For each of the seven weekdays, average the last four corresponding weekdays and round to an integer. For short input windows use the available complete weeks. Withhold the last seven days for scoring against a previous-week baseline, then use all recorded days for the forward projection. Each borough and the citywide series are computed separately, so rounded totals can differ slightly. A missing day in a single borough is treated as zero when citywide data exists.

For longer-term planning, evaluate across multiple rolling windows and account for holidays, weather, agency policy changes and reporting delays.
