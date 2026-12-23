# UI/UX Independence and Presentation Note (TR)

*Requirement added late in the project; integrated without discarding prior work.
Full register entry: `docs/REQUIREMENTS_REGISTER.md` section D.*

## Scope

The only user-facing component is the Streamlit dashboard
(`app/dashboard/dashboard.py`, `app/dashboard/data_access.py`). Backend,
broker, processing and database code were not changed for this requirement.

## Identity and framework independence

The application presents itself as **Savanna Fresh Cold-Chain Monitoring**:
a custom header with product name, subtitle and a LIVE BI badge, a branded
sidebar ("SAVANNA FRESH / Cold-Chain Monitoring · BI Console") and an
application navigation menu.

Suppressed framework chrome:

| Element | How |
|---|---|
| Deploy button / toolbar | `toolbarMode = "minimal"` in `.streamlit/config.toml` + CSS on `[data-testid="stToolbar"]` |
| Main menu (three-dot) | CSS `#MainMenu` |
| Footer / branding | CSS `footer` |
| Status widget ("Running…") | CSS `[data-testid="stStatusWidget"]` |
| Decoration bar | CSS `[data-testid="stDecoration"]` |
| "Manage app" button | CSS `[data-testid="manage-app-button"]` |

Verified in the live DOM: toolbar `display: none`, main menu absent, footer
absent, no "Deploy" text anywhere on the page.

**Documented limitation:** Streamlit always renders some chrome. The sidebar
collapse/expand control is kept because it is functional navigation (filters
are unreachable on narrow screens without it), and the browser tab title/icon
are set to the application's own name and snowflake icon. A framework-free
shell would require replacing Streamlit with a custom frontend; the assignment
explicitly permits Streamlit, so the presentation layer was refined instead.

## Pages (one coherent product)

Overview · Storage rooms · Sensors · Temperature history · Event monitoring ·
Alerts & incidents · Notifications · System health · Settings

Navigation is a sidebar menu; the `DATA AS OF` strip (latest event, ingestion,
processing, dashboard refresh, freshness) is shown on every page.

## Controls

Every visible control has a purpose and works: page navigation, branch/room/
sensor filters (applied to the history and event queries), history-window
slider, auto-refresh toggle (5 s fragments), Refresh now, and the sidebar
collapse control. No decorative or dead buttons were added.

## Typography and encoding

- Font stack: Segoe UI → Inter → Arial → Helvetica → sans-serif
  (theme `font` plus CSS), consistent sizes for headings, labels, tables,
  metrics and notifications.
- Temperature values use a non-breaking space before the unit
  (`5.06 °C`) so value and unit never wrap apart.
- **Encoding defect fixed.** Symptom: `5.06 °C` in the browser. Root cause:
  earlier maintenance edits rewrote UTF-8 sources through Windows PowerShell,
  which read them as cp1252 and wrote double-encoded text (`°` = bytes
  `C3 82 C2 B0`), and some files also carried a UTF-8 BOM, which Streamlit
  mis-renders. Fix: `scripts/repair_encoding.py` restores the double-encoded
  text line by line and strips BOMs; all sources are now UTF-8 without BOM.
  Verified in the running app: no `Â` remains in the rendered text.

## Visual design

Light theme, white panels on a light grey canvas, dark ink typography,
restrained accent colour, green = normal, amber = warning/unconfirmed, red =
confirmed breach, consistent card/table/badge styling, no gradients or
animations.

## Verification

Genuine screenshots of the running application are stored in `evidence/`
(`01_dashboard_overview.png` … `09_settings.png`), captured from the live
Streamlit server with the pipeline running. The automated dashboard tests
(`tests/test_dashboard.py`) run all pages through Streamlit's AppTest harness.

## Remaining defects

- None known. Framework chrome that cannot be removed without replacing
  Streamlit is documented above.
