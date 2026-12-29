# Security and support

The latest 0.1.x release is supported. Use private vulnerability reporting on the hosting repository when available. Otherwise open a minimal request for a private contact with no details. Never post sensitive artifacts or logs.

The core library performs local static reads. It needs no credentials, child processes, elevated privileges or network access. Tests and selectors can include personal names or parameter values. Keep plans private. Use audit --limit 0 to omit test names from output. Failure text is discarded. XML processing rejects DTDs and entity declarations. Supply trusted plan files separately from contributor-generated reports. A coherent forged report or plan cannot establish what actually ran. The separate pytest demonstration explicitly executes bundled trusted tests.

Use a maintained Python runtime in a low-privilege job with memory, time and file limits. Only supply ordinary local files. The limits in the guide are operational bounds and do not replace process isolation. CI checks have read-only content access. Release writes are restricted to version tags in the maintainer namespace. Never check out unreviewed code in a privileged job.
