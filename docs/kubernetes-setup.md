# Kubernetes Setup

## Demo mode

Demo mode is the default. It requires no kubeconfig or cluster credentials.

## Real Kubernetes mode

Set `DATA_MODE=real` to enable real discovery.

For a local kubeconfig:

```powershell
$env:DATA_MODE="real"
$env:KUBECONFIG_PATH="C:\Users\you\.kube\config"
$env:KUBE_CONTEXT="your-context"
```

For in-cluster execution:

```text
DATA_MODE=real
IN_CLUSTER=true
```

The backend uses the official Kubernetes Python client for read-only discovery. It reads node and pod usage from the Kubernetes Metrics API (`metrics.k8s.io`), typically provided by Metrics Server. Give the backend identity read access to the resources it lists, including Metrics API `nodes` and `pods`.

Verify that Metrics Server is available from the same cluster context used by the backend:

```powershell
kubectl top nodes
kubectl top pods -A
```

If these commands fail, the dashboard leaves usage values unavailable and the backend logs the Metrics API error; resource discovery remains available. In local development clusters such as Docker Desktop, Metrics Server may reject kubelet certificates that do not contain the node IP. `--kubelet-insecure-tls` can work around that specific issue locally, but disables certificate verification and must not be used in production.

Pod CPU and memory values represent summed live container usage, not configured requests or limits. Node usage is shown as a percentage of node capacity.
