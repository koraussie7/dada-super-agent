# k3s Crashed/Orphaned Pod Cleanup

## Context

110 server (p2p) had **1,511 opencode-web pods** in `ContainerStatusUnknown` state after a deployment with excessive replicas (default opencode-web k3s deployment created thousands of pods). The pods consumed significant resources and polluted `kubectl get pods` output.

## Cleanup Procedure

### Step 1: Delete the Deployment (Critical — do this FIRST)

```bash
# This stops the replicaset from recreating pods
kubectl delete deployment -n <namespace> <deployment-name>
# e.g., kubectl delete deployment -n default opencode-web
```

**Why this order matters**: If you delete individual pods first, the deployment's replicaset controller immediately recreates them. You'd be in an infinite loop. Always kill the deployment or scale to 0 first.

### Step 2: Force-Delete Remaining Pods

```bash
# Delete all pods in the namespace (fast bulk delete)
kubectl delete pods -n <namespace> --all --force --grace-period=0
```

### Step 3: Clean Up ReplicaSets

```bash
# Orphaned ReplicaSets from the deleted deployment
kubectl delete replicaset -n <namespace> -l app=<app-name>
```

### Step 4: Verify

```bash
kubectl get pods -n <namespace> | grep <pattern> | wc -l
# Should be 0
```

## Alternative: Scale to Zero (Safer)

If you're not sure you want to DELETE the deployment permanently, scale to 0 first:

```bash
kubectl scale deployment/<name> -n <namespace> --replicas=0
# Wait for all pods to terminate
# Then decide: delete permanently or scale back up
kubectl delete deployment/<name> -n <namespace>   # If deleting
kubectl scale deployment/<name> -n <namespace> --replicas=2  # If scaling back
```

## Prevention

- Set `spec.replicas` explicitly in deployment manifests (don't rely on defaults)
- For opencode-web: add `--replicas=2` to the install command or manifest
- Consider `HorizontalPodAutoscaler` for production workloads that need HA
- Monitor pod count with: `kubectl get pods -A | wc -l`

## Commands Used in This Session

```bash
# Actual commands used to fix the 110 server
k3s kubectl delete deployment -n default opencode-web
k3s kubectl delete pods -n default --all --force --grace-period=0
```
