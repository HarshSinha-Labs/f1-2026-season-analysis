# GitHub publication review — 2026 season analysis

**Review date:** 12 December 2026. The project has a local Git repository on `main`, but no commit or remote. The earlier staged snapshot has been cleared. The project is a public portfolio target, but its first commit needs a curated code-first file list; do not add the full working folder unchanged.

## Candidate source package

- Project scripts, SQL, notebooks, requirements, data dictionary, methodology, source register, quality report, and transformation records, after checking their text for embedded data and personal information.
- Reproduction instructions that fetch source data locally rather than require committed raw API archives.
- Only data tables and report artifacts whose upstream rights and redistribution terms have been checked.

## Do not include by default

- Raw API caches and high-volume intervals or timing/telemetry extracts.
- Power BI/Tableau project files, Excel workbooks, reports, presentations, and HTML dashboards containing embedded third-party data until their public redistribution rights have been reviewed.
- Official F1/FIA images, logos, copied documents, or large source-derived tables/statistics without explicit permission or a clearly applicable license.
- Credentials, local browser material, personal correspondence, or machine-specific files. The ignore rules exclude environment files, caches, and build scratch; the release file list still needs manual review.

## Current source notes

- Jolpica-F1's terms, updated 5 December 2026, state CC BY-NC-SA 4.0 and non-commercial use for API data. Attribute and keep any permitted derived database under compatible terms.
- OpenF1 documentation labels the API unofficial and describes free historical access, but does not provide a clear license to redistribute underlying values.
- Formula 1's current IP guidelines identify results/timing data and statistics as protected rights and describe educational use as limited/private; public sites are not covered by that educational exception.
- The 2026 dashboards and reports combine sources, so do not apply one blanket license to all content.

The root portfolio folder has a separate six-repository tracker. This file is the project-local publication record and remains usable when the repository is cloned on its own.

## Before any commit or push

1. Public visibility is the portfolio target. MIT has been added for original code/documentation only; see LICENSE_SCOPE.md. The license does not apply to third-party materials.
2. Curate and inspect the first commit file list; no files are staged now. Exclude data-rich reports, BI files, workbooks, dashboards, and binaries until the rights to each are established.
3. Confirm no secrets or unwanted personal information exist in staged files or Git history.
4. Review clean-clone reproduction, local links, source attributions, and project-specific limitations.
5. Confirm the desired Git author identity and repository names. Do not overwrite dated forecast snapshots.

No remote creation, commit, or push has been made as part of local preparation.
