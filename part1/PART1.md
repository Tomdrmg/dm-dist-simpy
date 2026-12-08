# Part 1
## Implementations

---

The four implementations are available in the `src` subdirectory, they are paired with their output traces.

Then, the test trace is stored in the `traces` subdirectory.

> These implementations are mainly based on the [ping pong (event)](https://gitlab.inria.fr/dfrey/simpy-ds/-/blob/main/examples/events/trace_ping_pong.py) and [ping pong (blocking)](https://gitlab.inria.fr/dfrey/simpy-ds/-/blob/main/examples/blocking/trace_ping_pong.py) example.

## Pros and cons

---

| Criteria | Blocking | Events |
|-------------|----------|--------|
| Wasted Time | The thread cannot do anything until the other threads answered. | The thread can execute other request while waiting to be more efficient. |
| Returned value | The value is returned at the same line as the function call. | The value is returned later, in a callback. So it's harder to know when. Nevertheless, callback allow to return values through other threads.|
| Conception | It is easier to write a linear execution flows but it can be difficult to wait and process concurrent answers. | It is easier to define what should happen next and to process answers, but callback chains are harder to read for a human being. |
| Debugging | It seems easier to debug this program, we can better follow the execution and errors. | It is harder to establish the execution path and even more if we add a retry system in case of errors. |
| Extensibility | A function (or a set of following functions) handles the request so we can't easily create a new handler where only one part changes. | We can use the same methods with different callback to reuse the logic without editing the previous ones. |
