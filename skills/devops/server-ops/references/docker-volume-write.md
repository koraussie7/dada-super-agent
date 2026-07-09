# Writing Config to Docker Named Volumes

When a Docker Compose service uses named volumes (not bind mounts), editing config files on the host at the compose project path does NOT affect the container. The container reads from the Docker volume, which is independent.

## Symptom

Editing `config/phantom.yaml` in the compose project directory has no effect on the running container. The container still shows old config values.

## Root Cause

The `docker-compose.yml` uses:
```yaml
volumes:
  - phantom_config:/app/config    # named volume, not host path
```

Named volumes are managed by Docker and stored at `/var/lib/docker/volumes/<volume_name>/_data/`. Host-side file changes at the compose project root are ignored.

## Fix: Write Directly to the Docker Volume

```bash
# 1. Write file to volume using an ephemeral Alpine container
docker run --rm -v <VOLUME_NAME>:/data alpine sh -c 'cat <<EOF > /data/<target_file>
... file content ...
EOF'

# 2. Verify the write
docker run --rm -v <VOLUME_NAME>:/data alpine cat /data/<target_file>
```

### Example (Phantom config)
```bash
docker run --rm -v phantom_phantom_config:/data alpine sh -c 'cat <<EOF > /data/phantom.yaml
name: phantom-225
port: 3100
model: deepseek-v4-flash
EOF'
```

## Alternative: docker cp (Unreliable for Volumes)

`docker cp` writes to the container's writable layer, NOT to the underlying named volume. After a `docker compose down` / `docker compose up`, the change is lost. Only use `docker cp` for transient edits during debugging.

## Pitfalls

- **Container must NOT be running while writing to volume** — technically works but risks race conditions if the app reads config at startup
- **Volume names are project-prefixed**: `docker-compose` names volumes as `<project>_<volume>` (e.g., `phantom_phantom_config`)
- **File permissions**: Alpine containers write as root. If the app runs as non-root, may need `chown`:
  ```bash
  docker run --rm -v <VOLUME>:/data alpine sh -c 'chown 999:999 /data/phantom.yaml'
  ```
- **Full recreation needed**: After volume changes, run `docker compose up -d` (NOT `docker compose restart`) to ensure the container sees the new file
- **EOF heredoc caveat**: Use `'EOF'` (single-quoted delimiter) to prevent shell expansion of `${}` in YAML content
