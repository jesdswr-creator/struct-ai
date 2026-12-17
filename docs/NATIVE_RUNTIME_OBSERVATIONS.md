# Native OpenSees runtime observation — Linux test environment

This is a **runtime limitation**, not an engineering finding or a claim about the Windows
bundle. In the local Linux/Python 3.11 test environment, the pinned OpenSeesPy 3.7.1.2
native library created a process-owned TCP listener bound to `0.0.0.0` on a dynamic port
when imported. An isolated control process that imported the library, inspected its own
`/proc` sockets, called `wipe()` and exited without a connection returned exit code 0.
In a second disposable process, sending an HTTP request from loopback to that listener
produced the same `socksm.c` `hdr.pkt_type` assertion during `MPI_Finalize` and exit code 1.
This demonstrates one way to reproduce the assertion; it does **not** prove the cause of
every previous intermittent abort. The MPI listener is not an application HTTP service.

Binding/advertisement environment settings tried for the pinned library did not remove or
restrict that listener in this environment. `none` and `shm` network-module settings caused
MPI initialization failure and are not recommended. No general mitigation is claimed. Avoid
exposing or probing native solver processes on untrusted networks. Process isolation is not
a security sandbox; direct in-process solver use can terminate the hosting Python process.
The experimental frame worker requires a clean child exit before publishing a result, but
that software check is not a firewall or a substitute for an independently reviewed runtime.

Two local station test runs printed passing pytest assertions but then hit this native abort;
their nonzero exit codes mean **the runs failed**, not passed. The serial one-shot rerun
exited 0. The controlled injection above reproduced the same assertion, but we did not capture
a packet from the actual failed test runs, so their precise cause remains unproven. Future
checks must preserve process exit codes and not count an internal `PASS` alone.
During development of the manual-combination and lateral increments, another pre-offset
run printed **85 passed** and then exited **1** with the same MPI-finalization assertion;
that run also failed as a process. Its cause was not captured. After the offset and
integrity changes, the 101-test focused suite exited 0, as did the source frame smoke;
these later successes do not prove the cause or remove the listener concern. A later
multi-case maximum-bound probe first failed from a test-harness JSON serialization error
and then showed the same native shutdown assertion; it was not a pass and its shutdown
cause was not captured. A corrected serial one-shot probe subsequently exited 0, which
also does not establish a mitigation. During the later relative-translation work, another
maximum-bound smoke printed its output but exited 1 with the same MPI assertion after a
background-process tool detected a solver listener. No packet capture established the cause,
so this was a failed run. A subsequent serial one-shot worker/translation smoke exited 0;
that does not remove the listener concern.

A further disposable Linux probe found that importing OpenSees in a fresh user/network
namespace with loopback **down** failed MPI initialization (exit 15). Bringing up that
namespace's loopback and setting `MPIR_CVAR_CH3_INTERFACE_HOSTNAME=127.0.0.1` let a
simple import/wipe exit 0, but the process still owned an `0.0.0.0` listener **inside**
the isolated namespace. This sandbox permits unprivileged user/network namespaces; many
machines or policies do not, and Windows is different. The application does not create
such a namespace, and this probe is not a deployable mitigation, a security assessment,
or proof of what caused the earlier failed test runs.

The later restricted Linux headless test environment also lacks normal GL/EGL libraries.
Its offscreen Qt tests used scratch abort-on-use GL/EGL stubs and temporary dependency bridges;
any supplementary frozen test built there is a non-distributable test fixture, not evidence
that real graphics, Linux deployment or a user machine works. No stub or bridge belongs in a
Windows bundle.

Windows uses a different pinned native package (`openseespywin`), and these Linux findings do
not establish whether or how it listens. The Windows bundle is tested only on the GitHub-hosted
runner; neither network exposure nor an independent clean-machine security assessment has
been completed for it.
