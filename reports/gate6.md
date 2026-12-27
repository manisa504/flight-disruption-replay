# Gate 6 report: Google Cloud deployment

Date: 2026-12-26. Every check is in reports/gate6.json. The app ran on Google Cloud for about 15 minutes and was then deleted.

**One check failed and was not fixed: the owner could sign in, but Google then refused access to the app.** The other 18 checks passed. Manisha chose to skip the login and move to the public demo.

## What ran
A web app on Cloud Run read the flights from BigQuery, replayed a storm day, and let a person approve swaps. It called no language model. Terraform created 33 resources and later destroyed the same 33.

## Checks that passed
1. The delay totals of all 10 replay days equal the published results.
2. BigQuery held 2,418,202 flights, the same number as the local database.
3. A visitor without a login got Google's login page and nothing else.
4. BigQuery refused a query above the 50 MB cost cap, and refused a query without a date.
5. The app's account was refused when it tried to delete rows.
6. The live weather outlook answered.
7. The checks used 30 queries and 210 MB. Google gives 1 TB a month free. The actual bill was not visible yet when this report was written.

## What failed
1. **Signed in access.** Identity Aware Proxy uses a login that Google manages, and that login admits only accounts inside the project's organization. The owner's Gmail account is outside it. The fix is an external consent screen, which must be set up by hand in the console. It was not done, so no signed in visit is proven.
2. **The first two builds.** The build command did not name a region, and Google refused it. The script now names the region.
3. **The local container test.** DuckDB hung under Intel emulation on the Mac. The image is now built and tested by Cloud Build on an Intel machine.

## Changes from the plan
Firestore and Secret Manager were removed with Manisha's approval. The app stores no approvals and holds no key.

## Teardown
"infra/cloud.sh down" destroyed all resources. A separate look found no Cloud Run service or job, image repository, bucket, dataset or service account of this project, and the app's address returns "not found". The $25 budget alert stays. The Google services that were turned on stay on, and they cost nothing without resources.
