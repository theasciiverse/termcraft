#!/usr/bin/env python3
"""Records asciiverse/termcraft.cast, the catalog preview, at 100x30
(hub/RECORDING.md): the start of Lantern Run in the Overview view. Walks the
broken trail, drops into the shaft and climbs out, digs through the ruins'
cover with the pickaxe and fights the two zombie guards with the sword, then
opens the inventory and the Wide view and quits.

The fight is played by watching the screen: zombies are found by their teal
shirts, skeletons by their bone colour, the player by the blue shirt, and the
sword is held down on the nearest one (a swing lands on any game tick the
button is down). An unrecorded first run creates the world and sets the
difficulty to Easy, so the guards do not win; everything happens in a
throwaway home.

Needs asciinema 3.x and pyte (pip install pyte). Usage, from the repo root
after cargo build --release: python3 asciiverse/record-preview.py [bindir]"""
import fcntl, os, pty, select, shutil, struct, sys, tempfile, termios, threading, time
import pyte

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
bindir = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else f"{root}/target/release")
COLS, ROWS = 100, 30
home = tempfile.mkdtemp(prefix="termcraft-preview-")
env = dict(os.environ, TERM="xterm-256color", COLORTERM="truecolor", LANG="C.UTF-8",
           HOME=home, XDG_DATA_HOME=f"{home}/.local/share", USER="player", LOGNAME="player",
           PATH=f"{bindir}:{os.environ['PATH']}")
for k in ("KITTY_WINDOW_ID", "WEZTERM_PANE", "TERM_PROGRAM", "VTE_VERSION", "WT_SESSION", "TMUX"):
    env.pop(k, None)

def spawn(argv):
    pid, fd = pty.fork()
    if pid == 0:
        os.execvpe(argv[0], argv, env)
    fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack("HHHH", ROWS, COLS, 0, 0))
    return pid, fd

# Setup, not recorded: create Lantern Run and step the difficulty from
# Normal through Hard and Peaceful to Easy, then save and quit before moving.
spid, sfd = spawn(["termcraft", "trial"])
def drain(t):
    end = time.time() + t
    while time.time() < end:
        if select.select([sfd], [], [], 0.05)[0]:
            try: os.read(sfd, 65536)
            except OSError: return
for keys, t in [(b"", 3), (b" ", 1.5), (b"o", 0.8), (b"\r", 0.4), (b"\r", 0.4), (b"\r", 0.4),
                (b"\x1b", 0.8), (b"q", 3)]:
    if keys: os.write(sfd, keys)
    drain(t)
os.waitpid(spid, 0)

pid, fd = spawn(["asciinema", "rec", "--overwrite", "-q", "-i", "2",
                 "--capture-env", "TERM,COLORTERM,LANG", "--title", "Termcraft",
                 "-c", "termcraft trial", f"{root}/asciiverse/termcraft.cast"])
screen = pyte.Screen(COLS, ROWS)
stream = pyte.ByteStream(screen)
lock = threading.Lock()
alive = [True]

def pump():
    while alive[0]:
        if select.select([fd], [], [], 0.01)[0]:
            try: data = os.read(fd, 65536)
            except OSError: alive[0] = False; return
            with lock: stream.feed(data)
threading.Thread(target=pump, daemon=True).start()

def send(b): os.write(fd, b if isinstance(b, bytes) else b.encode())
def wait(s): time.sleep(s)
def text(y):
    with lock: return screen.display[y]
def hold(keys, secs, hz=30):
    end = time.time() + secs
    while time.time() < end: send(keys); time.sleep(1 / hz)
def mouse(code, x, y, up=False):
    """SGR mouse at 0-based cell (x, y): 0 left button, 32 drag, 35 move."""
    send(f"\x1b[<{code};{x + 1};{y + 1}{'m' if up else 'M'}")
def hold_mouse(x, y, secs):
    mouse(35, x, y); mouse(0, x, y)
    end = time.time() + secs
    while time.time() < end: mouse(32, x, y); time.sleep(0.05)
    mouse(0, x, y, up=True)

def rgb(c):
    try: return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4)) if len(c) == 6 else None
    except ValueError: return None
def grid():
    """(top, bottom) colour of every cell of the half-block picture."""
    with lock:
        g = []
        for y in range(ROWS):
            row = []
            for x in range(COLS):
                c = screen.buffer[y][x]
                fg, bg = rgb(c.fg), rgb(c.bg)
                row.append((fg, bg) if c.data == "▀" else (bg, fg) if c.data == "▄" else (bg, bg))
            g.append(row)
        return g

def is_zombie(p):
    return p and p[1] > p[0] + 18 and abs(p[1] - p[2]) < 14 and p[1] > 55
def is_skeleton(p):
    return p and 140 < p[0] < 225 and 14 <= p[0] - p[1] <= 30 and 55 <= p[0] - p[2] <= 85
def is_player(p):
    return p and p[2] > p[0] + 35 and p[2] > p[1] + 18 and p[2] > 80

def find(pred, cols=range(COLS)):
    """Matching cells in the play area, skipping the HUD panel at top right."""
    g = grid()
    return [(x, y) for y in range(8, 26) for x in cols for half in (0, 1)
            if not (x >= 76 and y < 13) and pred(g[y][x][half])]
def player():
    pts = find(is_player, range(38, 62))
    if not pts: return None
    xs = sorted(p[0] for p in pts); ys = sorted(p[1] for p in pts)
    return xs[len(xs) // 2], ys[len(ys) // 2]
def enemies():
    out = []
    for x, y in sorted(find(is_zombie) + find(is_skeleton)):
        for c in out:
            if abs(c[-1][0] - x) <= 3: c.append((x, y)); break
        else: out.append([(x, y)])
    res = []
    for c in out:
        if len(c) >= 3:
            xs = [p[0] for p in c]; ys = [p[1] for p in c]
            res.append(((min(xs) + max(xs)) // 2, (min(ys) + max(ys)) // 2))
    return res

def scenery():
    g = grid()
    return tuple(g[y][x] for y in (8, 12, 23) for x in range(0, 40, 3))
def walk(key, state):
    """One step; three steps that leave the scenery still mean a wall: dig."""
    before = scenery()
    hold(key, 0.12)
    state["stalls"] = state["stalls"] + 1 if scenery() == before else 0
    if state["stalls"] >= 3:
        p = player()
        if p:
            side = 3 if key == "d" else -4
            send("3"); wait(0.05)
            hold_mouse(p[0] + side, p[1] - 1, 0.9)
            hold_mouse(p[0] + side, p[1] + 1, 0.9)
            send("1")
        state["stalls"] = 0

def fight(limit):
    """Until two guards are down: hold the sword on the nearest enemy."""
    end = time.time() + limit
    state = {"stalls": 0}
    down = False; direction = "d"
    while time.time() < end:
        if "Guards" not in text(2) or "Guards 2/3" in text(2): break
        p = player()
        if not p: wait(0.05); continue
        es = enemies()
        if es:
            ex, ey = min(es, key=lambda e: abs(e[0] - p[0]))
            dx = ex - p[0]
            direction = "d" if dx > 0 else "a"
            if abs(dx) <= 10:
                if down: mouse(32, ex, ey)
                else: mouse(35, ex, ey); mouse(0, ex, ey); down = True
                if abs(dx) > 5: send(direction)
            else:
                if down: mouse(0, ex, ey, up=True); down = False
                walk(direction, state)
        else:
            if down: mouse(0, *p, up=True); down = False
            walk(direction, state)
        wait(0.04)
    if down: mouse(0, 50, 15, up=True)

wait(2.2); send(" "); wait(1.2)            # title screen
send("\x1bOS"); wait(0.6)                  # F4: Overview
hold("d", 2.3)
send(" "); hold("d", 0.85)                 # into the shaft
hold("w", 1.2)                             # up the ladder
hold("d", 1.6)                             # to the ruins' first cover
px, py = player()
send("3"); wait(0.1)                       # pickaxe through the cover
hold_mouse(px + 3, py - 1, 1.0)
hold_mouse(px + 3, py + 1, 1.0)
send("1")
fight(22)
outcome = text(2)[:60].split("·")[-1].strip(" ▀")
wait(1.0)
send("e"); wait(3.5)                       # inventory and recipe book
send("\x1b"); wait(0.8)
send("\x1bOS"); wait(2.5)                  # Wide
send("\x1bOS"); wait(0.5)
send("q"); wait(1.5)                       # save and quit
for _ in range(50):
    if os.waitpid(pid, os.WNOHANG)[0]: break
    time.sleep(0.2)
alive[0] = False
shutil.rmtree(home, ignore_errors=True)
# The fight differs from take to take; keep a take that reached Guards 2/3.
print(f"recorded asciiverse/termcraft.cast: {outcome}")
