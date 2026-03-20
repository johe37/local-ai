# Kubernetes Deployments

A Deployment provides declarative updates for Pods and ReplicaSets. It's the recommended way to manage stateless applications in Kubernetes.

## What is a Deployment?

A Deployment:
- Manages a set of identical Pods
- Ensures a specified number of Pod replicas are running at all times
- Provides rolling updates and rollbacks
- Auto-repairs failed Pods
- Allows easy scaling of applications

## Deployment Workflow

1. You define a Deployment specification
2. The Deployment controller creates a ReplicaSet
3. The ReplicaSet controller creates and manages Pods
4. Kubernetes ensures the desired number of Pods are always running

## Deployment YAML Example

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: nginx-deployment
  labels:
    app: nginx
spec:
  replicas: 3
  selector:
    matchLabels:
      app: nginx
  template:
    metadata:
      labels:
        app: nginx
    spec:
      containers:
      - name: nginx
        image: nginx:1.14.2
        ports:
        - containerPort: 80
        livenessProbe:
          httpGet:
            path: /
            port: 80
          initialDelaySeconds: 15
          periodSeconds: 20
```

## Updating Deployments

### Rolling Update (Default)
- Gradually replaces old Pods with new ones
- Ensures zero downtime
- Can be configured with `maxSurge` and `maxUnavailable`

### Rollback
If a new version has issues, you can rollback to a previous version:
```bash
kubectl rollout undo deployment/nginx-deployment
```

## Scaling Deployments

Scale the number of replicas:
```bash
kubectl scale deployment nginx-deployment --replicas=5
```

## Health Checks

### Liveness Probe
Restarts the container if it's unhealthy.

### Readiness Probe
Determines if the Pod should receive traffic.

### Startup Probe
Waits for the application to start before other probes begin.
