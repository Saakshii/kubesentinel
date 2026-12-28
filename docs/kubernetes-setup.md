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

The backend uses the official Kubernetes Python client and read-only list/get operations. If kubeconfig loading or ordinary discovery permissions fail, it automatically falls back to demo mode and reports the fallback reason.

Metrics are not inferred: pod CPU and memory values remain unavailable unless a metrics source is implemented in a later phase.
