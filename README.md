# Single-writer, multi-reader registers

Implement a single-writer, multi-reader register simulator using SimPy-DS.
Use the pseudocode covered in our lectures.

There is one designated writer. Every process stores a replica of the register
and may invoke `read`. A `write` invoked by any other process must do nothing.

## What to implement

Implement the following four programs:

1. An atomic register with the blocking SimPy-DS interface.
2. An atomic register with the event-based SimPy-DS interface.
3. A regular register with the blocking interface.
4. A regular register with the event-based interface.

Use sequence numbers. Because there is only one writer, you do not need
Lamport timestamps or a preliminary query phase for writes.

The atomic and regular implementations should differ only in the read
operation: the atomic reader writes its selected value back to a quorum; the
regular reader returns after its query phase.

## Traces

Drive your simulations from operation traces. A trace has one section per
process and records the delay between the end of one local operation and the
invocation of the next one.

Use the generic helpers provided by SimPy-DS:

```python
from simpy_ds.trace import OutputTrace, load_trace_from_command_line
from simpy_ds.schedule import load_delay_schedule
```

The SimPy-DS repository includes examples to study before starting:

```text
examples/blocking/trace_ping_pong.py
examples/events/trace_ping_pong.py
examples/traces/ping_pong.trace
examples/traces/ping_pong_delays.network.trace
```

The operation trace describes process invocations. The optional network trace
describes deterministic delays using only send time, source, destination, and
delay. It does not know about register messages or register state.

Write your own operation traces and, where useful, network traces. Your output
trace should record operation invocations and completions in global simulated
time order. Include the value returned by every completed read.

## Two parts

- The first part consists of implementing the two register types and one or
  more operation traces that showcase their behaviour. Write a short document
  discussing the pros and cons of the blocking and event-based programming
  models, and which one you prefer and why.

- The second part consists of defining an operation trace and a network trace
  that produce different output traces for the atomic and regular registers.
  Construct a new–old inversion in the regular register: a read returns a
  newer value and a later non-overlapping read returns an older one. Explain
  why the corresponding atomic-register execution does not produce that
  result.

## What to hand in

Submit:

### For part 1

- the four implementations;
- the operation traces and any network traces you used;
- the output traces produced by your programs;
- the short document discussing the pros and cons of the two programming models.

### For part 2

- the operation trace;
- the network trace;
- the output traces for the atomic and regular registers;
- a short explanation of why the atomic and regular registers have different
  observable behaviour, and why the particular network trace is needed.

It is sufficient to demonstrate Part 2 with one programming interface. You
may run the same scenario with the other interface as a consistency check.

## Groups and submission

You may complete this exercise in groups of up to three students. Email me the
members of your group no later than Friday, November 27. Use subject "[ENS-AlgoDist26-27-groups]" and send your email to davide.frey@inria.fr.

Submit your work in an online GitHub repository. The repository must either be
public or grant access to my GitHub account, `dfrey`. All commits to the
repository must be made no later than Tuesday, December 8. In all send an email with the link to davide.frey@inria.fr with subject "[ENS-AlgoDist26-27-project]". 

At the lecture on December 10, every group member is expected to be present
and to present the group's work.

If you have any questions, you can email me at davide.frey@inria.fr with subject "[ENS-AlgoDist26-27-project-question]". 

## Setup

From this folder:

```bash
python -m pip install -r requirements.txt
```

Use Python 3.10 or later.

## Browse the SimPy-DS examples

The installed package does not include the example programs. To browse the
matching source version, clone the SimPy-DS repository and check out the
release tag:

```bash
git clone https://gitlab.inria.fr/dfrey/simpy-ds.git
cd simpy-ds
git checkout v0.1.3
```

The trace-driven ping-pong examples are then under `examples/blocking/` and
`examples/events/`.
