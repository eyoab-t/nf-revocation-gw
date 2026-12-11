# nf-revocation-gw

Adwa CTF live-container challenge: **Ticket #011 — "Our gateway can't tell our admin from a stranger."**

## Rewritten challenge story

> **Ticket #011 — "Our gateway can't tell our admin from a stranger."**
>
> Nightfall's revocation gateway (`nf-revocation-gw`) stores its blocklist and its admin allowlist under a compact row key derived from each device serial. StorageConstraint™ said the full serials were too large for the fleet row cache, so the gateway kept only the derived key.
>
> We published the gateway's exported dump (`handout/revocation_dump.json`) for peer review. The dump's `storage_note` documents the exact key derivation, and a calibration row is included so reviewers can reproduce it. Every revoked row still carries its serial for audit; the admin allowlist row's serial was redacted at export time, leaving only its row key.
>
> The gateway answers `GET http://<chall-host>:8095/check?serial=<decimal>`. Convince it you're the senior ops build signer.

This version keeps the real hint in the handout (`storage_note` + calibration row) instead of spelling out the truncation, the bit length, or the collision strategy in the story.

## What is in this repo

| Path | Purpose |
|---|---|
| `app.py` | Flask gateway. Serves `/check`, `/health`, `/`, and the published handout. |
| `handout/revocation_dump.json` | The published dump with revoked rows, the admin row, and the calibration row. |
| `Dockerfile` | Non-root live-container image listening on `0.0.0.0:8095`. |
| `requirements.txt` | Python dependencies. |
| `.github/workflows/publish-ghcr.yml` | Builds and pushes the image to GHCR using `GITHUB_TOKEN`. |

## Dynamic flag handling

The app reads the flag at request time from, in order:

1. `FLAG`
2. `ADWA_FLAG`
3. `CHALLENGE_FLAG`
4. `FLAG_PATH`, if set
5. `/flag`
6. `/app/flag.txt`

If none is present, it returns a clearly non-production placeholder:

```text
AdwaCTF{local_test_flag_not_injected}
```

No real flag is baked into the image. The handout, the admin hash, and the revoked rows are static; only the flag changes per player/team.

## Local build and run

```bash
docker build -t nf-revocation-gw .
docker run --rm -p 8095:8095 \
  -e FLAG='AdwaCTF{local_test_flag}' \
  nf-revocation-gw
```

Verify the calibration row:

```bash
python3 -c 'import hashlib; print(hashlib.sha256(b"734003").hexdigest()[:6])'
# e9e1de

curl 'http://localhost:8095/check?serial=734003'
```

The handout is available at:

```text
http://localhost:8095/revocation_dump.json
http://localhost:8095/handout/revocation_dump.json
```

## Publish to GHCR

The workflow at `.github/workflows/publish-ghcr.yml` pushes:

```text
ghcr.io/<owner>/nf-revocation-gw
```

It uses the repository-scoped `GITHUB_TOKEN` with `packages: write`, so no personal access token is required for a normal same-repository push. If your organization restricts package creation, or if you want to push from a different repository, use a PAT with `write:packages` and adjust the login step.

After the first successful push, check the package visibility. GHCR packages are private by default. Either make the package public or give the Adwa platform pull credentials:

```text
GitHub → Packages → nf-revocation-gw → Package settings → Change visibility
```

## Notes for the platform

- The container binds `0.0.0.0:8095` and declares `EXPOSE 8095`.
- It runs as an unprivileged user.
- It does not need outbound network access.
- It does not need privileged mode, sudo, or extra capabilities.
- The app reads the flag from environment or file at request time, so either injection mode works.
