"""64-Maze Blitz solver.

Reads the batch file in /input/<id>.in and writes one answer per maze
to /output/<id>.out: the minimum number of 4-directional steps from S
to E, or -1 when E cannot be reached.

Two search engines, picked per maze while it runs:

* Bitboard BFS.  A maze becomes one Python big integer, one bit per
  cell, with the newline ending each row kept as a wall bit so that
  left/right shifts can never wrap into the neighbouring row.  The
  search grows a whole frontier layer at a time from both S and E
  with a few big-integer shifts and masks.  The visited sets of the
  two sides are disjoint before every expansion, so the first layer
  that touches the other side's frontier proves the exact distance
  (the touching cell must lie on that frontier: a touch deeper inside
  the other visited set would imply a shorter path than the disjoint
  invariant allows).  If a frontier dies, the maze is unreachable --
  walled-pocket mazes end in a few layers, when the pocket side
  exhausts itself.

* Cell BFS.  In serpentine and perfect mazes the frontier stays one
  or two cells wide for thousands of layers, and each bitboard layer
  still costs as much as the whole grid is wide.  When both frontiers
  are at most 3 cells at two checks 16 layers apart (starting at
  layer 48), the maze is corridor-shaped, so the search restarts as a
  plain per-cell bidirectional BFS over a bytearray state grid, whose
  cost follows the corridor length instead of the grid area.  The
  restart discards at most ~80 bitboard layers; the sustained-small
  test keeps room-and-door mazes, whose frontier only dips at a door,
  on the bitboard engine.
"""

from os import listdir

# Open cells ('.', 'S', 'E') become the ASCII digit '1'; walls and the
# row-ending newlines become '0'.  int(chunk, 2) then parses a whole
# maze into a bitmask in one C-level pass, first cell most significant,
# so right/down neighbours are right-shifts below.
_BITS = bytes(49 if byte in (46, 83, 69) else 48 for byte in range(256))

# For the cell engine: wall/newline = 1, open = 0; the two searches
# then mark their visited cells 2 and 3 in the same bytearray.
_STATE = bytes(1 if byte in (35, 10) else 0 for byte in range(256))


def _cell_search(chunk, width):
    """Bidirectional per-cell BFS over one maze chunk (rows + LF)."""
    # One padding row of walls at each end makes every neighbour index
    # of a real cell valid, so the inner loop needs no bounds checks;
    # the newline column already blocks left/right wrap.
    state = bytearray(b"\x01" * width + chunk.translate(_STATE) + b"\x01" * width)
    start = chunk.find(b"S") + width
    goal = chunk.find(b"E") + width
    state[start] = 2
    state[goal] = 3
    frontier_a = [start]
    frontier_b = [goal]
    dist_a = 0
    dist_b = 0
    while frontier_a and frontier_b:
        grown = []
        append = grown.append
        for pos in frontier_a:
            nxt = pos - 1
            mark = state[nxt]
            if mark == 0:
                state[nxt] = 2
                append(nxt)
            elif mark == 3:
                return dist_a + dist_b + 1
            nxt = pos + 1
            mark = state[nxt]
            if mark == 0:
                state[nxt] = 2
                append(nxt)
            elif mark == 3:
                return dist_a + dist_b + 1
            nxt = pos - width
            mark = state[nxt]
            if mark == 0:
                state[nxt] = 2
                append(nxt)
            elif mark == 3:
                return dist_a + dist_b + 1
            nxt = pos + width
            mark = state[nxt]
            if mark == 0:
                state[nxt] = 2
                append(nxt)
            elif mark == 3:
                return dist_a + dist_b + 1
        frontier_a = grown
        dist_a += 1
        if not frontier_a:
            break
        grown = []
        append = grown.append
        for pos in frontier_b:
            nxt = pos - 1
            mark = state[nxt]
            if mark == 0:
                state[nxt] = 3
                append(nxt)
            elif mark == 2:
                return dist_a + dist_b + 1
            nxt = pos + 1
            mark = state[nxt]
            if mark == 0:
                state[nxt] = 3
                append(nxt)
            elif mark == 2:
                return dist_a + dist_b + 1
            nxt = pos - width
            mark = state[nxt]
            if mark == 0:
                state[nxt] = 3
                append(nxt)
            elif mark == 2:
                return dist_a + dist_b + 1
            nxt = pos + width
            mark = state[nxt]
            if mark == 0:
                state[nxt] = 3
                append(nxt)
            elif mark == 2:
                return dist_a + dist_b + 1
        frontier_b = grown
        dist_b += 1
    return -1


def solve(data):
    """Return the answer text for one input batch (bytes)."""
    answers = []
    append = answers.append
    bits = _BITS
    pos = data.find(b"\n") + 1
    total = int(data[: pos - 1])
    for _ in range(total):
        end = data.find(b"\n", pos)
        space = data.find(b" ", pos, end)
        rows = int(data[pos:space])
        cols = int(data[space + 1 : end])
        pos = end + 1
        width = cols + 1  # cells plus the newline wall bit
        size = rows * width
        chunk = data[pos : pos + size]
        pos += size

        # free = open cells neither side has visited yet.  A new layer
        # is the frontier's dilation clipped to free; meeting the other
        # frontier inside the dilation ends the search.
        free = int(chunk.translate(bits), 2)
        frontier_a = 1 << (size - 1 - chunk.find(b"S"))
        frontier_b = 1 << (size - 1 - chunk.find(b"E"))
        free &= ~(frontier_a | frontier_b)
        dist_a = 0
        dist_b = 0
        answer = -1
        small_checks = 0
        next_check = 48
        while frontier_a and frontier_b:
            grown = (
                (frontier_a >> 1)
                | (frontier_a << 1)
                | (frontier_a >> width)
                | (frontier_a << width)
            )
            if grown & frontier_b:
                answer = dist_a + dist_b + 1
                break
            frontier_a = grown & free
            free ^= frontier_a
            dist_a += 1
            if not frontier_a:
                break
            grown = (
                (frontier_b >> 1)
                | (frontier_b << 1)
                | (frontier_b >> width)
                | (frontier_b << width)
            )
            if grown & frontier_a:
                answer = dist_a + dist_b + 1
                break
            frontier_b = grown & free
            free ^= frontier_b
            dist_b += 1
            if dist_a == next_check:
                next_check += 16
                if frontier_a.bit_count() <= 3 and frontier_b.bit_count() <= 3:
                    small_checks += 1
                    if small_checks == 2:
                        answer = _cell_search(chunk, width)
                        break
                else:
                    small_checks = 0
        append(str(answer))
    return "\n".join(answers) + "\n"


def main():
    name = [entry for entry in listdir("/input") if entry.endswith(".in")][0]
    with open("/input/" + name, "rb") as handle:
        data = handle.read()
    with open("/output/" + name[:-3] + ".out", "w") as handle:
        handle.write(solve(data))


if __name__ == "__main__":
    main()
