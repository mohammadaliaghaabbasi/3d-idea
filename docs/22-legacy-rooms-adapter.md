# Legacy rooms database adapter

The adapter converts the current `data/rooms_db.json` into one PSP 1.0.0 package per room without modifying the source database.

## Run

```bash
python -m pip install -r requirements-psp.txt
python scripts/legacy_rooms_db_to_psp.py --check-assets
python -m unittest discover -s tests -p "test_legacy_rooms_db_to_psp.py" -v
```

Output is written to `build/psp/` (ignored/generated output should not be committed):
- `index.json`
- `<room_id>/room.json` for every legacy room.

## Mapping policy

- GLB rooms become visual mode `mesh`; panorama rooms become `panorama`.
- Legacy room records are retained verbatim under `metadata.legacy_room`; database-level provenance is retained under `metadata.legacy_database`.
- PolyHaven rooms with the legacy `measured` record are classified as `inferred`, because their dimensions came from a depth-model and guided alignment pipeline rather than a physical survey.
- Built-in GLB geometry is classified as `authored`, never measured.
- Panorama navigation is limited to `micro-parallax` with a declared 0.08 m camera offset. Collision remains disabled in the PSP navigation contract; legacy virtual walk bounds and obstacles remain preserved in metadata.
- GLB navigation is disabled until collision and geometry validation are implemented.
- `geometry.status` remains `proxy`; no converted room is promoted to validated geometry.

The adapter validates every generated package against PSP JSON Schema before writing output. `--check-assets` also verifies each referenced asset exists in the repository.

## Limitations

This adapter is a loss-aware data bridge, not a runtime loader. It does not reconstruct missing geometry, convert legacy obstacle shapes into a validated collision mesh, or certify Free Walk.
