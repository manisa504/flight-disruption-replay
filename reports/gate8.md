# Gate 8 report: project story

Date: 2026-12-27. The checks are in reports/gate8.json. **The page is live at https://manisa504.github.io/flight-disruption-replay/. The gate condition is met:** it opens in a fresh browser without a login, and every link opened, one of them only on a second attempt.

## What the page does
It opens with flight 2102 on July 10, 2026, which left 133 minutes late because its aircraft was still flying in from Boston. The main result and its limits follow in one block. Then come the film, the method, the comparison, three diagrams, three design decisions with their cost, what did not work, and the sources.

## Checks
1. Tests compare the table, the story's flight times and the key figures with the result files and reports.
2. A real browser opened the page at 1280 and 360 pixels wide. There was no error and no sideways scroll, the captions loaded, and one button stopped all moving pictures.
3. All six outside links opened. The Iowa Environmental Mesonet refused some attempts from this network and answered others. The repository link returned "not found" for a short time after the repository was created, and then opened.
4. The same checks passed on the public address, and the public film file is identical to the local one.
5. Before the first push, every file in the git history was searched for keys, account numbers and private addresses. None were found.

## What was corrected
The system diagram showed services that never ran on Google Cloud: an agent service, an optimizer service, Firestore and Secret Manager. It now shows what ran on the local computer and what ran on Google Cloud. The delivery diagram had the same kind of error and is also corrected.

## Change after the first release
The page now opens with the business problem, measured in reports/business_case.json, and then tells the story of flight 2102. It shows ten diagrams in place of three. They were redrawn with official Google Cloud icons, and architecture/build_diagrams.py writes them. The README has the same order and the same diagrams.

## Limits
1. It was not tested in Safari or Firefox, or with a screen reader.
