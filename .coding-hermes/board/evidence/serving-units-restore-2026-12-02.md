# Serving-surface outage and restore — ops tick task-router-ops-2026-12-02-18-47-16

Host: kara (nvme0n1p2). Repo: /home/kara/task-router (canonical, the tree the systemd
--user units run). Published base at fire start: origin/main 97b3cdc276eb.
Row annotated: RELEASE-2026-11-08-001 (serving stale / listener surface), stays pending.

## Finding: all four serving units stopped at one instant, two listeners dead for ~2 days

Before-state (measured this fire, 2026-12-02T19:09Z–19:15Z, before any mutation):

    systemctl --user show -p Result -p InactiveEnterTimestamp -p ExecMainExitTimestamp
      task-router-server        Result=success   InactiveEnter=Mon 2026-11-30 07:45:22 -05
      task-router-web           Result=success   InactiveEnter=Mon 2026-11-30 07:45:22 -05
      task-router-api-tailnet   Result=exit-code InactiveEnter=Mon 2026-11-30 07:45:21 -05
      task-router-proxy-tailnet Result=exit-code InactiveEnter=Mon 2026-11-30 07:45:21 -05

    ss -ltn | grep -E ':(9092|9093|9391)\b'
      LISTEN 127.0.0.1:9391          (classified proxy, still up)
      -- nothing on 9092, nothing on 9093 --

    curl -sS -m5 http://127.0.0.1:9092/health
      curl: (7) Failed to connect to 127.0.0.1 port 9092 after 0 ms: Could not connect to server
      9092_http=000

Attribution, bounded to what was measured: the four units entered inactive inside the same
two seconds on 2026-11-30 07:45:21-22; two report Result=success (clean exit, no failure) and
two exit-code 1. A coincident clean exit of every unit is the shape of an explicit
`systemctl --user stop` sweep, not of four independent crashes; Restart=on-failure therefore
did not relaunch them and Restart=always (web) does not relaunch a stop. The journal for the
units had already rotated ("-- No entries --"), so the stopping command itself is not
recoverable from this host and is reported as UNATTRIBUTED rather than guessed. The
classified proxy (:9391) was brought back by hand at 2026-11-30 12:07:18
(pid 3183405, elapsed 2-02:05 at measurement); :9092 and :9093 were never brought back.

Consequence measured, not inferred: the read-only API's /metrics surface
(TR-377: :9092 and :9391 carry the five delivery-critical metric families) was absent from
:9092 for ~2 days, so that Prometheus scrape target answered nothing while the row
RELEASE-2026-11-08-001 kept its 9092 acceptance arm unmeasurable.

## Boot proof before touching a unit

Serving the candidate build on a spare port first, then killing it, so the restore is a proven
boot and not a "see if it helps" restart:

    /usr/bin/python3 scripts/router_server.py --mode read-only --host 127.0.0.1 --port 19092
    curl http://127.0.0.1:19092/health
      {"status":"ok", ..., "stale":false,
       "code":{"loaded_commit":"97b3cdc276eb","repo_commit":"97b3cdc276eb",
               "loaded_source_sha":"5d598490e59c9d23","live_source_sha":"5d598490e59c9d23"}}
    kill 2057680; ss -ltn | grep -c ':19092'  -> 0

`make restart-router` was deliberately NOT run: it does `git pull --ff-only` in the shared
canonical tree (which a sibling PM lane is actively committing to) and is known to abort at
step 2/4 on the SCHED-PERF-006 sidecar pin (TR-1000976681059247). The Makefile's own printed
operator fallback for this host is the per-unit systemctl command, which is what was used.

## Restore (three starts, no restart of a live listener)

    systemctl --user start task-router-server.service        -> active
    systemctl --user start task-router-api-tailnet.service   -> active
    systemctl --user start task-router-proxy-tailnet.service -> active
    systemctl --user start task-router-web.service           -> active

Note: :9391 (task-router-proxy.service) was NOT restarted. It is a live serving process and a
sibling task-router-foreman tick was in flight on this project; no restart of a live listener
was performed for that reason. Its health therefore still carries the flag-only staleness
described below.

## After-state (2026-12-02T19:33:10Z)

    task-router-server active=active      task-router-api-tailnet active=active
    task-router-web active=active         task-router-proxy active=active
    task-router-proxy-tailnet active=active

    LISTEN 127.0.0.1:9092   LISTEN 100.97.236.14:9092
    LISTEN 127.0.0.1:9391   LISTEN 100.97.236.14:9391
    LISTEN 127.0.0.1:9093

    GET :9092/health -> {"status":"ok","commit":"97b3cdc276eb","stale":false,
      "code":{"loaded_commit":"97b3cdc276eb","repo_commit":"97b3cdc276eb",
              "loaded_source_sha":"5d598490e59c9d23","live_source_sha":"5d598490e59c9d23",
              "stale":false,"loaded_at":"2026-12-02T19:25:09+00:00"}}

    GET :9391/health -> {"status":"ok","commit":"182224f196d3","stale":true,
      "code":{"loaded_commit":"182224f196d3","repo_commit":"97b3cdc276eb",
              "loaded_source_sha":"5d598490e59c9d23","live_source_sha":"5d598490e59c9d23",
              "stale":true}}

    GET :9093/  -> http=200
    /metrics: 127.0.0.1:9092 200 | 127.0.0.1:9391 200 |
              100.97.236.14:9092 200 | 100.97.236.14:9391 200

## Arm-by-arm grade against RELEASE-2026-11-08-001's acceptance

1. Both listeners return code.stale=false with loaded_commit == repo_commit — PARTLY MET.
   :9092 now reports stale=false, loaded_commit == repo_commit == 97b3cdc276eb (restore).
   :9391 still reports stale=true (loaded_commit 182224f196d3 vs repo_commit 97b3cdc276eb)
   although its loaded_source_sha == live_source_sha — flag-only staleness, i.e. the loaded
   source bytes match disk and only the commit id lags. Not restarted this fire (live
   listener + in-flight sibling foreman tick).
2. Restart named with mechanism and pid change — MET for the restored units: systemd --user
   per-unit start, documented fallback printed by `make restart-router`; :9092 listener pid
   changed from none to the new ExecMainPID and the unit's ExecMainStartTimestamp moved from
   2026-11-30 04:18:18 to 2026-12-02 19:25:09.
3. A consumer ACTS on stale:true / a persistent outage — UNMET. Nothing noticed a two-day
   listener outage; no watchdog restarted it or filed a row. This is the same open half TR-255
   left, now with a liveness face as well as a staleness face.
4. :9093 router_web.py either gains the staleness surface or is declared exempt — UNMET.
   :9093 is restored (http=200) but still exposes no staleness self-report (/health is not
   served by it); the exemption-or-implement decision is still owed.

Row stays pending on arms 1 (:9391 flag), 3 and 4.
