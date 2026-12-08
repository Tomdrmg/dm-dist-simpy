# Part 2

## Implementation

---

We use the blocking variant of the previous part with the network delay trace and more debug trace to follow :
- when a process apply a received write
- which processes are used while reading

## Output traces

---

The output traces are available in the `src` subdirectory. We can see that in the atomic one, both reads returned `1`, but that in the regular one, we have a new/old inversion.

We can verify that this is a new/old inversion, the second read starts after the end of the first one. However, the first read returns the new value while the second one returns the old value.

## Explanation

---

This new/old inversion doesn't occur in the atomic registry program because when the first process read the `1`, it will wait until a majority of processes wrote the `1' before completing the read. 

Thus, since more than half of the processes stores the new value or a newer one, a read that starts after the end of this one can't read an older value.

To show this new/old inversion, the particular network trace was needed to delay answers from `p0` and `p1`, so `p2` used the responses of `p3`, `p4` and `p5` that stored the old value at this time because of some other delays in the write process of `p0`.

## Verification

---

You can find the same executions with the event-based registries in the `verification` subfolder (and their output traces).

We get the same conclusion.
