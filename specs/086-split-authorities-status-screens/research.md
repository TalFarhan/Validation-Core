# Research: Split Authorities Status Dashboard by Screen

## 1. How to organize the seven screens and preserve the facade

- **Decision**: Create `pages/authorities_status/common.py` with `AuthoritiesStatusCommon(ReportShell)`, and `screen1.py` through `screen7.py` with `AuthoritiesStatusScreen1` through `AuthoritiesStatusScreen7`. Each screen class inherits from `AuthoritiesStatusCommon`. Keep `pages/authorities_status/page.py` as the location of `AuthoritiesStatusPage`, which inherits from all seven screen classes and adds no dashboard behavior.
- **Rationale**: All screens operate on one browser page and share navigation, filter, and export state. Multiple inheritance gives the facade one instance and preserves existing `self` calls, instance-level test substitutions, constructor behavior, and `isinstance(page, ReportShell)`. Each screen class also has access to the common behavior it needs, so a maintainer can read one screen together with `common.py`.
- **Alternatives considered**: Separate composed screen objects would require forwarding many public and private methods and synchronizing state and test substitutions. Chaining each screen class to the previous screen would make one screen depend on unrelated screens. Generating hundreds of forwarding methods would make the facade larger and could alter signatures.

## 2. How to assign methods before moving code

- **Decision**: Use [method-mapping.md](method-mapping.md), generated from the current working-tree source. It maps all 365 methods, 22 module-level functions, 18 module-level constants, and one class attribute.
- **Rationale**: Method names alone are insufficient. Several helpers named after Screen 3 are reused by other screens, and many screen-specific helpers have generic names. The mapping follows references from screen entry points and existing tests.
- **Screens 4–7**: These screens use a generic dispatcher. Specialized branches are assigned to the screen whose existing golden data uses them: survey counts and fractions to Screen 4, task filters to Screen 5, roles to Screen 6, and sections, tabs, and related summary details to Screen 7. The dispatcher itself stays in `common.py` with its original conditions.
- **Unused definitions**: Retain them in the mapped module. Removing them is outside this refactor.
- **Alternatives considered**: Splitting by contiguous line ranges would separate related helpers. Putting every method reachable through the generic dispatcher into `common.py` would leave Screens 4–7 with almost no screen-specific behavior.

## 3. How to expose shared module-level helpers

- **Decision**: Give module-level functions and constants that are imported by another module a public name by removing the leading underscore, as listed in the mapping. Define each one only once under that public name and update its callers. Preserve all existing method names.
- **Rationale**: The constitution prohibits importing private functions across modules. Existing unit tests access private methods on the dashboard instance, and existing error messages include method names, so retaining method names preserves compatibility. Screen and common methods continue to call one another through `self`.
- **Alternatives considered**: Importing private helpers directly violates the constitution. Keeping both private and public aliases creates two names for the same interface. Renaming every shared method would require broader changes to existing unit tests.

## 4. Which JavaScript to extract and how to load it

- **Decision**: Extract embedded JavaScript spanning five or more source lines. The current source contains 73 such occurrences. Store them under `pages/authorities_status/js/<owner>/`. Two occurrences, used by Screens 3 and 6, are identical and share one common file, resulting in 72 files. Keep shorter expressions inline.
- **Loading**: Add one cached public `load_script(relative_path)` function to `common.py`. Resolve paths relative to `Path(__file__).resolve().parent`, read UTF-8, and cache the resulting string. Load scripts at module import time into module-level constants, so browser operations do not perform file I/O. Let missing-file or decoding errors propagate.
- **Dynamic script**: `_back_control_script` currently returns an f-string. Store its template in a `.js` file with unique placeholders for `found` and `missing`, and replace those placeholders with the same values under the same conditions.
- **Rationale**: Extracting the decoded Python string preserves JavaScript regular expressions, backslashes, Unicode, and Hebrew text. Loading relative to the module works independently of the current working directory. The Dockerfile copies the whole repository, and `.dockerignore` does not exclude JavaScript files.
- **Alternatives considered**: Extracting every one-line expression would add many tiny files. Reading files during every browser call would add repeated I/O. Using `str.format` would require escaping the many braces in JavaScript.

## 5. How to preserve unit-test substitutions

- **Decision**: Redirect existing unit-test patches to the module where the moved code looks up the patched name. Keep existing sanity and UI tests unchanged.
- **Rationale**: `tests/unit/test_page_reader_errors.py` patches `collect_virtualized_rows`, `expect`, and `VisualTable` on `pages.authorities_status.page`. `tests/unit/test_shared_powerbi_actions.py` also patches `expect` there. Re-exporting a name from the facade does not redirect a patch to the module that executes the moved code.
- **Alternatives considered**: A custom module that forwards patches would add unusual runtime behavior and obscure where dependencies are resolved.

## 6. Delivery order and verification

- **Decision**: First confirm the mapping and record a baseline. Move common behavior next, then move Screens 1 through 7 in seven separate steps. Extract each module's JavaScript in the same step that moves its owner. Finish with full regression and documentation.
- **Rationale**: Moving common behavior first gives each screen a stable dependency. Each screen step can then run that screen's existing tests. Unmoved methods remain on the original class until their step.
- **Baseline**: Capture the current working tree, including uncommitted changes, rather than relying only on Git HEAD.
- **Alternatives considered**: Moving all screens before extracting JavaScript would touch each screen twice. Extracting screens before common behavior would require temporary dependencies on the facade module.
- **Tests**: Use only existing tests. Manual review and one-time comparisons of source and script contents verify the move without adding validation checks to the product or test suite.
