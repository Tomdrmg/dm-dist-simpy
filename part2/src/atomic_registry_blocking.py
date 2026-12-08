"""
This program should implement an Atomic Registry using the blocking interface.
It is mainly based on 'trace_ping_pong.py' from examples.
"""

import pathlib

import simpy

TRACES_DIR = pathlib.Path(__file__).resolve().parents[1] / "traces"

from simpy_ds.blocking import Network, Process
from simpy_ds.schedule import load_delay_schedule
from simpy_ds.trace import OutputTrace, TraceOperation, load_trace_from_command_line


WRITE = "WRITE"
ACK_WRITE = "ACK_WRITE"

READ = "READ"
ACK_READ = "ACK_READ"

WRITER_ID = "p0"


class WriterReaderProcess(Process):
    """A process that reads or writes (only one can really write)."""

    def __init__(self,
            pid: str,
            network: Network,
            output: OutputTrace,
    ) -> None:
        super().__init__(pid, network)
        self.output = output
        self.reg = 0
        self.wsn = 0
        self.reqsn = 0

    def write(self, val):
        # We check if the node can write
        if self.pid != WRITER_ID:
            return

        self.wsn = self.wsn + 1
        self.reg = val
        wsn = self.wsn # we make a copy in case there is two actions (should be impossible)
        self.broadcast((wsn, val), tag=WRITE)

        answer_count = 0
        answer_needed = (len(self.network.nodes) + 1) // 2

        # We wait until we got a majority of response
        while answer_count < answer_needed:
            yield self.recv(lambda message: message.tag == ACK_WRITE and message.payload == wsn)
            answer_count = answer_count + 1

    def wait_write(self):
        while True:
            message = yield self.recv(lambda message: message.tag == WRITE)
            m_wsn, m_val = message.payload

            # We update the registry if needed
            if m_wsn > self.wsn:
                self.output.record(self.pid, "WRITE APPLIED", f"{m_wsn} : {m_val}")
                self.wsn = m_wsn
                self.reg = m_val

            # We reply with the same wsn so it knows that the response is for this message
            self.send(message.src, m_wsn, tag=ACK_WRITE)

    def read(self):
        self.reqsn = self.reqsn + 1
        rsn = self.reqsn # same, we make a copy
        self.broadcast(rsn, tag=READ)

        answer_count = 0
        answer_needed = (len(self.network.nodes) + 1) // 2
        highest_msw = -1
        val = None

        answers = []

        # We want a majority of answer and we keep the latest value associated with the highest msw
        while answer_count < answer_needed:
            message = yield self.recv(lambda message: message.tag == ACK_READ and message.payload[0] == rsn)
            _, m_wsn, m_val = message.payload

            answers.append(message.src)
            answer_count = answer_count + 1
            if highest_msw < m_wsn:
                highest_msw = m_wsn
                val = m_val

        self.output.record(self.pid, "READ reply", f"{val} from {answers}")

        self.broadcast((highest_msw, val), tag=WRITE)

        answer_count = 0
        answer_needed = (len(self.network.nodes) + 1) // 2

        # We write the value before returning
        while answer_count < answer_needed:
            yield self.recv(lambda message: message.tag == ACK_WRITE and message.payload == highest_msw)
            answer_count = answer_count + 1

        return val


    def wait_read(self):
        while True:
            message = yield self.recv(lambda message: message.tag == READ)
            rsn = message.payload

            # We reply with our value
            self.send(message.src, (rsn, self.wsn, self.reg), tag=ACK_READ)


def run_trace(
    env: simpy.Environment,
    processes: dict[str, WriterReaderProcess],
    traces: dict[str, list[TraceOperation]],
    output: OutputTrace,
) -> None:
    """ Executes the trace """
    def run_process(pid: str, trace: list[TraceOperation]):
        process = processes[pid]
        for delay, operation, value in trace:
            if operation == WRITE:
                if value is None:
                    raise ValueError("WRITE operation must be used with a value")

                yield env.timeout(delay)
                output.record(pid, "WRITE invocation", value)
                yield env.process(process.write(value))
                output.record(pid, "WRITE end")
            elif operation == READ:
                if value is not None:
                    raise ValueError("READ operation can't handle a value")

                yield env.timeout(delay)
                output.record(pid, "READ invocation")
                yield env.process(process.read())
                output.record(pid, "READ end")
            else:
                raise ValueError(f"trace contain '{operation!r}' which is an invalid operation")

    for pid, trace in traces.items():
        env.process(run_process(pid, trace))


def main() -> None:
    traces, output_path = load_trace_from_command_line(
        "atomic-registry-output.trace",
        TRACES_DIR / "registry.trace",
    )
    if WRITER_ID not in traces:
        raise ValueError(f"trace has no writer section: {WRITER_ID!r}")

    env = simpy.Environment()
    schedule_path = TRACES_DIR / "registry_delays.network.trace"
    network = Network(env, delay=load_delay_schedule(schedule_path))
    output = OutputTrace(env)

    processes = {
        pid: WriterReaderProcess(pid, network, output) for pid in traces
    }

    for process in processes.values():
        env.process(process.wait_write())
        env.process(process.wait_read())

    run_trace(env, processes, traces, output)
    env.run()
    output.write_to(output_path)


if __name__ == "__main__":
    main()