# Quickstart: Package Page

## Run

Two PowerShell windows in the project root, with packages loaded, prepared and checked:

```powershell
python -m uvicorn src.api.app:app
python -m streamlit run src/ui/app.py
```

Tests: `python -m pytest`

## Check by hand

| Do this | Expect |
|---|---|
| Search, then choose a result's name | Its page |
| "Back to results" | The same query, chip and results |
| Refresh the package page | The same package |
| Copy the install command | The command on the clipboard |
| Open npm `request` | A vulnerability listed with its fixed version |
| Open `requests`, levels 1 to 3 | Matches the stored links |
| "Depended on by" on `idna` | 11 packages, 5 direct |
| Open `react-scripts` | 40 drawn, a note, all in the list |
| Open npm `@babel/core` | It loads |
| Open a stub from a graph | "known by name only", with what depends on it |
| `/?package=pypi/nothing-here` | "not tracked", and a way back |
| Tab through the page | Every control outlined and usable |
| Both themes, and 360px wide | As the mockups; no sideways page scrolling |
