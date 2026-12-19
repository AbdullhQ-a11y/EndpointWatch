# EndpointWatch 1.0

A Windows endpoint monitor for local SOC training. Compare snapshots, trace a change to its previous value and export an investigation. Written in Python and browser JavaScript with no external packages.

[Sample investigation PDF](incident.pdf) · [Arabic walkthrough](GUIDE-AR.md)

## Investigate a synthetic case

Open the dashboard in **Demo**. The timestamps below are UTC. No scripts, processes or registry entries are created by the simulation.

| Time | Observation | What to check |
| --- | --- | --- |
| 09:14:05 | policy.ini fingerprint changes | Compare with the approved configuration. |
| 09:14:10 | update.ps1 appears | Review the publisher and file origin. |
| 09:14:15 | ExampleAgent appears under PID 4210 | Identify the new process. |
| 09:14:20 | PID 4210 has an established TCP connection | Check the destination against approved services. |
| 09:14:25 | A new user startup entry appears | Verify whether an approved installation explains the sequence. |

Select **Processes** and search for 4210. Then select **TCP** and search for the same PID. The timeline suggests a relationship. A PID may be reused and timing alone does not establish causation.

## Run on Windows

Extract the complete project. With Python 3.10+ installed, double-click **Start.cmd** or run:

~~~powershell
py -3 server.py
~~~

Keep the terminal open. If needed, copy the URL after Ready into Edge or Chrome. Stop the service with Ctrl+C. No administrator prompt is required. The default monitored location is WatchFolder beside the source code. To choose another existing test folder:

~~~powershell
py -3 server.py --folder "C:\Lab\EndpointSamples"
~~~

## What live mode measures

Click **Start live** to establish a baseline. A new snapshot is requested about five seconds after each scan finishes. **Pause** stops polling in this tab. The session keeps its baseline and the latest 500 changes in memory until the server exits. Changes during a pause may appear on resume.

| Source | Observation | Limits |
| --- | --- | --- |
| Files | SHA-256 of regular files directly inside the chosen folder | No recursion. 500 directory entries, 8 MiB per file, 64 MiB total. |
| Processes | Process ID and image name from Get-Process | Short-lived processes can be missed. The collector itself may appear. |
| TCP | Listening and established TCP endpoints and PIDs from netstat | No packet capture, UDP or historical connections. English status labels expected. |
| Startup | Entry name and SHA-256 of its value in user and machine Run and RunOnce keys | Default registry view only. No raw startup commands in the report. |

Startup changes receive **High** priority. File removals and selected executable or script extensions receive **Medium**. Remaining events are **Info**. These rules prioritize review and can flag normal updates. An unavailable source keeps its previous baseline. Excluded or unreadable files pause comparison for that folder until a complete scan succeeds.

## Reporting and privacy

The loopback dashboard has no user authentication. Use a trusted single-user machine. Live results can contain filenames, IPs, process names and startup labels. **Export JSON** saves the full current snapshot and timeline. **Print / PDF** prints the visible filtered view. Keep private reports out of public repositories. The sample PDF uses generated data only.

## Verification

Run **py -3 -m unittest -v**. Tests cover file creation, same-size edits, removal, inaccessible sources, bounded history, TCP parsing, synthetic alerts, and local HTTP access checks. Windows desktop testing covered all four collectors and a temporary file lifecycle. No real startup settings were changed.

This is a polling-based learning project. It does not block activity, quarantine files or claim full endpoint detection coverage.

