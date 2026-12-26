# Quickstart: check the graph service

Needs the loaded database from the earlier features. Commands are PowerShell, from the project root.

```powershell
pip install -r requirements.txt
python -m pytest src
python -m uvicorn src.api.app:app
```

In a second window:

```powershell
$api = "http://127.0.0.1:8000"
Invoke-RestMethod "$api/graph/pypi/requests" | ConvertTo-Json -Depth 5
Invoke-RestMethod "$api/blast-radius/pypi/Typing_Extensions" | ConvertTo-Json -Depth 5
Invoke-RestMethod "$api/graph/npm/react-scripts" | ConvertTo-Json -Depth 5
Invoke-RestMethod "$api/blast-radius/npm/minimatch" | ConvertTo-Json -Depth 5
```

Expect:

- `requests`: its direct dependencies at level 1, links between them.
- `Typing_Extensions`: found as `typing-extensions`, with its dependents and distances.
- `react-scripts`: many nodes marked `not loaded`, nothing deeper than level 3.
- `minimatch`: answered although it is stored by name only.
- An unstored name gives 404; `/graph/rubygems/x` gives 422.

Then check 5 packages per ecosystem against the stored links (SC-001), ask both endpoints for every stored
package and record errors and timings (SC-002, SC-003), and confirm row counts are unchanged (SC-004).
