# Feature Specification: Marsal Brand Logo and Visible Text

**Feature Branch**: `test/dashboards-sanity` (spec directory `071-marsal-brand-logo`; git checkout stays put)

**Created**: 2026-12-13

**Status**: Draft

**Input**: User description: "Keep `data/marsel/db_sanity.yaml` untouched (`brand.name: 'מרס"ל'`, `brand.subtitle: "מרכז סיוע לאזרח"`). Because Power BI renders the sidebar logo as a raster image (`div.imageContainer img` with empty `alt=""`), do not assert `brand.name` or `brand.subtitle` inside the `<img>` element. Verify the sidebar logo image is visible and loaded (`naturalWidth > 0`). Verify any text values defined under `brand` in the YAML (`name`, `subtitle`) appear as visible text anywhere on the dashboard (such as the footer or dashboard header), applying standard ASCII/Hebrew quote normalization without hardcoding strings in Python."

## Clarifications

### Session 2026-12-13

- Q: Which feature directory and git checkout? → A: New directory
  `specs/071-marsal-brand-logo`. `.specify/feature.json` is
  repointed here. Checkout stays `test/dashboards-sanity`. Spec 070
  is the Screen 7 gap tab and already has a plan. Spec 062 is the
  Marsal dashboard suite and already has a plan. Neither is edited.
- Q: What may change in `data/marsel/db_sanity.yaml`? → A: Nothing.
  `right_sidebar.brand.name` stays `'מרס"ל'`.
  `right_sidebar.brand.subtitle` stays `"מרכז סיוע לאזרח"`.
- Q: Where are the brand strings read? → A: Not from the sidebar
  logo `<img>`. `alt` is empty and is not the brand text. Each
  string value under `brand` must appear as visible text somewhere
  on the dashboard, including a footer or a dashboard header.
- Q: What proves the logo? → A: `div.imageContainer img` in the
  report is visible, and its `naturalWidth` is greater than 0.
- Q: Where do the Hebrew strings live in Python? → A: Only as
  values loaded from the YAML and passed into the page. The page
  and the tests do not gain literals of those two phrases.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - The sidebar logo is a loaded image (Priority: P1)

A validation author runs the Marsal golden check. The sidebar logo
is the raster image Power BI paints in `div.imageContainer img`.
The check requires that image to be visible and loaded. It does not
read `brand.name` or `brand.subtitle` from that `<img>`.

**Why this priority**: The logo has an empty `alt`. Treating the
image as the brand text fails the golden strings, or passes them
for a reason the image cannot show.

**Independent Test**: `pytest tests/sanity/marsal_dashboard/test_dashboard_sanity.py -m sanity -v`

**Acceptance Scenarios**:

1. **Given** the Marsal report is open and `right_sidebar.brand` is
   read, **When** the sidebar logo is checked, **Then**
   `div.imageContainer img` is visible and `naturalWidth` is greater
   than 0.
2. **Given** that image has `alt=""`, **When** the brand block is
   read, **Then** `brand.name` and `brand.subtitle` are not taken
   from the `<img>` (`alt`, `innerText`, or `textContent`).
3. **Given** the image element is missing, hidden, or
   `naturalWidth` stays 0 through the page timeout, **When** the
   brand block is read, **Then** the run fails and names that image
   result. The golden phrases are not written in as a substitute.

---

### User Story 2 - Brand phrases are visible dashboard text (Priority: P1)

The same run still compares `brand.name` and `brand.subtitle` to
the golden file. Each string value under `brand` is found as
visible text on the dashboard, for example in the footer or the
dashboard header. ASCII `"` and Hebrew gershayim compare as the
same character. The Python source does not contain those phrases
as literals.

**Why this priority**: The golden file already states the two
phrases. The suite's job is to see them on the dashboard. The logo
image is a separate check and does not carry the words.

**Independent Test**: `pytest tests/sanity/marsal_dashboard/test_dashboard_sanity.py -m sanity -v`

**Acceptance Scenarios**:

1. **Given** `brand.name` and `brand.subtitle` in the YAML,
   **When** the dashboard is read, **Then** each of those string
   values appears in visible text on the dashboard, outside the
   logo `<img>`.
2. **Given** the dashboard paints the name with Hebrew gershayim
   and the YAML stores ASCII `"`, **When** the two are compared,
   **Then** they match under the suite's existing quote folding.
3. **Given** a phrase is only part of a longer visible line, such
   as a header or footer line, **When** the brand block is read,
   **Then** that line still counts as the phrase being visible.
4. **Given** a brand string is not visible anywhere on the
   dashboard, **When** the comparison runs, **Then** the failure
   is the existing missing-anchor message for that YAML path.
5. **Given** the page and the test sources, **When** this change
   is reviewed, **Then** the phrases `מרס"ל` and
   `מרכז סיוע לאזרח` are not added as Python literals. They arrive
   from the loaded YAML node.

### Edge Cases

- `alt=""` is the expected logo attribute. It is not a failure by
  itself, and it is not a match for either brand string.
- The image is in the DOM and still has `naturalWidth` 0. The read
  waits inside the page timeout. There is no sleep. The timeout
  still fails the brand read.
- More than one `div.imageContainer img` is visible. The sidebar
  logo is the image in the sidebar that holds the report's filter
  controls. An image inside a chart is not that logo.
- The phrase shares a text node with other words. Containment after
  quote folding is enough. The whole text node does not have to
  equal the phrase.
- The catalog search term is the same characters as `brand.name`.
  Text outside the report frame, including the portal catalog, is
  not the dashboard.
- A brand key that is absent from the YAML node is not invented.
- Comments added in the page stay English.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: `data/marsel/db_sanity.yaml` MUST stay unchanged.
  `right_sidebar.brand.name` stays `'מרס"ל'`.
  `right_sidebar.brand.subtitle` stays `"מרכז סיוע לאזרח"`.
- **FR-002**: The brand read MUST NOT take `brand.name` or
  `brand.subtitle` from `div.imageContainer img`, including `alt`,
  `innerText`, and `textContent`.
- **FR-003**: The sidebar logo MUST be a visible
  `div.imageContainer img` in the report whose `naturalWidth` is
  greater than 0. A missing, hidden, or unloaded image MUST fail
  the brand read and MUST report that image result.
- **FR-004**: Every string value under the `brand` node (`name`,
  `subtitle`) MUST appear as visible text on the dashboard, outside
  that image. A footer line and a dashboard header line both count.
  A longer line that contains the phrase counts.
- **FR-005**: Quote comparison MUST reuse the suite's ASCII `"` and
  Hebrew gershayim folding. The page MUST build those variants from
  the string it was given. It MUST NOT embed the golden phrases.
- **FR-006**: `read_dashboard` MUST still return `brand.name` and
  `brand.subtitle` as the visible text that matched, so the existing
  comparer can fold-compare them to the YAML. A missing phrase MUST
  still fail with
  `העוגן לא נמצא ולכן הבלוק לא נבדק` on that YAML path.
- **FR-007**: The product diff MUST be `pages/marsal/page.py`.
  `tests/sanity/marsal_dashboard/test_dashboard_sanity.py` and
  `yaml_screen.py` change only when the page edit cannot satisfy
  the current comparison. `core/` stays. The Marsal smoke test
  stays. Specs 062 and 070 stay. The git checkout stays.

### Key Entities

- **Brand block**: `dashboard.right_sidebar.brand` in
  `data/marsel/db_sanity.yaml`. String leaves `name` and
  `subtitle`. The file is not edited.
- **Sidebar logo**: The report's `div.imageContainer img` for that
  brand. Visible, `naturalWidth > 0`, `alt` empty. Not a text
  source.
- **Visible brand text**: Dashboard text outside that image, in the
  report frame, that contains each brand string after quote folding.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: `pytest tests/sanity/marsal_dashboard/test_dashboard_sanity.py -m sanity -v` passes. `brand.name` and `brand.subtitle` match the golden leaves. The sidebar logo image is visible and loaded.
- **SC-002**: The diff does not include `data/marsel/db_sanity.yaml`. The page change does not add Python literals for the two brand phrases.
- **SC-003**: A hidden or unloaded logo fails the brand read with the image result. A phrase that is absent from visible dashboard text still fails with the existing missing-anchor message.

## Assumptions

- Spec 062 already loads this YAML and compares `brand.name` and
  `brand.subtitle` as text. This pass changes where that text is
  found and adds the logo load check. It does not reopen the rest
  of the Marsal suite.
- `_read_brand` is the only caller of `_visible_phrase`. Other
  dashboard readers stay on their current locators.
- The logo lives in the report iframe (`_report_frame`), which is
  the dashboard surface. The portal page around that iframe is not
  the dashboard.
- The existing fold of ASCII `"` and Hebrew gershayim `״` is the
  quote normalization this suite already uses. No new normalizer
  is added.
- `MarsalPage.DASHBOARD_SEARCH_TERM` stays as it is. This pass does
  not add a second copy of the brand phrases beside it.
