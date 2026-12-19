# SQL case study: A callback list teams can act on

**Problem.** Call exports count events, but a callback list needs one row per person. Multiple misses can create duplicate work, and a successful contact before a new miss should not close that new miss.

**Approach.** In SQLite, rank inbound misses by caller and keep the latest one. Exclude it only if the caller was reached after that miss and by the reporting cutoff. Use the latest miss’s queue for routing. A failed outbound attempt does not close it.

| Scenario in the fictional data | Result |
| --- | --- |
| Two inbound misses, last in Booking | One Booking callback |
| A missed call followed by a successful contact | No callback |
| A successful contact followed by a new miss | One callback for the new miss |
| Outbound attempt with no answer | Callback remains open |
| Same timestamp, later source sequence for successful contact | No callback |
| Successful contact occurs after the reporting cutoff | Open in the earlier snapshot; closed in the later snapshot |

**Demo result at 10:00 UTC:** 15 input rows including one exact replay, 14 unique events, 8 inbound misses and **4 open callbacks** across three fictional queues. These figures are illustrative, not production impact or measured savings.

**Reproduce it.** From this folder, run `python demo.py` (Python 3; no external packages). The demo compares the query output with expected rows, checks ingestion-order independence, detects conflicting duplicates and tests the cutoff. The SQL, fictional events and expected output are included in this folder.

**Assumptions.** UTC timestamps use one format. A reliable source event sequence breaks ties. In production, confirm the identity scope, available call history and which dispositions mean the caller was actually reached.

This is a synthetic portfolio demonstration. No employer code, customer records or production figures are included.
