# Necropip CLI Commands

## To Try Necropip on messy_requirements.txt

After installing: `pip install -e apps/necropip/`

### 1. Text output (default)
```bash
necropip apps/necropip/tests/fixtures/
```

### 2. JSON output
```bash
necropip apps/necropip/tests/fixtures/ --format json --out report.json
cat report.json
```

### 3. HTML output (graveyard report)
```bash
necropip apps/necropip/tests/fixtures/ --format html --out report.html
# Open report.html in a browser
```

### 4. With specific fail threshold
```bash
# Fail only on "dead" (75+)
necropip apps/necropip/tests/fixtures/ --fail-on dead

# Fail on "decaying" or higher (50+)
necropip apps/necropip/tests/fixtures/ --fail-on decaying
```

### 5. List registered detectors
```bash
rotkit list
# Should show:
#   example
#   necropip
```

### 6. Direct rotkit command (equivalent)
```bash
rotkit scan necropip apps/necropip/tests/fixtures/ --format json --out report.json
```

## Run Tests

```bash
# All necropip tests
pytest apps/necropip/tests/ -v

# Parse tests only
pytest apps/necropip/tests/test_parse.py -v

# E2E test only
pytest apps/necropip/tests/test_e2e.py -v
```

## Expected Output

For `apps/necropip/tests/fixtures/messy_requirements.txt`:

The file contains:
- **pycrypto==2.6.1** → Dead (abandoned)
- **nose==1.3.7** → Dead (abandoned, inactive classifier)
- **mock==3.0.5** → Aging (stdlib available)
- **enum34==1.1.6** → Fresh (stdlib available)
- **futures==3.3.0** → Fresh (stdlib available)
- **unittest2==1.1.0** → Fresh (stdlib available)
- **requests==2.25.1** → Aging (outdated)
- **django==2.2.28** → Aging (outdated)
- **pytest==6.2.5** → Fresh (current)
- **httpx>=0.25.0** → Fresh (current)
- **packaging>=23.0** → Fresh (current)

**Text output summary:**
- 2 findings at Dead severity (rot_score 75–100)
- 3 findings at Aging severity (rot_score 25–49)
- 6 findings at Fresh severity (rot_score 0–24)

**Exit code:**
- 1 (failure) if any finding >= --fail-on threshold
- 0 (success) otherwise

## Troubleshooting

### "necropip: command not found"
Make sure to install first:
```bash
pip install -e apps/necropip/
```

### "ModuleNotFoundError: No module named 'necropip'"
Add apps/necropip/src to PYTHONPATH:
```bash
export PYTHONPATH="apps/necropip/src:$PYTHONPATH"
```

### Tests fail with import errors
Make sure rotkit is installed first:
```bash
pip install -e .
pip install -e apps/necropip/
```
