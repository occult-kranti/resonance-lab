# Round 3 · Station and projection audit

[Eleven station entries](../data/stations.json) describe the type of archived product acquired. Coverage denotes its date range and may include omissions. Marker colors show selection. The visual carries no information about live reception, local lightning, station reliability or simultaneous activity.

## Position and instrumentation

- The [Ukrainian National Antarctic Scientific Center](https://uac.gov.ua/en/vernadsky-station-en/) locates Akademik Vernadsky at 65°15′ S, 64°16′ W. This supersedes the inconsistent northern latitude in [Zenodo 5919944](https://zenodo.org/records/5919944) and differs by one minute of longitude. The deposit supplies SOUSY coordinates and identifies NS and EW magnetic components, UT chart starts and different spectrogram upper frequencies.
- The [NCK deposit](https://zenodo.org/records/13220677) documents location, ball antenna and complex demodulation. The [HRN peak series](https://zenodo.org/records/20330408) documents the 12-minute time selection. [Jagiellonian University](https://www.oa.uj.edu.pl/elf/index/stations1.htm) supplies the Hylaty position. Its [waveforms](https://www.oa.uj.edu.pl/elf/index/data1.htm) come from two receivers at one site.
- [Tomsk methods](https://sos70.ru/?page_id=43) describe the typical antenna. [The Granada archive](https://zenodo.org/records/6348930) identifies sensor 0 as NS and 1 as EW. Both map locations are approximate regional references. Neither should be used for propagation-distance calculations.
- [Williams et al. (2021), pp. 3–4](https://nora.nerc.ac.uk/id/eprint/529580/1/2020JD033526.pdf) gives coordinates for ALB, BOU, ESK, HRN, NCK and RI (RID in the paper). ALB and BOU belong to HeartMath. Common processing can couple these stations. The paper describes manual exclusions and NS and EW induction coils.

## Material discrepancies

The [Zenodo 4276361 description](https://zenodo.org/records/4276361) mentions 12-minute profiles, yet the paper specifies 10 minutes and the deposited ALB, BOU, ESK and HRN files each contain 144 UT labels from 0.000 to 23.833 h. BOU and ESK have NS files only despite the description listing both axes. NCK and RI supply 24 hourly means per month in arbitrary units.

The paper reports technical unavailability at HRN from September 2015 through March 2016. In HRN_HNS, 7 × 144 = 1,008 of 6,912 monthly profile cells are missing, precisely in those months. HRN_HEW has 6,912 finite values including those months. A site-wide outage and exact start or end instants remain unverified. Count monthly profile cells separately from station-hours. The later daily HRN maximum series has different processing and temporal support.

## Map interpretation

Run `node scripts/audit-stations.mjs`. At 430 × 320 CSS pixels, the default Europe-centered projection shows nine front-hemisphere locations. VER and BOU are behind Earth. HRN and SOU project only 2.23 pixels apart. HYL and NCK are 10.17 pixels apart. Both pairs have intersecting halos. Keep their true coordinates and expose all stations through a separate text selector. Never infer geographic distance from projected spacing near the limb. Independent station comparisons need UTC overlap, compatible channels and a common estimand.
