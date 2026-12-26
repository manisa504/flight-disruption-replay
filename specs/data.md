# Data: Disruption Replay

## BTS Reporting Carrier On Time Performance
Source: https://www.transtats.bts.gov/Tables.asp?QO_VQ=EFD

Real domestic flights since 1987, with scheduled and actual times, cancellations, taxi times and delay causes. One year holds about seven million flights.

Terms and limits: Federal data. Confirm in the table profile that tail number is present for the chosen months.

SHA 256 of the downloaded file: to be recorded at Gate 0.

## Iowa Environmental Mesonet METAR archive
Source: https://mesonet.agron.iastate.edu/request/download.phtml

Hourly airport weather observations for the replayed days.

Terms and limits: Credit the source.

SHA 256 of the downloaded file: to be recorded at Gate 0.

## FAA aircraft registry
Source: https://www.faa.gov/licenses_certificates/aircraft_certification/aircraft_registry/releasable_aircraft_download

Matches a tail number to an aircraft model so that swaps stay within the same type.

Terms and limits: Drop owner names and addresses at ingest.

SHA 256 of the downloaded file: to be recorded at Gate 0.

## Main limit
BTS shows the aircraft that flew. It does not show the airline's original plan or its reasons. It also has no crew or passenger data. The project can compare delay minutes with the recorded day. It cannot claim to beat the airline's controllers.

Put downloads in data/raw. Git ignores that folder.
