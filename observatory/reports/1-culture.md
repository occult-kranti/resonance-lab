# Round 1 · Calendar source assessment

On 2026-12-13 UTC, before inspecting station outcomes, I filed [the exposure definitions](../docs/calendar-protocol.md) and coordinated the numeric families with statistics. Space physics will compute astronomical phases, planetary geometry and environmental drivers. My independent lunar check will use different ephemeris software, with unrounded instants compared across UTC boundaries.

| Material accessed | Finding and decision |
|---|---|
| [dateutil Easter](https://dateutil.readthedocs.io/en/stable/easter.html), [UK government holidays](https://www.gov.uk/bank-holidays.json) | Both HTTP 200. Computus supports Orthodox converted and Western methods. UK Good Friday anchors offer a modern spot check. |
| [Hebcal 2024](https://www.hebcal.com/holidays/2024), [API guide](https://www.hebcal.com/home/195/jewish-calendar-rest-api), [convertdate](https://pypi.org/pypi/convertdate/json) | 200. Compute Hebrew daytime dates locally and check against sunset listings. |
| [HijriDate](https://hijridate.readthedocs.io/en/stable/) | 200. Saudi Umm al-Qura conversion spans August 1924 to November 2077. This cannot establish actual local moon sightings. |
| [Hong Kong Observatory](https://www.hko.gov.hk/en/gts/time/conversion.htm) | 200. Gregorian–lunar year tables for independent checks. |
| [Hindu tables](https://raw.githubusercontent.com/vacanza/holidays/dev/holidays/calendars/hindu.py), [Buddhist tables](https://raw.githubusercontent.com/vacanza/holidays/dev/holidays/calendars/buddhist.py), [Nepal](https://raw.githubusercontent.com/vacanza/holidays/dev/holidays/countries/nepal.py) | 200. Secondary compiled tables expose individual holidays and some references. Preserve estimated status, pin release and check actual coverage. |
| [Swiss Ephemeris](https://www.astro.com/swisseph/swephprg.htm), [Python package](https://pypi.org/pypi/pyswisseph/json) | 200. Geocentric phase checks and explicit Lahiri mode available for offline calculation. Keep ephemeris dependencies separate from browser assets. |
| [Drik Panchang 2024](https://www.drikpanchang.com/calendars/indian/indiancalendar.html?year=2024), [UN Vesak](https://www.un.org/en/observances/vesak-day) | Both HTTP 403. No direct validation from these pages. |

Only metadata and calendar reference pages were inspected here. No copyrighted pages are bundled. Verify software releases, sample dates, duplicate handling and edge years before using computed labels. Exclude labels without adequate calendar sources, especially conjectural ritual dates.
