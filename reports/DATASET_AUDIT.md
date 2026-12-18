# SWAN-SF dataset audit

All seven original archives matched the published Dataverse MD5 and passed gzip CRC verification.
The five benchmark archives contain **331,185 windows**, **19,871,100 observation rows**
and **3,205 HARP identifiers** from 2010-05-01 00:00:00 to 2018-08-17 05:36:00 UTC.
Each window supplied 60 records spaced 12 minutes apart and 51 fields plus its timestamp.
The 6,234 major-flare labels count windows. HARP and event identifiers are archived metadata.

| partition | windows | raw_rows | regions | positive | major_rate | negative_to_positive | first | last |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 73492 | 4409520 | 700 | 1254 | 0.01706 | 57.61 | 2010-05-01 00:00:00 | 2012-03-13 06:12:00 |
| 2 | 88557 | 5313420 | 885 | 1401 | 0.01582 | 62.21 | 2012-03-02 23:36:00 | 2013-10-28 15:36:00 |
| 3 | 42510 | 2550600 | 390 | 1424 | 0.0335 | 28.85 | 2013-10-17 22:48:00 | 2014-06-14 12:12:00 |
| 4 | 51261 | 3075660 | 472 | 1165 | 0.02273 | 43 | 2014-06-02 19:24:00 | 2015-03-18 15:12:00 |
| 5 | 75365 | 4521900 | 758 | 990 | 0.01314 | 75.13 | 2015-03-07 10:00:00 | 2018-08-17 05:36:00 |

## Original classes

| partition | class_FQ | class_C | class_B | class_M | class_X |
| --- | --- | --- | --- | --- | --- |
| 1 | 60130 | 6416 | 5692 | 1089 | 165 |
| 2 | 73368 | 8810 | 4978 | 1329 | 72 |
| 3 | 34762 | 5639 | 685 | 1288 | 136 |
| 4 | 43294 | 5956 | 846 | 1012 | 153 |
| 5 | 62688 | 5763 | 5924 | 971 | 19 |

## Archive structure and storage

| archive | members | compressed_bytes | uncompressed_bytes | raw_rows | md5 |
| --- | --- | --- | --- | --- | --- |
| partition1_instances.tar.gz | 73495 | 1273859189 | 3136405337 | 4409520 | b54602205c0a0d997501043ad8364e4f |
| partition2_instances.tar.gz | 88560 | 1512325420 | 3733938869 | 5313420 | 6122eaa088c2ae75551c6f12efa3d081 |
| partition3_instances.tar.gz | 42513 | 736247805 | 1809884605 | 2550600 | 4b291532dc5d17b327807957c314f03f |
| partition4_instances.tar.gz | 51264 | 885390803 | 2177659583 | 3075660 | f0cee52b3e5346eaaa5a2fc6bc05bd64 |
| partition5_instances.tar.gz | 75368 | 1301114492 | 3198262120 | 4521900 | 425e58374798e4c34cc99375c0d2bc27 |
| SWAN.tar.gz | 4098 | 735206766 | 1872602777 | 2879658 | 379da8ba2920a82c81d1c4d3293fc709 |
| addenda.tar.gz | 9 | 34042374 | 182936050 | 14401 | 82c4ab7d6593cb34dfb4d9c216767eae |

Benchmark members follow **partitionN/FL or NF/label_arHARPNUM_sSTART_eLAST.csv**.
The stream never materializes member paths, including timestamp colons and verification suffixes.
SWAN contains 4,098 region-level series arranged by the original partition, with 2,879,658 measurement rows.
Addenda contains the integrated GOES catalog of 14,401 events, base NOAA/SSW/Hinode lists, NOAA patch trajectories,
X-ray flux, unmatched events and two distance-justification spreadsheets. Supplementary inventory row counts cover
the integrated catalog and the SWAN series. The catalog is linked only for outcome validation and replay.

The staged feature and trace Parquet files total 1.56 GiB. The benchmark text payload is
13.09 GiB and a dense 64-bit
52-column row matrix would take approximately 7.70 GiB before object and parser overhead.
The pipeline streams batches and records SHA-256 digests and schemas in the inventory and metadata.

## Overlap

There were 0 duplicate timestamps within windows, 0
duplicate HARP/start windows and 17,813,710 repeated HARP/timestamp occurrences across
windows. The latter repeats are expected when windows share measurements. No HARP identifier was shared across
the supplied partitions. Adjacent calendar spans still overlapped.

| earlier | later | shared_harps | prior_observation_windows_crossing_later_start | prior_observation_dates_at_or_after_later_start | prior_forecast_windows_crossing_later_start | prior_forecast_windows_crossing_later_forecast |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 2 | 0 | 675 | 591 | 865 | 764 |
| 2 | 3 | 0 | 768 | 764 | 768 | 768 |
| 3 | 4 | 0 | 846 | 816 | 1019 | 934 |
| 4 | 5 | 0 | 524 | 516 | 529 | 528 |

| partition | role | original | after_quality | temporal_exclusions | retained |
| --- | --- | --- | --- | --- | --- |
| 1 | discovery | 73492 | 73492 | 865 | 72627 |
| 2 | fit_inner | 88557 | 88557 | 768 | 87789 |
| 3 | validation_inner | 42510 | 42510 | 1019 | 41491 |
| 4 | validation | 51261 | 51261 | 529 | 50732 |
| 5 | test | 75365 | 75365 | 0 | 75365 |

The retained splits passed all observation-span, prediction-horizon and HARP grouping checks.
Per-column counts and member-level supplement inventories are in [results/tables](../results/tables).
