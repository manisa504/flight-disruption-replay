# Data: Disruption Replay

The download code is src/disruption_replay/download.py. The SHA 256 of every file is in reports/checksums.json and reports/checksums_winter_outlook.json. The files for the outlook and the winter study are downloaded by outlook_data.py and winter.py. Downloads go in data/raw, which git ignores.

## BTS Reporting Carrier On Time Performance
Source: https://www.transtats.bts.gov/Tables.asp?QO_VQ=EFD

Real domestic flights with scheduled and actual times, cancellations, taxi times and delay causes. The swap test uses June to September 2026. The weather outlook uses January 2024 to September 2026. The winter study uses November to February of five winters.

Terms and limits: Federal data. Only domestic flights of reporting carriers appear, so an aircraft that flies abroad or without passengers can seem to jump between airports.

## Iowa Environmental Mesonet observed weather (METAR)
Source: https://mesonet.agron.iastate.edu/request/download.phtml

Hourly and special weather reports for the hub airports. They define storm days and normal days.

Terms and limits: Credit the source. The service sometimes times out, so the download code retries.

## Iowa Environmental Mesonet past airport forecasts (TAF)
Source: https://mesonet.agron.iastate.edu/request/taf.php

Every airport forecast with its issue time, including amendments. The replay uses these.

Terms and limits: Credit the source.

## Open-Meteo
Live source: https://api.open-meteo.com/v1/forecast

Past forecasts: https://previous-runs-api.open-meteo.com/v1/forecast

The live outlook uses this source. The past forecasts were made about 24 hours before each hour, so the outlook is trained and scored on day ahead forecasts.

Terms and limits: The free service is for non commercial use, with fewer than 10,000 calls a day. The data has a CC BY 4.0 license and needs a visible credit.

## FAA aircraft registry
Source: https://www.faa.gov/licenses_certificates/aircraft_certification/aircraft_registry/releasable_aircraft_download

Matches a tail number to an aircraft model so that swaps stay within the same type.

Terms and limits: The ingest code never stores owner names or addresses. The registry shows one model name and does not show seat count or cabin layout.

## Airport time zones
Source: the airportsdata Python package. PBI is missing there and is added in code.

## Main limit
BTS shows the aircraft that flew. It does not show the airline's original plan or its reasons. It also has no crew or passenger data. The project can compare delay minutes with the recorded day. It cannot claim to beat the airline's controllers.
