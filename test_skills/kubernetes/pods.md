# Kubernetes Pods

Pods are the smallest deployable units in Kubernetes and the basic building blocks of any Kubernetes application.

## What is a Pod?

A Pod is a wrapper around one or more containers (usually Docker containers). Key characteristics:

- Pods are ephemeral - they can be created and destroyed dynamically
- A Pod typically runs a single container, but can contain multiple containers (sidecar pattern)
- Containers in a Pod share network namespace - they share the same IP address and can communicate via localhost
- Containers can share storage volumes
- Pods are usually managed by higher-level constructs like Deployments

## Pod Lifecycle

### Pending
The Pod has been created, but one or more container images are still being pulled or the containers haven't started yet.

### Running
The Pod is bound to a node and all containers have been created. At least one container is running or in the process of starting.

### Succeeded
All containers have completed successfully and won't restart.

### Failed
All containers have exited, and at least one exited with an error.

### Unknown
The state of the Pod couldn't be determined.

## Pod Definition

A typical Pod YAML definition:

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: my-pod
  labels:
    app: myapp
spec:
  containers:
  - name: my-container
    image: nginx:1.14
    ports:
    - containerPort: 80
    resources:
      requests:
        memory: "64Mi"
        cpu: "250m"
      limits:
        memory: "128Mi"
        cpu: "500m"
```

## Pod Networking

- Each Pod gets a unique IP address
- Containers within a Pod can communicate via localhost and port numbers
- Pods can communicate across the cluster using their IP addresses
- External traffic requires Services or Ingress controllers
