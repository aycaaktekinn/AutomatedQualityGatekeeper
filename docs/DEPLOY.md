# Deployment

The application is one Docker image. Every push to `main` that passes all quality gates
publishes it to GitHub Container Registry:

```
ghcr.io/aycaaktekinn/automatedqualitygatekeeper:latest     # newest green build
ghcr.io/aycaaktekinn/automatedqualitygatekeeper:<commit>   # every build, for rollback
```

## Pipeline (`.github/workflows/ci.yml`, job `release`)

1. A pull request is merged into `main`.
2. Gate G2 runs: lint, McCabe <= 10, Bandit, audits, 129 backend tests with coverage >= 85%,
   dogfooding, Playwright on Chromium, Firefox and WebKit, gitleaks.
3. Gate G4 runs only if G2 is green:
   - the image is built and started hardened (non-root, read-only, no Linux capabilities);
   - health check `/api/health` and a check that the container user is not root;
   - **Trivy** image scan, fails on any fixable CRITICAL vulnerability;
   - **OWASP ZAP** baseline scan against the running app, fails on FAIL-level alerts; report uploaded as artifact `zap-report`.
4. The image is pushed with two tags: `latest` and the short commit id.
5. If the secret `DEPLOY_HOOK_URL` is set, the hosting platform's deploy hook is called.

## One-time setup (repository owner)

1. After the first green run on `main`, open **GitHub → your profile → Packages →
   automatedqualitygatekeeper → Package settings** and set visibility to **Public**,
   so any server can pull the image without a password.
2. Choose a host (decision D10). It needs: Docker, outbound HTTPS to github.com,
   a persistent volume for `/data` (SQLite), at least 1 GB of memory.
3. On the host, create a service from the image `ghcr.io/aycaaktekinn/automatedqualitygatekeeper:latest`,
   port **8000**, with a persistent disk mounted at **/data**.
4. If the host offers a deploy hook URL, store it as repository secret
   **Settings → Secrets and variables → Actions → New secret → `DEPLOY_HOOK_URL`**.
   From then on every green `main` build redeploys automatically.

## Run the published image on any machine

```bash
docker run -d --name qg -p 8000:8000 \
  --read-only --cap-drop ALL --security-opt no-new-privileges:true \
  --tmpfs /work --tmpfs /tmp -v qgdata:/data \
  ghcr.io/aycaaktekinn/automatedqualitygatekeeper:latest
# open http://127.0.0.1:8000
```

## Rollback

Every build is kept under its commit tag. To go back, point the service at an earlier tag:

```bash
docker pull ghcr.io/aycaaktekinn/automatedqualitygatekeeper:<previous-commit>
docker rm -f qg
docker run -d --name qg ... ghcr.io/aycaaktekinn/automatedqualitygatekeeper:<previous-commit>
```

## Smoke test after a deploy

```bash
curl -fsS https://<deployed-host>/api/health          # {"status":"ok",...}
cd frontend && E2E_BASE_URL=https://<deployed-host> npx playwright test e2e/analysis.spec.ts
```
