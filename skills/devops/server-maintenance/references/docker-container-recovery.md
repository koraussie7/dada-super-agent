# Docker Container Recovery from Metadata

Reconstruct `docker run` commands when all containers are accidentally destroyed (crash, `docker compose down -v`, system reboot cascade) but volumes and data persist.

## When to Use

- `docker ps -a` shows "Exited" containers and you need to recreate them with the exact same config
- `docker compose down -v` accidentally affected other projects' containers
- Server crash killed all containers and you need to restore services from persisted volumes
- User says "자꾸 살아나" (keeps coming back) / "컨테이너 다 죽었어" / "서비스 살려줘"

## Workflow

### Step 1: Inspect Fallen Containers (Before They're Gone)

If the containers still exist (even in Exited state), extract their full config:

```bash
# Get all container names
docker ps -a --format '{{.Names}}'

# Dump full JSON for one container
docker inspect <container_name> | python3 -c "
import sys, json
d = json.load(sys.stdin)
c = d[0]
print('Name:', c['Name'].lstrip('/'))
print('Image:', c['Config']['Image'])
print('Ports:', json.dumps(c['HostConfig']['PortBindings'], indent=2))
print('Volumes:', json.dumps(c['Mounts'], indent=2))
print('Env:', json.dumps(c['Config'].get('Env', []), indent=2))
print('NetworkMode:', c['HostConfig']['NetworkMode'])
print('RestartPolicy:', json.dumps(c['HostConfig']['RestartPolicy'], indent=2))
print('Cmd:', c['Config'].get('Cmd'))
print('Labels:', json.dumps(c['Config'].get('Labels', {}), indent=2))
"
```

**Key fields to extract:**

| Field | Purpose |
|-------|---------|
| `Config.Image` | Which image to pull |
| `HostConfig.PortBindings` | Port mapping (host:container) |
| `Mounts` | Volume/bind mounts with Source and Destination |
| `Config.Env` | Environment variables |
| `HostConfig.NetworkMode` | `bridge`, `host`, or custom network |
| `HostConfig.RestartPolicy` | `always`, `unless-stopped`, `no` |
| `Config.Labels` | Docker Compose project/working_dir (for compose-managed containers) |

### Step 2: Reconstruct docker run Command

Use this template to build the run command:

```bash
docker run -d \
  --name <container_name> \
  --restart <policy> \
  --network <mode> \
  -p <host_port>:<container_port> \
  -e "ENV_VAR=value" \
  -v /host/path:/container/path \
  <image>:<tag>
```

**Special cases:**

- **`--network host`** — Don't use `-p` flags (container uses host networking directly)
- **Compose-managed containers** — Instead of reconstructing the run command, find the compose file from Labels (`com.docker.compose.project.config_files`) and use `docker compose up -d`
- **Multiple -p or -v** — Add one `-p`/`-v` per entry

### Step 3: Remove Old Container & Recreate

```bash
# The old (exited) container must be removed before recreating
docker rm <container_name>

# Recreate with the reconstructed command
docker run -d --name <container_name> ...
```

**⚠️ Pitfall:** `docker run` with the same name fails with "container name already in use" if the old container wasn't removed.

### Step 4: Verify

```bash
# Check it's running
docker ps --filter "name=<container_name>" --format '{{.Names}} {{.Status}}'

# Check port binding
ss -tlnp | grep <expected_port>

# For compose-managed: check the compose project
docker compose -p <project_name> ps
```

## Real Example: Full Recovery After Sentry Crash

This came from a real incident where `docker compose -p sentry-self-hosted down -v` cascaded into killing ALL containers on the server (synapse, shadowbox, watchtower, couchdb, dropshipping).

### 1. Synapse (Matrix)

```bash
# From inspect:
#   Image: matrixdotorg/synapse:latest
#   Ports: 8008/tcp → 0.0.0.0:8008
#   Mounts: /var/lib/synapse:/data
#   Restart: unless-stopped

docker rm synapse
docker run -d \
  --name synapse \
  --restart unless-stopped \
  -p 8008:8008 \
  -v /var/lib/synapse:/data \
  matrixdotorg/synapse:latest
```

### 2. Shadowbox (Outline VPN)

```bash
# From inspect:
#   Image: quay.io/outline/shadowbox:stable
#   NetworkMode: host
#   Env: SB_API_PORT=21170, SB_API_PREFIX=..., SB_CERTIFICATE_FILE=..., etc.
#   Mounts: /opt/outline/persisted-state:/opt/outline/persisted-state
#   Restart: always

docker rm shadowbox
docker run -d \
  --name shadowbox \
  --restart always \
  --network host \
  -v /opt/outline/persisted-state:/opt/outline/persisted-state \
  -e "SB_API_PORT=21170" \
  -e "SB_API_PREFIX=..." \
  -e "SB_CERTIFICATE_FILE=/opt/outline/persisted-state/shadowbox-selfsigned.crt" \
  -e "SB_PRIVATE_KEY_FILE=/opt/outline/persisted-state/shadowbox-selfsigned.key" \
  -e "SB_STATE_DIR=/opt/outline/persisted-state" \
  quay.io/outline/shadowbox:stable
```

### 3. Watchtower

```bash
# From inspect:
#   Image: nickfedor/watchtower
#   Cmd: ['--cleanup', '--label-enable', '--tlsverify', '--interval', '3600']
#   Mounts: /var/run/docker.sock:/var/run/docker.sock
#   Restart: always

docker rm watchtower
docker run -d \
  --name watchtower \
  --restart always \
  -v /var/run/docker.sock:/var/run/docker.sock \
  nickfedor/watchtower \
  --cleanup --label-enable --tlsverify --interval 3600
```

### 4. Compose-Managed: Dropshipping

```bash
# From inspect Labels:
#   com.docker.compose.project.config_files: /root/liberty-web/puter-apps/drop-shipping/docker-compose.yml
#   com.docker.compose.project.working_dir: /root/liberty-web/puter-apps/drop-shipping

cd /root/liberty-web/puter-apps/drop-shipping
docker compose up -d
```

### 5. Compose-Managed: Livesync (CouchDB)

```bash
# From inspect Labels:
#   com.docker.compose.project.config_files: /opt/livesync/docker-compose.yml
#   com.docker.compose.project.working_dir: /opt/livesync

cd /opt/livesync
docker compose up -d
```

## Key Docker Compose Labels

When a container was created by Docker Compose, `docker inspect` reveals these labels that tell you exactly how to restore it:

| Label | Value Example | How to Use |
|-------|---------------|------------|
| `com.docker.compose.project` | `drop-shipping` | `docker compose -p <project>` |
| `com.docker.compose.project.config_files` | `/root/path/docker-compose.yml` | Use this path directly |
| `com.docker.compose.project.working_dir` | `/root/working-dir` | `cd` here before `docker compose up` |
| `com.docker.compose.service` | `postgres` | Service name in the compose file |

## Pitfalls

- **Volumes persist, containers don't** — Data is safe in Docker volumes even after `docker compose down -v` removes the *named volumes*. Bind mounts (e.g., `-v /host/path:/container/path`) are always safe since they're host directories.
- **`docker compose down -v` only removes named volumes defined in the compose file** — It does NOT affect bind mounts or volumes from other compose projects.
- **Env vars with secrets** — `docker inspect` shows env var VALUES in plaintext. Handle this data carefully (it may contain API keys, DB passwords).
- **Container does not start after recreating** — The image might have updated between creation and recovery. Check if the old image tag still exists (`docker pull <image>`), or use `docker run` without `-d` first to see startup errors.
- **Port conflicts** — If the original container used port 8008, make sure no other container grabbed it while it was down. Check with `ss -tlnp | grep :8008`.
- **Networks** — Standalone containers on `bridge` network are fine. Containers on custom networks (e.g., `docker network create ...`) need the network recreated first.
