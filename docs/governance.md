# Governance

Policies are executable Python/YAML checks, not prompts. The policy engine rejects dangerous commands, enforces configured autonomy, checks out-of-scope result files, and prevents an agent approving its own task. Autonomy levels L0-L4 are defined in the assignment; the prototype's most developed execution mode is L2.

Approvals are represented in run state and bound to the requested artifact version. A stale version is rejected. The Claude adapter is not restricted to an isolated tool allowlist in the current prototype and must not be used for governed production work.
