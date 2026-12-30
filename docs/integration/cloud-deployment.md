# ArenaX cloud deployment

One Render Docker web service serves Vite's production assets and FastAPI on the same HTTPS origin. The backend uses Oracle FreeSQL over TCPS and MongoDB Atlas over verified TLS. Local development continues to use `.env`, Vite's proxy and local MongoDB. Cloud variables are supplied only at runtime.

## 1. Atlas migration from Ashar's PC

Pause local ArenaX writes and keep the Atlas database empty. In Atlas, select the ArenaX project, open **Database & Network Access → Database Users**, and check that `arenax_app` has only `readWrite` on `arenax_dev`. The account used to log into the Atlas dashboard is separate from the database user used to copy records. Choose **Clusters → Connect → Drivers** and copy the SRV connection string for each database user. Substitute each URI-encoded password privately.

From the repository root, if `.env.atlas` has not already been created:

~~~powershell
Copy-Item deployment/atlas.env.example .env.atlas
git check-ignore .env.atlas
notepad .env.atlas
~~~

Put the administrator or migration database-user URI in `ATLAS_MIGRATION_URI`. Put the restricted `arenax_app` URI in `ATLAS_RUNTIME_URI`. Keep both values out of screenshots, shell history and chat. Leave the existing `.env` in place.

~~~powershell
.venv\Scripts\python.exe -m database.migration.atlas migrate
.venv\Scripts\python.exe -m database.migration.atlas verify
~~~

The migration accepts the designated localhost source and checks the approved Oracle snapshot before the copy. It refuses an existing destination collection and never drops or overwrites a collection or document. It copies the five collections with their BSON IDs and types, JSON Schema options and ordered index keys. Afterward the restricted login re-reads all 447 BSON documents and metadata, and checks 56 tournament snapshots, 229 registration snapshots and all three Oracle comparisons. The private `evidence/atlas-*.json` records counts and the verified version. If a copy is interrupted, keep the partial state, run verification and review the failing collection before any cleanup. A verified existing target needs only the `verify` command.

[Atlas database users](https://www.mongodb.com/docs/atlas/security-add-mongodb-users/) · [Atlas IP access list](https://www.mongodb.com/docs/atlas/security/ip-access-list/)

## 2. Create the Render service

1. Sign in to the [Render Dashboard](https://dashboard.render.com/). Select **New + → Web Service**. Under **Git Provider**, select **GitHub**. If prompted, select **Configure Account** and grant Render access to **asharr-1shera23z/ArenaX**. Select that repository and **Connect**. Git provider linking supports redeploys after approved merges.
2. For an initial review deploy before the deployment PR is merged, set **Branch** to `feature/cloud-deployment` and **Auto-Deploy** to **Off**. If the PR has already been approved and merged, select `main`. Use **Docker**, **Free** and a Render region near the Atlas cluster. Use the repository root. In **Advanced** set **Dockerfile Path** to `./Dockerfile`, **Docker Build Context Directory** to `.`, and **Health Check Path** to `/healthz`. Leave the Docker Command blank.
3. In **Environment Variables → Add Environment Variable**, enter the server-side settings below. Use the private configuration files only to read the values. Paste each value directly into Render. Enter unquoted values. Leave `PORT` to Render.

| Key | Private source or value |
| --- | --- |
| `ARENAX_ENV` | `production` |
| `MONGODB_DATABASE` | `arenax_dev` |
| `MONGODB_URI` | The `ATLAS_RUNTIME_URI` value for `arenax_app` |
| `ORACLE_USER`, `ORACLE_PASSWORD`, `ORACLE_DSN` | The actual values from the existing private `.env`. Keep the TCPS descriptor and server identity checking. |
| `ARENAX_SNAPSHOT_VERSION` | The `version` field from the successful private Atlas verification record |

4. Select **Deploy Web Service**. Open the service page and click **Connect → Outbound**. Copy every IPv4 CIDR range listed for this service. In Atlas, select **Database & Network Access → IP Access List → Add IP Address**, enter each Render CIDR separately, add a comment such as `ArenaX Render web service`, and confirm. Keep your local IP entry for authorized development. Use only the listed ranges.
5. Once Atlas entries show **Active**, open Render **Events** and the current **Logs**. If the service needs a redeploy, select **Manual Deploy → Deploy latest commit**. Check the build and startup for Vite, non-root Python startup and readiness. **The build can finish before the DB allowlist is ready.** Validate both database connections through the API after the service goes live.
6. After the PR is approved, in **Settings → Build & Deploy**, select branch `main` and set **Auto-Deploy** to **After CI Checks Pass** when the image check is configured as required, or **On Commit** when approved merges themselves are the release gate. Keep only one service. The root `render.yaml` documents the intended main-branch Blueprint settings and is an alternative to manual setup.

[Render web service setup](https://render.com/docs/web-services) · [Docker settings](https://render.com/docs/docker) · [Outbound IPs](https://render.com/docs/outbound-ip-addresses) · [Automatic deploys](https://render.com/docs/deploys)

## 3. Verify before sharing the URL

Copy the actual HTTPS origin from the Render service page. The production health check requires both databases to be reachable. It also checks that Oracle negotiated TCPS and Atlas authenticated as the expected restricted user. The liveness endpoint is process-only.

~~~powershell
.venv\Scripts\python.exe -m deployment.smoke https://YOUR-SERVICE.onrender.com
.venv\Scripts\python.exe -m deployment.smoke https://YOUR-SERVICE.onrender.com --auth
~~~

The authenticated check prompts for an existing ordinary player and a demo admin. Enter the ArenaX application credentials locally. If approved demo accounts are unavailable, follow the [backend provisioning guide](../../backend/README.md) to create separate identities in the existing Oracle schema. This is a persistent addition and should happen after preservation of the baseline has been verified. Verify theme switching, reload in light mode, tournament navigation, client-route refresh and both Query Center sources in a browser. Capture the URL, commit and sanitized test outcomes privately.

Public signup is closed in the hosted profile and stays open for local development. Hosted documentation endpoints are disabled. Public navigation and synthetic tournament data remain visible. Writes still require authenticated scopes and resource checks. Login uses Argon2 with limited hashing concurrency. Opaque bearer sessions are in memory, expire after one hour and are revoked on logout. Keep one worker. Free Render may sleep after 15 minutes and restarts require signing in again. Do not put long-lived operational data in its ephemeral filesystem.

[Render Free plan](https://render.com/docs/free) · [Oracle FreeSQL external connections](https://www.oracle.com/database/technologies/oracle-free-sql/) · [Render outbound limits](https://render.com/docs/outbound-connections)

## 4. Updates and rollback

- Review code in a feature PR and let the Docker image check finish. Merge approved changes into `main`; inspect the corresponding Render deploy and repeat the smoke checks.
- Admin synchronization verifies a new version in Atlas. A new verified digest is reported as pending publication until the approved `ARENAX_SNAPSHOT_VERSION` is entered in Render. The active version is rechecked live after restarts. A stale or drifted version is labeled explicitly.
- On regressions, select **Rollbacks** in the service deploy history and roll back to a previously healthy build. Review environment values separately, including the published snapshot digest. Keep the database contents and local configuration in place. If needed pause auto-deploy, revert via a PR and restore the approved deployment policy after verification.
- For localhost, follow the [web runbook](../../frontend/README.md). For automated league scheduling, binary evidence transfer and academic test prerequisites, retain the [pending tracker](../../PROJECT_PROGRESS.md).

[Render rollback procedure](https://render.com/docs/rollbacks)
