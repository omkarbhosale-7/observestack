# ObserveStack — Monitoring & Alerting Platform

A production-style monitoring and alerting stack built with Prometheus, Grafana, and Alertmanager to demonstrate infrastructure, container, and application-level observability.

## Architecture

- **Sample Flask App** — instrumented with custom Prometheus metrics (request counts, latency histograms, business metrics like orders processed and queue depth)
- **Prometheus** — scrapes metrics every 10s from all services and evaluates alert rules
- **Node Exporter** — host-level metrics (CPU, memory, disk, network)
- **cAdvisor** — container-level resource usage metrics
- **Alertmanager** — routes alerts by severity to email (Gmail SMTP), with inhibition rules to reduce alert noise
- **Grafana** — dashboards for host, container, and application metrics

## Tech Stack

Docker, Docker Compose, Prometheus, Grafana, Alertmanager, Node Exporter, cAdvisor, Flask, Gunicorn, Python

## Key Features

- Multi-stage Docker build with non-root user and container healthchecks
- 9 alert rules across 3 severity tiers (infrastructure, container, application layers)
- Custom business metrics beyond default request metrics (orders processed, queue depth)
- Alert inhibition rules to suppress redundant warnings when a related critical alert is firing
- Prometheus configured with 15-day retention

## Setup

1. Clone the repo
2. Copy `alertmanager/alertmanager.yml.example` to `alertmanager/alertmanager.yml` and fill in your Gmail SMTP credentials (use an [App Password](https://myaccount.google.com/apppasswords))
3. Run: