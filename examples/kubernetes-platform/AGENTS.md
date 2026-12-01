# AGENTS.md

Platform configuration: Helm charts and Kustomize overlays deployed by Argo CD from this repository.

## Layout
- `charts/<app>/` Helm charts; `envs/<dev|staging|prod>/` Kustomize overlays; `policies/` Kyverno policies

## Commands (read-only checks)
- Render a chart: `helm template charts/<app> -f envs/dev/<app>-values.yaml`
- Lint: `helm lint charts/<app>`
- Validate manifests: `kubeconform -strict -summary <rendered.yaml>`
- Render an overlay: `kubectl kustomize envs/staging`

## Rules
- Never run `kubectl apply`, `kubectl delete`, `helm install/upgrade` or anything that changes a cluster. Argo CD applies merged changes.
- Every container sets resource requests and limits, liveness/readiness probes, a non-root `securityContext`, and a pinned image tag (no `latest`).
- Production changes go through `envs/prod/` only, in a separate PR from dev/staging.
- Secrets are referenced from External Secrets; never commit Secret manifests with data.
- Show the rendered diff (`helm template` before and after) in your summary.
