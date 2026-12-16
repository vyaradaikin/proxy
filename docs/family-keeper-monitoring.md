# Family Keeper monitoring using monitoring01

This is an opt-in extension of the **existing** Prometheus, Alertmanager,
Blackbox Exporter and Telegram stack. It does **not** create a second
monitoring server, deploy Grafana, modify Xray/WireGuard, or automatically
publish any new endpoint. The dedicated playbook runs only on the inventory
group `monitoring`.

## Prerequisites

1. Ensure monitoring01 is listed in the ignored
   `ansible/inventory/hosts.yml` under `monitoring`, and already runs the
   repository's monitoring stack.
2. Ensure monitoring01 can resolve and reach the **public HTTPS** Family
   Keeper health endpoint. DNS alone is not enough: TLS ingress on littleone
   must be configured first. The endpoint must be publicly reachable without
   authentication and must not return private data.
3. Maintain TLS, ingress, host firewall and credentials separately. Nothing in
   this change enables external exposure. Keep the application itself private
   until household isolation and authentication are verified.

Example ignored inventory:

```yaml
all:
  children:
    monitoring:
      hosts:
        monitoring01:
          ansible_host: 192.0.2.20 # replace with real address
```

Add to **ignored** `ansible/group_vars/all/local.yml`:

```yaml
monitoring_server_hosts: monitoring
monitoring_server_enabled: true
monitoring_blackbox_http_targets:
  - name: family-keeper-health
    application: family-keeper
    address: https://familykeeper.weirdexperiments.de/api/health
```

Do not copy example IPs into live configuration.

Run from repository root:

```bash
make check-family-keeper-monitoring
make plan-family-keeper-monitoring
make apply-family-keeper-monitoring
```

The playbook never applies roles to `ru`, `non_ru`, or application hosts.

## Metrics and alerts

- `probe_success{job="blackbox_http",application="family-keeper"}`:
  endpoint availability, from **monitoring01**.
- `probe_duration_seconds{job="blackbox_http",application="family-keeper"}`:
  probe duration (not in-app request latency).
- `ApplicationHttpProbeFailed` after two minutes of failures.
- `ApplicationHttpSlow` after ten minutes above three seconds.

Notifications use the existing Alertmanager routing and Telegram relay.
HTTP health probes validate a 200 response over TLS, but do **not** inspect
the JSON response. A monitoring-only HTTP probe cannot prove PostgreSQL
data persistence, authentication, backup freshness or container health.

## Next steps

- Node metrics: install exporter on littleone with private network access
  restricted to monitoring01. Never expose port 9100 to the Internet.
- Container/API/DB metrics: deploy dedicated exporters and scrape targets
  after network and access policies are designed.
- Backup monitoring: export backup timestamps / integrity check results into
  a dedicated secure textfile collector once automated backups exist.
- TLS ingress: configure and test separately (Family Keeper TASK-18).
