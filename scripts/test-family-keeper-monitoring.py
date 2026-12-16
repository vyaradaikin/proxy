#!/usr/bin/env python3
"""Offline render checks for opt-in HTTP monitoring config."""
from pathlib import Path

import yaml
from jinja2 import Environment, FileSystemLoader, StrictUndefined

ROOT = Path(__file__).resolve().parents[1]
TEMPLATES = ROOT / "ansible/roles/monitoring_server/templates"
environment = Environment(loader=FileSystemLoader(str(TEMPLATES)), undefined=StrictUndefined)
# Ansible provides a bool filter that vanilla Jinja does not.
environment.filters["bool"] = lambda value: str(value).lower() in ("true", "1", "yes", "on")
values = {
    "monitoring_prometheus_scrape_interval": "30s",
    "monitoring_prometheus_evaluation_interval": "30s",
    "monitoring_alertmanager_listen_address": "127.0.0.1",
    "monitoring_alertmanager_port": 19093,
    "monitoring_prometheus_rules_path": "/etc/prometheus/proxy-alerts.yml",
    "monitoring_prometheus_listen_address": "127.0.0.1",
    "monitoring_prometheus_port": 19090,
    "monitoring_include_self_node": True,
    "monitoring_self_node_target": {"address": "127.0.0.1:9100", "name": "monitoring"},
    "monitoring_node_targets": [],
    "monitoring_blackbox_tcp_targets": [],
    "monitoring_blackbox_icmp_targets": [],
    "monitoring_blackbox_listen_address": "127.0.0.1",
    "monitoring_blackbox_port": 19115,
    "monitoring_blackbox_http_targets": [
        {"name": "family-keeper-health", "application": "family-keeper",
         "address": "https://familykeeper.weirdexperiments.de/api/health"}
    ],
    "monitoring_dead_man_switch_enabled": True,
    "monitoring_dead_man_switch_repeat_interval": "30s",
    "monitoring_alert_cpu_load_per_core": 0.9,
    "monitoring_alert_memory_available_ratio": 0.1,
    "monitoring_alert_disk_free_ratio": 0.1,
    "monitoring_alert_wg_handshake_age_seconds": 180,
    "monitoring_alert_speedtest_max_age_seconds": 28800,
    "monitoring_alert_speedtest_min_bps": 3000000,
    "monitoring_alert_http_probe_duration_seconds": 3,
    "inventory_hostname": "monitoring01",
}
for name in ("prometheus.yml.j2", "blackbox.yml.j2", "proxy-alerts.yml.j2"):
    content = environment.get_template(name).render(**values)
    doc = yaml.safe_load(content)
    assert isinstance(doc, dict), name
    if name == "prometheus.yml.j2":
        http = next(x for x in doc["scrape_configs"] if x["job_name"] == "blackbox_http")
        assert http["static_configs"][0]["targets"] == [
            "https://familykeeper.weirdexperiments.de/api/health"]
        assert http["relabel_configs"][-1]["replacement"] == "127.0.0.1:19115"
    elif name == "blackbox.yml.j2":
        assert doc["modules"]["http_2xx"]["http"]["fail_if_not_ssl"] is True
    else:
        alerts = [r["alert"] for group in doc["groups"] for r in group["rules"]]
        assert "ApplicationHttpProbeFailed" in alerts
        assert "ApplicationHttpSlow" in alerts
print("Family Keeper monitoring templates rendered successfully")
