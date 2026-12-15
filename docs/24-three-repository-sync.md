# Three-repository Panodrome integration

## Repository roles and safe editing model

The three repositories now participate in a controlled, review-based integration:

- `3d-idea-gemini/panodrome-project/` is the canonical workspace and release gate.
- `3d-idea/` is the engineering/R&D mirror of the complete `panodrome-project/` tree.
- `panodrome/` is the public deployment mirror of `panodrome-project/public/`.

### Change flow from Gemini

1. Merge changes into Gemini `main`.
2. `Golden Room Regression` validates the canonical project.
3. `Gemini Canonical Sync` mirrors the project and public runtime into both target repositories.
4. The sync job verifies critical files and runs the same Golden Room browser regression against both mirror copies.
5. The public mirror is the GitHub Pages deployment source. The `qa/integration.html` page gives a browser-based status check for the live app and both public mirror markers.

### Change flow from either mirror

Changes made directly in `3d-idea` or `panodrome` are not silently overwritten or pushed straight into Gemini main.

1. A push to either mirror's `main` triggers `Panodrome Inbound Sync Proposal`.
2. The workflow copies only the changed paths into a new branch in Gemini. For `3d-idea`, paths map to `panodrome-project/`; for `panodrome`, paths map to `panodrome-project/public/`.
3. It opens a pull request against Gemini `main`.
4. Review the PR and run Golden Room Regression. Merge only after resolving conflicts and checking the diff.
5. The successful canonical sync then republishes the accepted change to both mirrors.

This is intentionally **three-way contribution with one release authority**, not blind bidirectional overwrite. If two repositories change the same file independently, GitHub's PR review/merge conflict is the safety boundary. No workflow force-pushes or auto-merges an inbound proposal.

The inbound helper ignores repository metadata and workflow files. A target-only file can be proposed as a project change by changing it in the mirror; the resulting PR makes the mapping visible before publication.

## One-time token setup

The earlier token was accepted for checkout but its push attempt returned HTTP 403. This means it has read access but not the write permissions needed for publishing.

Create or update a fine-grained PAT for the same owner with access to **all three repositories**:

- `mohammadaliaghaabbasi/3d-idea-gemini`
- `mohammadaliaghaabbasi/3d-idea`
- `mohammadaliaghaabbasi/panodrome`

The outbound run now verifies that the secret exists, but an HTTP 403 during a push means the token itself lacks write access; updating the secret value is required before publication can complete.

Required repository permissions:

- **Contents: Read and write**
- **Pull requests: Read and write**

Store the token as an Actions repository secret named exactly `PANODROME_SYNC_TOKEN` in **each** of the three repositories:

- Gemini: used to write the two outbound mirrors.
- 3d-idea: used by its inbound workflow to open a PR in Gemini.
- panodrome: used by its inbound workflow to open a PR in Gemini.

Do not paste the token into chat, commit it, or put it in a tracked file. After updating the token in Gemini, rerun `Gemini Canonical Sync` manually from Actions. Then add the same secret to each mirror to activate inbound proposals.

## Browser testing

Open the public deployment at:

`https://mohammadaliaghaabbasi.github.io/panodrome/qa/integration.html`

Use **Run all checks** to test:

- Public app entry point, main runtime JavaScript, and PSP room collection.
- `3d-idea` public runtime files and its sync marker.
- `panodrome` deployment runtime files and its sync marker.
- Equality of the two published source SHAs.

The page can also open the Panodrome app directly. The automated sync workflow additionally runs Golden Room browser regression on the copied runtime in both target repositories and uploads separate evidence artifacts for each mirror.

The dashboard can confirm that the public mirrors match each other. Since Gemini is private, compare the displayed source SHA with the latest Gemini `main` commit to confirm that the published snapshot is current.

## Runtime and geometry safety

The Golden Room fixture is `art_studio`. Its geometry remains inferred/proxy and has not been physically surveyed. The browser tests validate renderer invariants, app behavior, collision gates and mirror parity; they do not establish physical ground truth. No room may be promoted to `geometry.status=validated` without independent measurement and review.
