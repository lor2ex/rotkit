# Tasks: Necropip (start after rotkit-core task 8 is done)
- [x] 1. App scaffold: `apps/necropip` pyproject (own package, depends on rotkit), README stub, folder structure.
- [x] 2. Parser + tests (including property test for arbitrary text). _Requirements: N1_
- [x] 3. Sources: PyPI + OSV clients on top of Rotkit http with FakeHttp fixtures (record 4 real-looking JSON fixtures by hand: fresh package, abandoned package, vulnerable pinned version, yanked version). _Requirements: N2, N5_
- [x] 4. Scoring weights + detector + proposals; table-driven tests for each signal and a monotonicity property. _Requirements: N3, N4_
- [x] 5. replacements.json (verified entries only) + lookup tests. _Requirements: 2.4, 3.5_
- [x] 6. CLI wrapper `necropip` + end-to-end test on `tests/fixtures/messy_requirements.txt` producing JSON and HTML. _Requirements: 4.2_
- [x] 7. App README: install, usage, example output screenshot description, safety notes.
- [ ] 8. (stretch, only if Gate C is reached early) Paste-box web demo with Streamlit under `apps/necropip/web/` following N6 and security rule 8.
