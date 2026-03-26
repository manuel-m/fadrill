# Grafana User Actions Dashboard — Tutorial & Troubleshooting Guide

This guide walks you through the **User Actions** dashboard in Grafana, from understanding the log pipeline to building and customizing dashboard panels. It is written for a junior developer discovering Grafana for the first time.

---

## Table of Contents

1. [How the Log Pipeline Works](#1-how-the-log-pipeline-works)
2. [Accessing Grafana](#2-accessing-grafana)
3. [Exploring Logs in Grafana](#3-exploring-logs-in-grafana)
4. [Understanding the User Actions Dashboard](#4-understanding-the-user-actions-dashboard)
5. [Writing LogQL Queries](#5-writing-logql-queries)
6. [Adding New Panels (Step by Step)](#6-adding-new-panels-step-by-step)
7. [Dashboard Variables (Filters)](#7-dashboard-variables-filters)
8. [Saving and Provisioning Dashboards](#8-saving-and-provisioning-dashboards)
9. [Troubleshooting Guide](#9-troubleshooting-guide)

---

## 1. How the Log Pipeline Works

Understanding the full pipeline is essential before working in Grafana.

```
FastAPI service  →  stdout (JSON)  →  Alloy  →  Loki  →  Grafana
```

### 1.1 The Application Logs (FastAPI)

Each HTTP request is logged by `RequestLoggingMiddleware` (`service-common/middleware.py`). The `JSONFormatter` (`service-common/logging.py`) outputs structured JSON to stdout:

```json
{
  "timestamp": "2026-03-25T14:26:49.890121+00:00",
  "level": "info",
  "logger": "service_common.middleware",
  "message": "GET /api/tasks 200",
  "request_id": "527715ee60dd4f15950394960769a41b",
  "session_id": "anonymous",
  "user_id": "anonymous",
  "username": "anonymous",
  "method": "GET",
  "path": "/api/tasks",
  "status_code": 200,
  "duration_ms": 119.6
}
```

Key fields for auditing:
| Field | Purpose |
|---|---|
| `user_id` | Who performed the action |
| `username` | Human-readable user identifier |
| `session_id` | Groups actions within a single login session |
| `method` | HTTP verb (GET, POST, PATCH, DELETE) |
| `path` | Which endpoint was called |
| `status_code` | Whether the action succeeded |
| `duration_ms` | Response time |
| `request_id` | Unique ID to trace a single request |

### 1.2 Grafana Alloy (Log Collector)

Alloy (`alloy/config.alloy`) collects container logs via the Docker socket:

1. **Discovery** — discovers all containers on the `fadrill` Docker network
2. **Relabeling** — extracts the container name as a `service` label
3. **JSON parsing** — extracts fields (`level`, `user_id`, `username`, `session_id`, `request_id`) from the JSON log line
4. **Label promotion** — promotes `level`, `request_id`, `session_id`, `user_id`, and `username` to Loki labels
5. **Shipping** — sends logs to Loki at `http://loki:3100`

### 1.3 Loki (Log Storage)

Loki stores logs indexed by labels. It does **not** index the full log content — it indexes only labels (`service`, `level`, `user_id`, `username`, `session_id`, `request_id`). You query logs using **LogQL**, Loki's query language.

### 1.4 Grafana (Visualization)

Grafana connects to Loki as a datasource and lets you query, filter, and visualize logs in dashboards.

---

## 2. Accessing Grafana

1. Start the infrastructure:
   ```bash
   docker compose -f docker-compose.infra.yml up -d
   ```

2. Open Grafana in your browser: **http://localhost:3001**

3. Default credentials:
   - Username: `admin`
   - Password: `fadrill-grafana-2026`

4. Anonymous access is enabled with Viewer role, so you can also browse without logging in.

---

## 3. Exploring Logs in Grafana

Before touching dashboards, get comfortable with the **Explore** view.

### Step-by-step: Your First Query

1. Click **Explore** (compass icon) in the left sidebar
2. Make sure **Loki** is selected as the datasource (top-left dropdown)
3. Switch to **Code** mode (toggle in the query editor)
4. Enter this query to see all logs:
   ```logql
   {service="task-service"} | json
   ```
5. Click **Run query** (or press `Shift+Enter`)
6. You should see log lines appear in a table below

### What `| json` Does

The `| json` pipeline stage tells Grafana to parse the JSON body of each log line. After parsing, you can:
- See individual fields in the log detail panel (click any log line to expand it)
- Filter on parsed fields (e.g., `| method="PATCH"`)

### Try These Queries

```logql
# All non-anonymous user actions
{service="task-service"} | json | session_id != "anonymous"
{service_name="task-service",user_id!="anonymous"}

# Only PATCH/POST/DELETE actions (writes, not reads)
{service="task-service"} | json | session_id != "anonymous" | method!="GET"

# Actions by a specific user
{username="admin"} | json

# Failed requests (status >= 400)
{service="task-service"} | json | session_id != "anonymous" | status_code >= 400
```

---

## 4. Understanding the User Actions Dashboard

Navigate to **Dashboards** in the left sidebar. You'll find the **User Actions** dashboard.

### What It Shows

The dashboard has a single **Logs** panel that displays all authenticated user actions (where `session_id != "anonymous"`). It filters out system/health-check traffic.

### Dashboard Variables

At the top of the dashboard, you'll see dropdown filters:

| Variable | What it filters | Source |
|---|---|---|
| `service` | Which Docker container/service | `label_values(service)` |
| `username` | Which user performed actions | `label_values({session_id!="anonymous"}, username)` |
| `session_id` | Specific login session | `label_values({session_id!="anonymous"}, session_id)` |

These dropdowns are populated dynamically from Loki labels. They all support **multi-select** and default to **All**.

### The LogQL Query Behind the Panel

```logql
{session_id!="anonymous", service=~"${service:.+}", username=~"${username:.+}"} | json
```

Breaking it down:
- `session_id!="anonymous"` — exclude system traffic
- `service=~"${service:.+}"` — filter by selected service(s); defaults to `.+` (match all)
- `username=~"${username:.+}"` — filter by selected username(s)
- `| json` — parse the JSON log body so all fields are visible in the log details

---

## 5. Writing LogQL Queries

LogQL has two parts: the **stream selector** (labels in `{}`) and the **pipeline** (after `|`).

### Stream Selector (Fast — Uses Label Index)

```logql
{service="task-service"}                    # exact match

{service=~"fadrill.*"}                         # regex match
{username!="anonymous"}                        # not equal
{username=~"alice|bob"}                        # match multiple values
{service="task-service", level="error"}     # combine filters
```

### Pipeline Stages (Slower — Scans Log Content)

```logql
# Parse JSON and filter on parsed fields
{service="task-service"} | json | method="DELETE"

# Search log content with line filter (fast)
{service="task-service"} |= "PATCH"

# Negative line filter
{service="task-service"} != "health"

# Regex line filter
{service="task-service"} |~ "users/[a-f0-9-]+"

# Combine multiple pipeline stages
{session_id!="anonymous"} | json | method!="GET" | status_code >= 200 | status_code < 300
```

### Metric Queries (For Graphs/Stats)

```logql
# Count of requests per minute
count_over_time({session_id!="anonymous"} | json [1m])

# Count by method
sum by (method) (count_over_time({session_id!="anonymous"} | json [5m]))

# Count by user
sum by (username) (count_over_time({session_id!="anonymous"} | json [5m]))

# Average duration per user
avg_over_time({session_id!="anonymous"} | json | unwrap duration_ms [5m]) by (username)
```

---

## 6. Adding New Panels (Step by Step)

Here's how to add useful panels to the User Actions dashboard.

### 6.1 Add a "Requests per User" Bar Chart

1. Open the **User Actions** dashboard
2. Click the **pencil icon** (Edit) in the top-right
3. Click **Add** → **Visualization**
4. In the query editor, select **Loki** as datasource
5. Switch to **Code** mode
6. Enter:
   ```logql
   sum by (username) (count_over_time({session_id!="anonymous", service=~"${service:.+}"} | json [5m]))
   ```
7. In the right panel, under **Visualization**, select **Bar chart**
8. Set the panel title: "Requests per User (5m)"
9. Click **Apply**

### 6.2 Add a "Write Actions Timeline" Time Series

This panel shows only state-changing actions (POST, PUT, PATCH, DELETE) over time.

1. Click **Add** → **Visualization**
2. Query:
   ```logql
   sum by (method) (count_over_time({session_id!="anonymous", service=~"${service:.+}"} | json | method!="GET" [$__interval]))
   ```
3. Visualization type: **Time series**
4. Title: "Write Actions Over Time"
5. Click **Apply**

> **Tip**: `$__interval` is a Grafana built-in variable that adjusts the time bucket based on the selected time range.

### 6.3 Add a "Recent Write Actions" Logs Panel

1. Click **Add** → **Visualization**
2. Query:
   ```logql
   {session_id!="anonymous", service=~"${service:.+}", username=~"${username:.+}"} | json | method!="GET"
   ```
3. Visualization type: **Logs**
4. Title: "Recent Write Actions"
5. Enable **Show time** and **Enable log details** in panel options
6. Click **Apply**

### 6.4 Add a "Failed Requests" Stat Panel

1. Click **Add** → **Visualization**
2. Query:
   ```logql
   count_over_time({session_id!="anonymous"} | json | status_code >= 400 [$__range])
   ```
3. Visualization type: **Stat**
4. Title: "Failed Requests"
5. Under **Value options**, set **Calculation** to **Last**
6. Under **Standard options** → **Color scheme**, pick **From thresholds (by value)**
7. Set thresholds: green at 0, red at 1
8. Click **Apply**

### 6.5 Arranging Panels

- **Drag panels** by their title bar to reposition them
- **Resize panels** by dragging the bottom-right corner
- A common layout:
  - Row 1: Stat panels (Failed Requests, Total Requests) — small, `h=4`
  - Row 2: Time series charts — medium, `h=8`
  - Row 3: Logs panels — tall, `h=12`

### 6.6 Save the Dashboard

Click the **floppy disk icon** (Save) in the top-right. Add a description if desired.

---

## 7. Dashboard Variables (Filters)

Variables create the dropdown filters at the top of the dashboard.

### How to Create a Variable

1. In edit mode, click **Dashboard settings** (gear icon)
2. Go to **Variables**
3. Click **New variable**
4. Configure:
   - **Name**: `username` (used in queries as `${username}`)
   - **Type**: Query
   - **Datasource**: Loki
   - **Query**: `label_values({session_id!="anonymous"}, username)`
   - **Refresh**: On time range change
   - **Multi-value**: enabled
   - **Include All option**: enabled
5. Click **Apply**

### Using Variables in Queries

In your LogQL queries, reference variables with `${variable_name}`:

```logql
{username=~"${username:.+}"}
```

The `:.+` part is a default value — if "All" is selected, it becomes `.+` (match everything).

### Useful Variables to Add

| Variable | Query | Purpose |
|---|---|---|
| `method` | `label_values({session_id!="anonymous"}, method)` | Filter by HTTP method |
| `level` | `label_values(level)` | Filter by log level |
| `path` | `label_values({session_id!="anonymous"}, path)` | Filter by endpoint |

> **Note**: Adding too many label values as Loki labels can increase cardinality and degrade performance. Fields like `path` and `request_id` have high cardinality. For the current Alloy config, `path` is NOT promoted to a label — you'd filter it using `| json | path=~"..."` instead.

---

## 8. Saving and Provisioning Dashboards

### Manual Save (Development)

Click **Save** in the Grafana UI. Changes persist in Grafana's internal database.

### Export as JSON (For Version Control)

1. Click **Dashboard settings** (gear icon)
2. Click **JSON Model** in the left sidebar
3. Copy the JSON
4. Save to `grafana/dashboards/user-actions.json`

**Important**: Before committing, set `"id": null` in the JSON — the numeric `id` is instance-specific and should not be checked in.

### Provisioned Dashboards

The project uses provisioning (`grafana/provisioning/dashboards/dashboards.yaml`) to auto-load dashboards from `grafana/dashboards/` on startup:

```yaml
apiVersion: 1
providers:
  - name: default
    folder: ""
    type: file
    options:
      path: /var/lib/grafana/dashboards
```

This path is mapped to `./grafana/dashboards` via the Docker volume in `docker-compose.infra.yml`. Any `.json` dashboard file in this directory is automatically loaded when Grafana starts.

> **Note**: Provisioned dashboards cannot be saved from the Grafana UI by default. Edit the JSON file directly or export, overwrite, and restart Grafana.

---

## 9. Troubleshooting Guide

Work through these checks **in order** — each step verifies a different part of the pipeline.

### 9.1 Is the Application Producing Logs?

Check the raw container output:

```bash
docker logs task-service --tail 20
```

**Expected**: JSON lines like `{"timestamp": "...", "level": "info", ...}`

**If you see plain text logs**: The `JSONFormatter` is not configured. Check that `setup_logging()` is called in the service's `main.py`.

**If you see nothing**: The container may not be running. Check `docker ps`.

### 9.2 Is Alloy Running and Collecting?

```bash
docker logs alloy --tail 20
```

**Expected**: No errors. You may see lines about discovered targets.

**Common errors**:
- `permission denied` on Docker socket → Alloy needs `/var/run/docker.sock` mounted (check `docker-compose.infra.yml`)
- `connection refused` to Loki → Loki may not be ready yet. Check Loki logs.

### 9.3 Is Loki Receiving Logs?

Query the Loki API directly:

```bash
curl -s "http://localhost:3100/loki/api/v1/labels" | python3 -m json.tool
```

**Expected**: A JSON response listing labels like `service`, `username`, `session_id`, etc.

```json
{
  "status": "success",
  "data": ["__name__", "level", "request_id", "service", "session_id", "user_id", "username"]
}
```

**If labels are missing**: Alloy's label extraction may be misconfigured. Check `alloy/config.alloy` — ensure the fields are listed in both `stage.json.expressions` and `stage.labels.values`.

To query actual log entries:

```bash
curl -s 'http://localhost:3100/loki/api/v1/query_range' \
  --data-urlencode 'query={service="task-service"} | json' \
  --data-urlencode 'limit=5' | python3 -m json.tool
```

### 9.4 Is Grafana Connected to Loki?

1. Go to **Connections** → **Data sources** in Grafana
2. Click on **Loki**
3. Click **Save & Test**

**Expected**: "Data source successfully connected."

**If it fails**:
- Check the URL is `http://loki:3100` (not `localhost` — Grafana runs inside Docker and needs the service name)
- Check that Loki and Grafana are on the same Docker network (`fadrill`)

### 9.5 Do Queries Return Data in Explore?

1. Go to **Explore** → select **Loki**
2. Run: `{service=~".+"}`
3. This matches all services

**If no results**:
- Expand the time range (top-right) — maybe no logs were generated recently
- Try a broader query: `{job=~".+"}`
- Check the **Label browser** (click the `{}` button) to see which labels exist

**If labels exist but queries return empty results**:
- The label values may not match what you expect. Use `label_values()` in the label browser to check actual values
- Container names may differ from what you expect — run `docker ps --format '{{.Names}}'` to check

### 9.6 Dashboard Shows "No Data"

Common causes:

1. **Time range too narrow**: Expand to "Last 6 hours" or "Last 24 hours"
2. **Variable filters too restrictive**: Set all dropdowns to "All"
3. **No authenticated traffic**: If `session_id!="anonymous"` filters everything out, there have been no authenticated requests. Try logging in through the app first
4. **Datasource UID mismatch**: The provisioned dashboard uses `"uid": ""` for the Loki datasource. If your Loki datasource has a different UID, the panel won't find data. Fix by editing the JSON or re-selecting the datasource in each panel

### 9.7 Labels Not Appearing in Variable Dropdowns

Variable queries like `label_values({session_id!="anonymous"}, username)` depend on:
1. Loki having logs that match the label selector
2. The `username` label being promoted by Alloy (not just a JSON field in the log body)

**Quick check**: In Explore, run `{session_id!="anonymous"}` — if this returns nothing, the variable dropdowns will be empty.

### 9.8 High Cardinality Warning

If Loki shows warnings about high cardinality, review which fields are promoted to labels in `alloy/config.alloy`. Fields like `request_id` are unique per request and create many label values. Consider removing them from `stage.labels` and querying them via `| json` instead:

```alloy
# In stage.labels, only keep low-cardinality fields:
stage.labels {
  values = {
    level      = "",
    session_id = "",
    user_id    = "",
    username   = "",
  }
}
# Remove request_id from labels — query it with | json | request_id="..." instead
```

### 9.9 Logs Appear Duplicated

- Check if multiple Alloy instances are running: `docker ps | grep alloy`
- Check if the backend container is matched by multiple discovery rules in `config.alloy`
- In the Logs panel, try enabling **Dedup** (set `dedupStrategy` to `exact` or `signature`)

### 9.10 Complete Pipeline Verification Script

Run this to validate the entire chain:

```bash
#!/bin/bash
echo "=== 1. Check containers ==="
docker ps --format 'table {{.Names}}\t{{.Status}}' | grep -E "alloy|loki|grafana|backend"

echo ""
echo "=== 2. Check backend logs ==="
docker logs task-service --tail 3 2>&1

echo ""
echo "=== 3. Check Loki labels ==="
curl -s http://localhost:3100/loki/api/v1/labels | python3 -m json.tool

echo ""
echo "=== 4. Check Loki has recent logs ==="
curl -s 'http://localhost:3100/loki/api/v1/query_range' \
  --data-urlencode 'query={service=~".+"}' \
  --data-urlencode 'limit=1' \
  --data-urlencode "start=$(date -d '1 hour ago' +%s)000000000" \
  --data-urlencode "end=$(date +%s)000000000" | python3 -c "
import sys, json
data = json.load(sys.stdin)
results = data.get('data', {}).get('result', [])
if results:
    print(f'OK: Found logs from {len(results)} stream(s)')
else:
    print('WARNING: No recent logs found')
"

echo ""
echo "=== 5. Check Grafana datasource ==="
curl -s http://admin:fadrill-grafana-2026@localhost:3001/api/datasources | python3 -c "
import sys, json
for ds in json.load(sys.stdin):
    print(f'{ds[\"name\"]}: type={ds[\"type\"]}, url={ds[\"url\"]}')
"
```

---

## Quick Reference Card

| I want to... | LogQL query |
|---|---|
| See all user actions | `{session_id!="anonymous"} \| json` |
| Filter by user | `{username="alice"} \| json` |
| See only writes | `{session_id!="anonymous"} \| json \| method!="GET"` |
| See errors | `{session_id!="anonymous"} \| json \| status_code >= 400` |
| Count actions per user | `sum by (username) (count_over_time({session_id!="anonymous"} \| json [5m]))` |
| Search by endpoint | `{session_id!="anonymous"} \| json \| path=~"/api/users.*"` |
| Track a request | `{request_id="527715ee..."}` |
| See slow requests | `{session_id!="anonymous"} \| json \| duration_ms > 500` |
