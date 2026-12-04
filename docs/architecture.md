# Architecture

`windowplan.plan` is a pure function with immutable result records. Application
adapters supply a trusted scheduling horizon and a complete set of fixed
commitments. Adapters can translate source records into windows and present the
result for review before their own calendar write.

1. Normalize aware timestamps to UTC. Intervals are half-open and durations are
   measured in elapsed time, including across clock changes.
2. Sort busy intervals, apply transition buffers, and subtract the union from the
   horizon. Busy intervals close to either horizon boundary can consume time
   inside it through their buffers.
3. Validate unique task identities and check the dependency graph for missing
   prerequisites and cycles.
4. Repeatedly select a ready task by earliest deadline, lowest numeric priority,
   then lexical task ID. A task without a deadline uses the horizon end for
   ordering and placement. Allocate whole minutes in the earliest available
   slots, subject to the maximum block size. Apply breaks within each free slot.
5. Return chronological blocks and outstanding work. A dependent task can run
   only after its prerequisites have been fully allocated, at or after their
   final block. A partially planned prerequisite blocks its dependents.

This is a greedy proposal and can leave work unscheduled even when an alternative
ordering would fit. The scheduler accepts caller-owned in-memory inputs. Hosts
that accept untrusted data should limit event and task counts and planning
horizons before calling it. It executes no callbacks, opens no files, and performs
no writes or notifications.
