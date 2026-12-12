# Milvus

The stack currently uses:

```text
Milvus: 2.6.24
etcd:   3.5.25
MinIO:  RELEASE.2024-12-18T13-15-44Z
```

Milvus runs in standalone mode using Woodpecker as its message queue.

The Milvus services use health checks so dependent Ermes services can wait until Milvus is ready.

For example:

```yaml
depends_on:
  standalone:
    condition: service_healthy
```
