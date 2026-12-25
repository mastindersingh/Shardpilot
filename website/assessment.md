# ShardPilot | Diagnostic snapshot

Read-only assessment. Thresholds are screening heuristics; one sample does not establish sustained pressure, root cause or savings.

Cluster health: yellow

| Severity | Evidence | Recommended review |
|---|---|---|
| HIGH | Cluster reports yellow health | Investigate replica allocation, tier capacity and allocation rules. |
| HIGH | 12 unassigned shards | Review allocation explain in an approved maintenance workflow. |
| HIGH | node-01: 92% disk usage | Check configured disk watermarks, retention and tier capacity; avoid automatic deletion. |
| MEDIUM | 6.2 GiB average across 480 shards | Inspect per-index distribution, rollover and retention; validate workload before changing shard strategy. |
| MEDIUM | node-01: 83% heap usage | Inspect sustained JVM pressure, GC and workload; confirm trends before resizing. |
| MEDIUM | node-01: 184 cumulative write rejections | Compare against a later sample to establish rejection rate; counters reset on restart. |
| MEDIUM | node-02: 88% cpu usage | Correlate sustained CPU usage with indexing, query and merge workloads. |

No changes were made. Customer approval, historical trends and workload testing are required before remediation.
