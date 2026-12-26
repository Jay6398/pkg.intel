# Data Model: Package Page

No tables or columns change.

## Read

| Table | Columns |
|---|---|
| `package` | facts, `is_stub`, `embedding`, `risk_score`, `risk_reasons`, `vulns_version` |
| `package_maintainer`, `maintainer` | `username`, `is_organisation` |
| `vulnerability` | `osv_id`, `severity`, `fixed_version` |
| `package_dependency` | the links (through the graph module) |

## Rules

| Field | Rule |
|---|---|
| `Details.loaded` | false for a stub; its other facts are then empty |
| `Details.vulnerabilities_checked` | true only when `vulns_version` equals `latest_version` |
| `Details.vulnerabilities` | empty when not checked, even if rows from an earlier version are stored |
| `Vulnerability.severity` | `critical`, `high`, `medium`, `low` or `unknown`; listed worst first |
| `Vulnerability.fixed_version` | may be empty: "no fixed version yet" |
| `Reason.points`, `Reason.max` | both empty when the part is unknown |
| `Similar` | at most 3, closest first |
