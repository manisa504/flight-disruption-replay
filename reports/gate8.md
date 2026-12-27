# Gate 8 report: project story

Date: 2026-12-27. The checks are in reports/gate8.json. **The page is built and tested on a local computer. The gate condition is not met yet, because the page is not published.** Publishing needs a public GitHub repository and Manisha's approval.

## What the page does
It opens with flight 2102 on July 10, 2026, which left 133 minutes late because its aircraft was still flying in from Boston. The main result and its limits follow in one block. Then come both films, the method, the comparison, three diagrams, three design decisions with their cost, what did not work, and the sources.

## Checks
1. Tests compare the table, the story's flight times and the key figures with the result files and reports.
2. A real browser opened the page at 1280 and 360 pixels wide. There was no error and no sideways scroll, the captions loaded, and one button stopped all moving pictures.
3. Four of the five outside links answered. The Iowa Environmental Mesonet did not answer from this computer today. It must be checked again before publishing.

## What was corrected
The system diagram showed services that never ran on Google Cloud: an agent service, an optimizer service, Firestore and Secret Manager. It now shows what ran on the local computer and what ran on Google Cloud. The delivery diagram had the same kind of error and is also corrected.

## Limits
1. The page has no link to the repository, because the repository is not public.
2. It was not tested in Safari or Firefox, or with a screen reader.
