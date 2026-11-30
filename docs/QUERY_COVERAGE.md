# Next-stage query acceptance

These are proposal-based acceptance contracts for the normalized collection.
The cases in [next_stage_cases.json](../tests/next_stage_cases.json) compare
answers with independent queries of the original FAOSTAT staging records, rather
than trusting the same application view twice. Live evidence and the remaining
output-scope limitation are described below; not every original prompt passed.

| Case | Required interpretation | Source-reference check |
| --- | --- | --- |
| Kenya maize yield, 2010-2022 | Inclusive annual range; normalize kg/ha once to t/ha | 13 observed years |
| Global wheat top 10, 2021 | Non-overlapping reporting areas; exclude geographic totals and composite China when using mainland/SAR reporting areas | 10 ranked records with exact values and t |
| Nigeria largest crop harvested-area share, 2021 | Individual products only; denominator is the sum of observed individual crop harvested areas | Crop, numerator, recorded denominator, percentage |
| Colombia green coffee yield since 2000 | Actual observed years through the snapshot endpoint | 25 years, 2000-2024 in the present snapshot |
| India/Brazil sugar cane yield, latest 15 years | End at latest common observed year and disclose that choice | 30 rows for 2010-2024; coverage separately per country |
| Global reporting-area hemisphere comparison, 2021 | Use the reviewed canonical registry, with Both and Unknown separate | Raw-source totals and observed reporting-area counts per group, using a frozen registry copy |
| India cattle stocks, 2020 | Individual Cattle product and exact source unit | 194939240 An; exclude Cattle and Buffaloes |
| Brazil maize production change, 2020-2021 | Signed percentage change relative to 2020 | Endpoints 103990935 t and 88272116 t |

`global_registry_hemisphere_2021` implements the hemisphere comparison using the
reviewed current reporting-area registry. Its reference joins raw
source observations to a frozen code/hemisphere list from
[`area_geography.csv`](../database/area_geography.csv), with the registry checksum
recorded in the case. This tests the new canonical reporting-area scope without
reusing the production view or dimension joins for the reference values. These
are groups of national reporting areas, not measurements of which side of the
equator each field occupies. The 2021 reference contains 170 areas with recorded
maize production: 131 Northern, 29 Southern and 10 Both. Missing observations
are not zero, and no national total is split or counted in two groups.

The historical `proposal_hemisphere_pilot_scope` reference remains in the JSON,
marked as superseded by the global case. The original six-column pilot view has
no hemisphere metadata, so a tool restricted to that selected view cannot
answer the old pilot question. The runner excludes it by default, prints the
reason and replacement, and records the exclusion separately from pass/fail
counts. An explicit `--case proposal_hemisphere_pilot_scope` still selects it for
historical investigation; an exclusion is never counted as a passing test.

Each active JSON case declares its required view. The live runner explicitly
selects that collection without changing the process environment. The default
suite contains eight active cases, including the original Nigeria prompt whose
strict output contract remains a known failure.

The Nigeria denominator measures recorded harvested crop area, not Nigeria's
physical land area. Multiple harvests can count repeated area. The source has
missing 2021 observations for Plantains and cooking bananas and Other fibre
crops. Those records are excluded from the observed denominator and must be
disclosed; missing does not mean zero. CPC codes prefixed with F identify the
aggregate product entries in this snapshot and are excluded from this reference.

The global reference uses the source's numeric geographic-group code range and
excludes composite China code 351. It retains mainland code 41 and the separately
reported Hong Kong, Macao and Taiwan areas. This is an explicit reporting-area
policy, not a sovereignty classification. Recheck the registry when replacing
the input snapshot; a code-range filter alone is not a universal country registry.

Element names are not unique measurement keys. For example, Stocks exists in
An, 1000 An and No, and Yield exists in kg/ha and No/An. Use source element codes
and units together. Do not combine different units merely because the displayed
measurement label matches.

## Actual live evidence and output limits

The first normalized-model batch passed six of eight active cases: Kenya yield,
Colombia coffee, India/Brazil sugar cane, cattle stocks, production change and
global hemisphere grouping. Global wheat initially failed result verification;
its later replay passed. Nigeria's broad prompt returned 49 correctly sorted
crop-share rows instead of the expected single winner. Its replay preserved the
correct unrounded numbers but still failed the one-row contract.

Independent review confirmed the Nigeria calculation: Cassava, fresh is first
with 9,979,330 ha out of 63,519,360 recorded ha, or 15.710690409978941%. The result
was verified against actual SQL evidence. Its generic final summary did not
explicitly identify the winner or give the requested caveats, so the original
automated failure is retained.

A separate, explicit output-scope prompt then passed from the team checkout's
own official engine: one exact result row, a named Cassava answer, and the
observed-only/missing-not-zero/not-physical-land caveats. The tested prompt was:

> In Nigeria in 2021, which individual crop had the largest share of the recorded
> harvested crop area? Return ONLY ONE data-table row for the largest crop, not
> the full crop ranking. Exclude aggregate crop groups. First calculate
> recorded_total_ha as the sum of all observed individual crop harvested areas,
> then select the largest crop. Return product, area_ha, recorded_total_ha,
> share_percent, year, and unit. Keep the calculated values unrounded. Include
> year=2021 and unit=ha in the returned row. Explain that the denominator uses
> observed harvested areas, missing values are not zero, and this is not a share
> of physical national land.

This is additional evidence for an explicit prompt, not a reclassification of
the original case. Less explicit questions can still return a full ranking or a
generic table summary; request the desired number of rows when that matters.

Satellite acceptance separately passed two of three initial cases (Kenya lookup
and an area comparison). The missing-year case initially failed and passed a
later no-data replay. These are split-run results, not a claim of a pristine
single-run 8/8 normalized suite or 3/3 satellite suite. Historical failures are
retained in ignored local evidence.

## Running the checks

The source references require authorized access to `faostat_s`. Keep this
separate from `CODEX_DB_DSN`, which must stay a restricted application reader.
Set `CODEX_DB_REFERENCE_DSN` privately in the shell or the ignored `.env`; do not
paste credentials into reports or commit them.

```sh
uv run python scripts/check_next_stage.py --reference-only
```

This executes read-only SQL and writes ignored evidence under `artifacts/`.
`reference_only` means the data reference ran; it is not an agent pass. Explicitly
opt into serial real-model comparison:

```sh
uv run python scripts/check_next_stage.py --live --case proposal_kenya_maize_yield
```

The runner reuses the existing evaluator's numeric, column, row and actual tool
trace checks. A reviewer must also inspect explanatory text for the declared
scope, missing records and relative-year choices; numeric equality alone does
not prove those statements are accurate. Windows end-to-end validation and real
satellite validation remain separate checks.
