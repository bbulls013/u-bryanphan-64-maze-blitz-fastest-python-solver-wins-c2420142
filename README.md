# 64-Maze Blitz: Fastest Python Solver Wins

[![make.fun competition](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)
[![rank](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/bbulls013/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/rank.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)
[![reward](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/bbulls013/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/reward.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)

Entry for the make.fun bounty above: `main.py` (Python 3.13, standard
library only) reads a batch of up to 64 grid mazes from `/input/<id>.in`
and writes, one per line to `/output/<id>.out`, the minimum number of
4-directional steps from `S` to `E` in each maze, or `-1` when `E` is
unreachable.

## How it works

Two exact search engines, chosen per maze while it runs:

- **Bitboard BFS.** Each maze becomes a single Python big integer, one
  bit per cell; the newline ending each row stays in the layout as a
  wall bit, so left/right shifts can never wrap into the neighbouring
  row. The search expands a whole frontier layer at a time from both
  `S` and `E` with a handful of big-integer shifts and masks against a
  `free` mask of unvisited open cells. The two visited sets are
  disjoint before every expansion, so the first layer that touches the
  other side's frontier proves the exact shortest distance. A frontier
  that dies means unreachable — walled-pocket mazes finish in a few
  layers, when the pocket side exhausts itself.
- **Cell BFS for corridors.** In serpentine and perfect mazes the
  frontier stays one or two cells wide for thousands of layers while
  each bitboard layer still costs as much as the grid is wide. When
  both frontiers are at most 3 cells at two checks 16 layers apart
  (from layer 48 on), the search restarts as a per-cell bidirectional
  BFS over a bytearray state grid, whose cost follows the corridor
  length instead of the grid area. The sustained-small test keeps
  room-and-door mazes — whose frontier only dips at a door — on the
  bitboard engine.

Parsing is one `bytes.translate` plus `int(chunk, 2)` per maze, which
builds the whole bitmask in C.

## Local verification

- All three public examples (`ex1-brief`, `ex2-edges`, `p1-practice`)
  reproduce the reference outputs byte for byte through the real
  `/input` → `/output` file path; two runs are byte-identical.
- 3,000 random small mazes and 180 structured mazes (perfect, braided,
  serpentine, rooms-with-doors, dense random) match a brute-force
  deque BFS.
- Timings on this machine (solve only, best of 5): practice test
  ~8 ms; 17× 120×120 open grids ~16 ms; 17× 120×120 random 28%-wall
  ~9 ms; 17× 120×120 serpentine (answer 7,258) ~79 ms; 17× 119×119
  perfect mazes ~48 ms; walled-pocket unreachable ~1 ms. Each hidden
  test holds at most 250,000 cells under a 0.75 s cap, so every case
  finishes with a wide margin.
