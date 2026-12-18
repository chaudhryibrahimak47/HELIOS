# Data dictionary

The benchmark CSV-format members use tabs. Source units follow the SHARP convention where applicable. Some recalculated parameters are stored in source scaling without a unit tag. The replay preserves source values. [SWAN-SF parameter tables](https://pmc.ncbi.nlm.nih.gov/articles/PMC7351763/) · [SHARP data product](https://doi.org/10.1007/s11207-014-0529-3)

| column | dtype | role | unit | definition | predictor_source |
| --- | --- | --- | --- | --- | --- |
| Timestamp | timestamp[s] | Position/time | Source representation | Start of the 12-minute magnetic sample slot, in UTC | No |
| TOTUSJH | double | Magnetic | G²/m | Unsigned current helicity summed over the patch | Yes |
| TOTBSQ | double | Magnetic | Source representation | Magnetic energy term used to normalize Lorentz-force proxies | Yes |
| TOTPOT | double | Magnetic | erg/cm (area-integrated density proxy) | Area-integrated photospheric free magnetic energy proxy | Yes |
| TOTUSJZ | double | Magnetic | A | Unsigned vertical electric current | Yes |
| ABSNJZH | double | Magnetic | G²/m | Magnitude of net current helicity | Yes |
| SAVNCPP | double | Magnetic | A | Sum of absolute net currents by polarity | Yes |
| USFLUX | double | Magnetic | Mx | Total unsigned radial magnetic flux | Yes |
| TOTFZ | double | Magnetic | Source representation | Z component of the integrated Lorentz-force proxy | Yes |
| MEANPOT | double | Magnetic | erg/cm³ | Mean excess photospheric magnetic energy density | Yes |
| EPSZ | double | Magnetic | dimensionless | Normalized Z Lorentz-force term | Yes |
| MEANSHR | double | Magnetic | degrees | Mean observed-to-potential magnetic shear angle | Yes |
| SHRGT45 | double | Magnetic | % | Patch percentage with shear exceeding 45 degrees | Yes |
| MEANGAM | double | Magnetic | degrees | Mean inclination from radial | Yes |
| MEANGBT | double | Magnetic | G/Mm | Mean total-field gradient | Yes |
| MEANGBZ | double | Magnetic | G/Mm | Mean vertical-field gradient | Yes |
| MEANGBH | double | Magnetic | G/Mm | Mean horizontal-field gradient | Yes |
| MEANJZH | double | Magnetic | G²/m | Mean vertical current helicity | Yes |
| TOTFY | double | Magnetic | Source representation | Y component of the integrated Lorentz-force proxy | Yes |
| MEANJZD | double | Magnetic | mA/m² | Mean vertical current density | Yes |
| MEANALP | double | Magnetic | 1/Mm | Mean magnetic twist | Yes |
| TOTFX | double | Magnetic | Source representation | X component of the integrated Lorentz-force proxy | Yes |
| EPSY | double | Magnetic | dimensionless | Normalized Y Lorentz-force term | Yes |
| EPSX | double | Magnetic | dimensionless | Normalized X Lorentz-force term | Yes |
| R_VALUE | double | Magnetic | log10 flux proxy | Flux near strong-gradient polarity inversion lines | Yes |
| CRVAL1 | double | Position/time | degrees | Reference longitude of the remapped patch | No |
| CRLN_OBS | double | Position/time | degrees | Carrington longitude of the observer | No |
| CRLT_OBS | double | Position/time | degrees | Carrington latitude of the observer | No |
| CRVAL2 | double | Position/time | degrees | Reference latitude of the remapped patch | No |
| HC_ANGLE | double | Position/time | degrees | Heliocentric angle of the patch | No |
| SPEI | boolean text | Position/time | Source representation | Source disk-position eligibility flag | No |
| LAT_MIN | double | Position/time | degrees | Minimum patch latitude | No |
| LON_MIN | double | Position/time | degrees | Minimum patch longitude | No |
| LAT_MAX | double | Position/time | degrees | Maximum patch latitude | No |
| LON_MAX | double | Position/time | degrees | Maximum patch longitude | No |
| QUALITY | double | Quality or X-ray | Source representation | SHARP measurement quality bit mask | No |
| BFLARE | double | Flare history | Source representation | B-class flare count, NOAA-region-based association | No |
| BFLARE_LABEL | string | Flare history | Source representation | B-class annotation string, NOAA-region-based association | No |
| CFLARE | double | Flare history | Source representation | C-class flare count, NOAA-region-based association | No |
| CFLARE_LABEL | string | Flare history | Source representation | C-class annotation string, NOAA-region-based association | No |
| MFLARE | double | Flare history | Source representation | M-class flare count, NOAA-region-based association | No |
| MFLARE_LABEL | string | Flare history | Source representation | M-class annotation string, NOAA-region-based association | No |
| XFLARE | double | Flare history | Source representation | X-class flare count, NOAA-region-based association | No |
| XFLARE_LABEL | string | Flare history | Source representation | X-class annotation string, NOAA-region-based association | No |
| BFLARE_LOC | double | Flare history | Source representation | B-class flare count, position-based association | No |
| BFLARE_LABEL_LOC | string | Flare history | Source representation | B-class annotation string, position-based association | No |
| CFLARE_LOC | double | Flare history | Source representation | C-class flare count, position-based association | No |
| CFLARE_LABEL_LOC | string | Flare history | Source representation | C-class annotation string, position-based association | No |
| MFLARE_LOC | double | Flare history | Source representation | M-class flare count, position-based association | No |
| MFLARE_LABEL_LOC | string | Flare history | Source representation | M-class annotation string, position-based association | No |
| XFLARE_LOC | double | Flare history | Source representation | X-class flare count, position-based association | No |
| XFLARE_LABEL_LOC | string | Flare history | Source representation | X-class annotation string, position-based association | No |
| XR_MAX | double | Quality or X-ray | W/m² | Maximum full-Sun GOES X-ray flux in the interval | No |
| XR_QUAL | double | Quality or X-ray | Source representation | Valid one-minute X-ray samples in the interval | No |
| IS_TMFI | boolean text | Quality or X-ray | Source representation | Trusted magnetic-field information flag | No |
| HARP | integer | Benchmark identifier | ID | SHARP patch number parsed from the member name | No |
| target | integer | Window label | 0/1 | FL M/X versus supplied NF population | No |
| event_id | integer | Catalog key | ID | Strongest associated flare, where labeled | No |
| issue | datetime | Forecast boundary | UTC | Observation start plus 12 hours | No |
| AREA_ACR | absent | Magnetic | µhem | Strong-field area keyword outside these archives | No |
