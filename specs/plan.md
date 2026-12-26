# Technical plan: Disruption Replay on Google Cloud

## Services
Cloud Storage, Cloud Run services and jobs, BigQuery, Firestore, Secret Manager, Identity Aware Proxy, Artifact Registry, Cloud Logging, Terraform.

## Local work
Gates 0 to 5 run on a local computer and need no cloud project. Google Cloud is used for deployment only. The agent calls Gemini through the Gemini API with a key from .env, and the deployed app reads that key from Secret Manager. The Google Cloud gate loads the same tables into BigQuery with date partitions and a query cost cap.

## Weather outlook
The live outlook reads the Open-Meteo forecast API. It uses caching, a timeout and a clear failure state. The public Vercel demo shows a saved outlook with its date.

## Code layout
1. src/disruption_replay holds the Python package.
2. infra holds the Terraform code.
3. tests holds unit, contract and evaluation tests.
4. demo holds the public Vercel sandbox.
5. site holds the GitHub Pages story.
6. video holds the brief, script and narration code.

## Decisions to confirm before Gate 3
1. Record the cloud region and the model names that the account can use. Check them in the account, because names change.
2. Record a monthly budget limit chosen by Manisha.
3. Record the smallest service tier that passes the live checks.
4. Record why the chosen region was selected.

## Security
1. Services use managed identities or roles, not stored keys.
2. Each service has only the permissions that it needs.
3. Logs hold no secrets and no personal data.

## Teardown
One command removes every paid resource. Run it after the evidence and screenshots are saved, then check that nothing is left running.
