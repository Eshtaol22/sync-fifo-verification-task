# Local verification

All commands run from the project root in PowerShell.

Build the image:

```powershell
docker build -t sync-fifo-env .\verifier
```

Generate the reference answer and test three configurations:

```powershell
docker run --rm -v "${PWD}:/work" -w /work sync-fifo-env bash -c "python3 references/gold.py && ls -l /app/data/verif && make -f verifier/Makefile test-all"
```

Score an answer against deliberately broken FIFOs (local check, not the platform score):

```powershell
docker run --rm -v "${PWD}:/work" -w /work sync-fifo-env python3 verifier/report.py references/gold.py
docker run --rm -v "${PWD}:/work" -w /work sync-fifo-env python3 verifier/report.py references/naive_a.py
```
