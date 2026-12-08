"""
This program should implement an Atomic Registry using the event interface.
It is mainly based on 'trace_ping_pong.py' from examples.
"""

import pathlib
from collections.abc import Callable

import simpy
from simpy_ds.schedule import load_delay_schedule

TRACES_DIR = pathlib.Path(__file__).resolve().parents[1] / "traces"

from simpy_ds import Message
from simpy_ds.events import EventNetwork, EventProcess
from simpy_ds.trace import OutputTrace, TraceOperation, load_trace_from_command_line


WRITE = "WRITE"
ACK_WRITE = "ACK_WRITE"

READ = "READ"
ACK_READ = "ACK_READ"

WRITER_ID = "p0"


class WriterReaderProcess(EventProcess):
    """A process that reads or writes (only one can really write)."""

    def __init__(self,
            pid: str,
            network: EventNetwork,
            output: OutputTrace,
    ) -> None:
        super().__init__(pid, network)
        self.output = output
        self.reg = 0
        self.wsn = 0
        self.reqsn = 0

        # Store for a reqsn the answer_count, highest_wsn, associated_value and the callback to call after a majority of response
        self.pending_read: dict[int, tuple[int, int, int, Callable[[int, int], None]]] = {}
        # Store for a wsn the answer_count and the callback to call after a majority of response
        self.pending_write: dict[int, tuple[int, Callable[[], None]]] = {}

    def handle_message(self, message: Message) -> None:
        if message.tag == WRITE:
            m_wsn, m_val = message.payload

            # We update the registry if needed
            if m_wsn > self.wsn:
                self.wsn = m_wsn
                self.reg = m_val

            # We reply with the same wsn so it knows that the response is for this message
            self.send(message.src, m_wsn, tag=ACK_WRITE)
        elif message.tag == ACK_WRITE:
            m_wsn = message.payload
            if m_wsn not in self.pending_write:
                return

            answer_count, on_complete = self.pending_write.pop(m_wsn)
            answer_count = answer_count + 1
            answer_needed = (len(self.network.nodes) + 1) // 2
            if answer_count < answer_needed:
                self.pending_write[m_wsn] = (answer_count, on_complete)
            else:
                on_complete()
        elif message.tag == READ:
            rsn = message.payload
            # We reply with our value
            self.send(message.src, (rsn, self.wsn, self.reg), tag=ACK_READ)
        elif message.tag == ACK_READ:
            m_rsn, m_wsn, m_val = message.payload
            if m_rsn not in self.pending_read:
                return

            answer_count, highest_wsn, val, on_complete = self.pending_read.pop(m_rsn)

            # Update read value if needed
            if m_wsn > highest_wsn:
                val = m_val
                highest_wsn = m_wsn

            # Wait for more answers or complete
            answer_count = answer_count + 1
            answer_needed = (len(self.network.nodes) + 1) // 2
            if answer_count < answer_needed:
                self.pending_read[m_rsn] = (answer_count, highest_wsn, val, on_complete)
            else:
                on_complete(highest_wsn, val)

    def write(self, val, on_complete: Callable[[], None]):
        # We check if the node can write
        if self.pid != WRITER_ID:
            on_complete()
            return

        self.wsn = self.wsn + 1
        self.reg = val
        self.pending_write[self.wsn] = (0, on_complete)
        self.broadcast((self.wsn, val), tag=WRITE)

    def read(self, on_complete: Callable[[int], None]):
        self.reqsn = self.reqsn + 1
        self.pending_read[self.reqsn] = (0, 0, 0, lambda highest_msw, val: self._read_lambda(highest_msw, val, on_complete))
        self.broadcast(self.reqsn, tag=READ)

    def _read_lambda(self, highest_msw, val, on_complete):
        # Should be called after reading a value to write it again and complete the callback
        self.output.record(self.pid, "READ reply", val)
        self.pending_write[highest_msw] = (0, lambda: on_complete(val))
        self.broadcast((highest_msw, val), tag=WRITE)


def run_trace(
    env: simpy.Environment,
    processes: dict[str, WriterReaderProcess],
    traces: dict[str, list[TraceOperation]],
    output: OutputTrace,
) -> None:
    """ Executes the trace """
    def schedule_action(pid: str, trace: list[TraceOperation], index: int) -> None:
        if index == len(trace):
            return

        delay, operation, value = trace[index]
        if operation == WRITE:
            if value is None:
                raise ValueError("WRITE operation must be used with a value")

            timer = env.timeout(delay)
            timer.callbacks.append(
                lambda _event: invoke_write(pid, trace, index, value)
            )
        elif operation == READ:
            if value is not None:
                raise ValueError("READ operation can't handle a value")

            timer = env.timeout(delay)
            timer.callbacks.append(
                lambda _event: invoke_read(pid, trace, index)
            )
        else:
            raise ValueError(f"trace contain '{operation!r}' which is an invalid operation")

    def invoke_write(
            pid: str,
            trace: list[TraceOperation],
            index: int,
            value: str,
    ) -> None:
        output.record(pid, "WRITE invocation", value)

        def complete() -> None:
            output.record(pid, "WRITE end")
            schedule_action(pid, trace, index + 1)

        processes[pid].write(value, complete)

    def invoke_read(
            pid: str,
            trace: list[TraceOperation],
            index: int
    ) -> None:
        output.record(pid, "READ invocation")

        # PROS : with event interface, we can use the returned value here
        def complete(val) -> None:
            output.record(pid, "READ end", val)
            schedule_action(pid, trace, index + 1)

        processes[pid].read(complete)

    for pid, trace in traces.items():
        schedule_action(pid, trace, 0)


def main() -> None:
    traces, output_path = load_trace_from_command_line(
        "atomic-registry-event-output.trace",
        TRACES_DIR / "registry.trace",
    )
    if WRITER_ID not in traces:
        raise ValueError(f"trace has no writer section: {WRITER_ID!r}")

    env = simpy.Environment()
    schedule_path = TRACES_DIR / "registry_delays.network.trace"
    network = EventNetwork(env, delay=load_delay_schedule(schedule_path))
    output = OutputTrace(env)

    processes = {
        pid: WriterReaderProcess(pid, network, output) for pid in traces
    }

    run_trace(env, processes, traces, output)
    env.run()
    output.write_to(output_path)


if __name__ == "__main__":
    main()