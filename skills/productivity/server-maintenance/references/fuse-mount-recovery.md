# FUSE Mount Transport Endpoint Recovery

## [Errno 107] — Transport endpoint is not connected

When a FUSE mount (rclone, s3fs, rustfs) breaks, the mount point remains in `mount` output but every operation fails with:

```
[Errno 107] Transport endpoint is not connected
```

The rclone/s3fs process may still be running but its kernel-level communication channel is severed.

## Diagnostic Sequence

```bash
ls /path/to/mount/ 2>&1                      # → "Transport endpoint is not connected"
mount | grep fuse | grep <mountpoint>         # Still shows as mounted
curl -s --connect-timeout 5 http://host:port/ # Check if remote storage is reachable
fusermount -uz /path/to/mount                # Force-unmount (-z handles dead transport)
umount -l /path/to/mount                     # Alternative: lazy unmount
mount | grep <mountpoint> || echo "OK"       # Verify unmount succeeded
```

## Cascading Daemon Failure Loops

A broken FUSE mount can cause undetected failure cascades in any daemon that touches the mount path. Multiple worker threads each catch exceptions and increment failure counters silently.

**Observed pattern:** A Python worker with 3 independent loops (file_monitor, download_check, cleanup) all hit `[Errno 107]` on every tick — ~19 failures/hour, 68,500+ total with 0 completions.

**Diagnostic signs:**
- Static failure counter (completed=0, failed=68K+)
- Logs show repetitive `[Errno 107]`
- Daemon appears healthy but achieves nothing

**Fix priority:**
1. Unmount broken FUSE mount first (breaks failure loop immediately)
2. Verify daemon logs show clean heartbeats
3. Fix remote storage (start MinIO/rclone)
4. Remount once remote is confirmed available

## Pitfalls

- `fusermount -uz` does NOT require the rclone process to be alive
- After lazy unmount, the target becomes an empty regular directory
- Docker containers accessing the FUSE path also hit the same transport error
- Don't attempt `rclone mount --daemon` if the remote endpoint is down — it hangs
