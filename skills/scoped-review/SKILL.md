---
name: Scoped review
description: Verify a proposed change against a locked test.
positive_triggers: ["verify a patch", "review a change"]
near_miss_triggers: ["retrieve a document", "refund a charge"]
---
Record the failing observation. Apply the smallest permitted change and rerun the same immutable check. Attach the scoped diff.
