"""Plays one move of the shared maze. The issue title is the only input, and only four exact titles count."""
import json, os
import draw
MOVES = {"maze: up": (0, -1), "maze: down": (0, 1), "maze: left": (-1, 0), "maze: right": (1, 0)}
P = draw.ROOT / "scripts" / "maze.json"
NEW = dict(pos=list(draw.START), trail=[], moves=0)

s = json.loads(P.read_text()) if P.exists() else dict(NEW, solved=0)
d = MOVES.get(os.environ.get("TITLE", "").strip().lower())
if d:
    if tuple(s["pos"]) == draw.GOAL: s = dict(NEW, solved=s["solved"])
    x, y = s["pos"][0] + d[0], s["pos"][1] + d[1]
    if draw.MAZE[y][x] == "#": say = "That's a wall. The agent stayed where it was."
    else:
        if s["pos"] not in s["trail"]: s["trail"].append(s["pos"])
        s["pos"] = [x, y]; s["moves"] += 1; say = "Moved. Thanks for playing!"
        if (x, y) == draw.GOAL: s["solved"] += 1; say = "You reached the flag! The next move starts a new round."
    P.write_text(json.dumps(s))
else: say = "That isn't a move I know."
draw.maze(s)
if os.environ.get("GITHUB_OUTPUT"):
    with open(os.environ["GITHUB_OUTPUT"], "a") as f: f.write(f"say={say}\n")
print(say)
