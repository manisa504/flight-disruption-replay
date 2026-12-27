# Google Cloud setup

This folder deploys the research demo to one Google Cloud project. The app is not an operational aviation tool.

| Command | What it does |
|---|---|
| infra/cloud.sh plan | Shows what would be created. It creates nothing. |
| infra/cloud.sh up | Creates everything, after you type yes. |
| infra/cloud.sh check | Runs the live checks and saves reports/cloud_checks.json. |
| infra/cloud.sh down | Deletes everything, after you type yes, and lists what is left. |

## Before the first run
1. Create a monthly budget alert.
2. Put GOOGLE_CLOUD_PROJECT in .env.
3. Sign in with "gcloud auth login" and "gcloud auth application-default login". Only the signed in account may open the app.

## Limits
1. A budget alert sends an email. It does not stop spending. The app runs on one small machine at most and on none when nobody uses it. BigQuery refuses a query above 50 MB.
2. The setup turns on Google services in the project. The down command leaves those services turned on, because other work in the project may use them. They cost nothing without resources.
3. Terraform keeps its state in this folder. Git ignores it, because it names the project. Keep it until the down command has run.
4. Login may need one manual step. If Google asks for an OAuth consent screen, open the Cloud Run service in the console, choose Security, and follow the login setup there.
