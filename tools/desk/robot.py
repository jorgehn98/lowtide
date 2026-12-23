#!/usr/bin/env python3
"""Drives the isolated desktop of desk.sh: moves the pointer, clicks, types and takes screenshots.

usage: robot.py DESK_DIR COMMAND...
  move X Y | click [left|right|middle] | key CODE | scroll DY | wait SECONDS
  shot FILE.png (every screen) | screen FILE.png (the one under the pointer, at its own density)
Commands run in order, e.g.  robot.py /tmp/desk move 800 500 click wait 0.3 shot /tmp/a.png
"""

import json, os, re, socket, struct, subprocess, sys, time

BUTTONS = {"left": 0x110, "right": 0x111, "middle": 0x112}


def desk_env(root):
    env = dict(os.environ)
    with open(os.path.join(root, "env")) as f:
        for key, value in re.findall(r"(\w+)=(\S+)", f.read()):
            env[key] = value.replace("\\", "")
    return env


class Wayland:
    """Just enough of the wire protocol to reach KWin's fake input."""

    def __init__(self, env):
        self.sock = socket.socket(socket.AF_UNIX)
        self.sock.connect(os.path.join(env["XDG_RUNTIME_DIR"], env["WAYLAND_DISPLAY"]))
        self.next_id = 2
        registry = self.new_id()
        self.send(1, 1, struct.pack("<I", registry))
        name, version = self.find(registry, "org_kde_kwin_fake_input")
        self.input = self.new_id()
        interface = b"org_kde_kwin_fake_input\0"
        self.send(
            registry,
            0,
            struct.pack("<II", name, len(interface))
            + interface
            + b"\0" * (-len(interface) % 4)
            + struct.pack("<II", min(version, 5), self.input),
        )
        self.send(self.input, 0, self.text("robot") + self.text("tests"))
        self.sync()

    def new_id(self):
        self.next_id += 1
        return self.next_id - 1

    @staticmethod
    def text(s):
        raw = s.encode() + b"\0"
        return struct.pack("<I", len(raw)) + raw + b"\0" * (-len(raw) % 4)

    def send(self, obj, opcode, body=b""):
        self.sock.sendall(
            struct.pack("<II", obj, (len(body) + 8) << 16 | opcode) + body
        )

    def events(self):
        def exactly(n):
            data = b""
            while len(data) < n:
                chunk = self.sock.recv(n - len(data))
                if not chunk:
                    raise SystemExit("the compositor closed the connection")
                data += chunk
            return data

        while True:
            obj, head = struct.unpack("<II", exactly(8))
            yield obj, head & 0xFFFF, exactly((head >> 16) - 8)

    def find(self, registry, wanted):
        for obj, opcode, body in self.events():
            if obj == registry and opcode == 0:
                name, size = struct.unpack_from("<II", body)
                if body[8 : 8 + size - 1].decode() == wanted:
                    return name, struct.unpack_from("<I", body, len(body) - 4)[0]

    def sync(self):
        done = self.new_id()
        self.send(1, 0, struct.pack("<I", done))
        for obj, opcode, body in self.events():
            if obj == 1 and opcode == 0:
                raise SystemExit("protocol error: %r" % body[8:])
            if obj == done:
                return

    def move(self, x, y):
        self.send(self.input, 9, struct.pack("<ii", int(x * 256), int(y * 256)))
        self.sync()

    def click(self, button):
        for state in (1, 0):
            self.send(self.input, 2, struct.pack("<II", button, state))
            self.sync()
            time.sleep(0.03)

    def key(self, code):
        for state in (1, 0):
            self.send(self.input, 10, struct.pack("<II", code, state))
            self.sync()

    def scroll(self, dy):
        self.send(self.input, 3, struct.pack("<Ii", 0, int(dy * 256)))
        self.sync()


def shot(env, path, what):
    subprocess.run(
        ["spectacle", "-b", "-n", what, "-o", os.path.abspath(path)],
        env=env,
        check=True,
        timeout=30,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


def main():
    env = desk_env(sys.argv[1])
    env["QT_QPA_PLATFORM"] = "wayland"
    robot, args = Wayland(env), sys.argv[2:]
    while args:
        command = args.pop(0)
        if command == "move":
            robot.move(float(args.pop(0)), float(args.pop(0)))
        elif command == "click":
            robot.click(
                BUTTONS[args.pop(0)] if args and args[0] in BUTTONS else BUTTONS["left"]
            )
        elif command == "key":
            robot.key(int(args.pop(0)))
        elif command == "scroll":
            robot.scroll(float(args.pop(0)))
        elif command == "wait":
            time.sleep(float(args.pop(0)))
        elif command == "shot":
            shot(env, args.pop(0), "-f")
        elif command == "screen":
            shot(env, args.pop(0), "-m")
        else:
            raise SystemExit("unknown command: " + command)


main()
