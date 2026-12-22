# Suggested workflow

1. Read the DUT interface and the acceptance rules in the prompt.
2. Build a scoreboard that updates only from pre-edge accepted read/write conditions.
3. Check flags and occupancy after every active clock edge.
4. Compare returned data against the oldest queued word before removing it.
5. Cover empty/full boundaries, simultaneous requests, reset during traffic, and pointer wraparound.
6. Add deterministic randomized traffic and meaningful SVA.
7. Run the testbench against the supplied DUT and confirm that intentional faulty variants are detected.
