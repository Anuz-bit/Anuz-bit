#!/usr/bin/env python3
"""A very small C interpreter for graphics.h programs. Standard library only.

Visitors' code never reaches a real compiler, a shell or Python's eval. It is read by
the parser below, which knows arithmetic, variables, if, for, while and the drawing
calls in DRAW, and nothing else. Work, shapes and code length are all capped.
"""
import math, random, re, zlib

MAX_CODE, MAX_STEPS, MAX_SHAPES = 900, 120_000, 1500
COLORS = ["BLACK", "BLUE", "GREEN", "CYAN", "RED", "MAGENTA", "BROWN", "LIGHTGRAY", "DARKGRAY", "LIGHTBLUE",
          "LIGHTGREEN", "LIGHTCYAN", "LIGHTRED", "LIGHTMAGENTA", "YELLOW", "WHITE"]
CONST = {c: i for i, c in enumerate(COLORS)} | {"DETECT": 0, "M_PI": math.pi, "PI": math.pi, "SOLID_FILL": 1, "SOLID_LINE": 0,
         "NORM_WIDTH": 1, "THICK_WIDTH": 3, "NULL": 0}
DRAW = {"putpixel": 3, "line": 4, "circle": 3, "rectangle": 4, "bar": 4, "ellipse": 6, "arc": 5, "fillellipse": 4,
        "moveto": 2, "lineto": 2, "linerel": 2, "setcolor": 1, "setfillstyle": 2, "setlinestyle": 3}
MATH = {"sin": 1, "cos": 1, "tan": 1, "sqrt": 1, "abs": 1, "fabs": 1, "floor": 1, "ceil": 1, "atan2": 2, "pow": 2,
        "rand": 0, "random": 1, "getmaxx": 0, "getmaxy": 0, "getmaxcolor": 0}
QUIET = {"getch", "closegraph", "cleardevice", "clrscr", "delay", "randomize", "srand"}
WORDS = {"outtextxy", "outtext", "printf", "puts", "cout"}
TOKEN = re.compile(r'(?P<nl>\n)|(?P<ws>[ \t\r]+|//[^\n]*)|(?P<num>\d+\.\d*|\.\d+|0[xX][0-9a-fA-F]+|\d+)[fFlLuU]?|(?P<id>[A-Za-z_]\w*)|(?P<str>"[^"\n]*"|\'[^\'\n]*\')'
                   r'|(?P<op>\+\+|--|<<|>>|[-+*/%<>=!]=|&&|\|\||[-+*/%<>=!(){};,?:&])|(?P<bad>.)', re.S)


class CompileError(Exception):
    def __init__(self, text, line=None):
        super().__init__(text)
        self.text, self.line = text, line


class Stop(Exception):
    """return, break or continue."""


def tokens(code):
    code = re.sub(r"/\*.*?\*/", lambda m: "\n" * m[0].count("\n"), code, flags=re.S)
    code = re.sub(r"^[ \t]*#[^\n]*", "", code, flags=re.M)
    code = re.sub(r"\binitgraph\s*\([^;\n]*\)\s*;", ";", code)
    out, line = [], 1
    for m in TOKEN.finditer(code):
        k, v = m.lastgroup, m[m.lastgroup]
        if k == "nl":
            line += 1
        elif k == "bad":
            raise CompileError(f"Illegal character '{v}' (0x{ord(v) & 0xffff:x})", line)
        elif k != "ws":
            out.append((k, v, line))
    return out + [("end", "", line)]


class Parser:
    TYPES = {"int", "float", "double", "long", "char", "unsigned"}

    def __init__(self, code):
        self.t, self.i, self.depth, self.last = tokens(code), 0, 0, 1

    def peek(self, v=None, k=0):
        t = self.t[min(self.i + k, len(self.t) - 1)]
        return t[1] == v and t[0] != "str" if v is not None else t

    def next(self):
        t = self.peek()
        self.i, self.last = self.i + 1, t[2]
        return t

    def eat(self, v):
        if self.peek(v):
            self.next()
            return True
        return False

    def need(self, v, text=None):
        if not self.eat(v):
            raise CompileError(text or f"{v} expected", self.last)

    def program(self):
        # int main() { ... } is welcome but not required
        k = 1 if self.peek()[1] in ("void", "int") and self.peek("main", 1) else 0
        if self.peek("main", k):
            self.i += k + 1
            self.need("(")
            self.eat("void")
            self.need(")")
            if not self.peek("{"):
                raise CompileError("Declaration syntax error", self.last)
        body = []
        while self.peek()[0] != "end":
            body.append(self.statement())
        return ("block", body, 1)

    def statement(self):
        self.depth += 1
        if self.depth > 30:
            raise CompileError("Program is nested too deeply", self.last)
        s = self._statement()
        self.depth -= 1
        return s

    def _statement(self):
        kind, v, line = self.peek()
        if kind == "end":
            raise CompileError("Compound statement missing }", self.last)
        if self.eat(";"):
            return ("block", [], line)
        if self.eat("{"):
            body = []
            while not self.peek("}"):
                body.append(self.statement())
            self.next()
            return ("block", body, line)
        if v == "}":
            raise CompileError("Unexpected }", line)
        if self.eat("if"):
            self.need("(", "( expected")
            c = self.expr()
            self.need(")", "If statement missing )")
            a = self.statement()
            return ("if", c, a, self.statement() if self.eat("else") else None, line)
        if self.eat("else"):
            raise CompileError("Misplaced else", line)
        if self.eat("while"):
            self.need("(", "While statement missing (")
            c = self.expr()
            self.need(")", "While statement missing )")
            return ("for", None, c, None, self.statement(), line)
        if self.eat("for"):
            self.need("(", "For statement missing (")
            a = None if self.peek(";") else self.simple()
            self.need(";", "For statement missing ;")
            c = None if self.peek(";") else self.expr()
            self.need(";", "For statement missing ;")
            b = None if self.peek(")") else self.simple()
            self.need(")", "For statement missing )")
            return ("for", a, c, b, self.statement(), line)
        if v in ("return", "break", "continue"):
            self.next()
            if v == "return" and not self.peek(";"):
                self.expr()
            self.need(";", "Statement missing ;")
            return (v, line)
        s = self.simple()
        self.need(";", "Statement missing ;")
        return s

    def simple(self):
        """Declarations and comma lists, as they appear before ; or inside for()."""
        line, out = self.peek()[2], []
        if self.peek()[1] in self.TYPES:
            typ = "int"
            while self.peek()[1] in self.TYPES:
                if self.next()[1] in ("float", "double"):
                    typ = "float"
            while True:
                k, name, ln = self.next()
                if k != "id":
                    raise CompileError("Declaration syntax error", ln)
                out.append(("decl", typ, name, self.ternary() if self.eat("=") else None, ln))
                if not self.eat(","):
                    break
        else:
            out.append(("do", self.assign(), line))
            while self.eat(","):
                out.append(("do", self.assign(), line))
        return ("block", out, line)

    def expr(self):
        return self.assign()

    def assign(self):
        k, v, line = self.peek()
        if k == "id" and self.peek(None, 1)[1] in ("=", "+=", "-=", "*=", "/=", "%="):
            self.next()
            op = self.next()[1]
            return ("set", v, op, self.assign(), line)
        return self.ternary()

    def ternary(self):
        c = self.binary(0)
        if self.eat("?"):
            a = self.assign()
            self.need(":", ": expected")
            return ("?", c, a, self.ternary())
        return c

    LEVELS = [["||"], ["&&"], ["==", "!="], ["<", ">", "<=", ">="], ["<<", ">>"], ["+", "-"], ["*", "/", "%"]]

    def binary(self, n):
        if n == len(self.LEVELS):
            return self.unary()
        a = self.binary(n + 1)
        while self.peek()[0] == "op" and self.peek()[1] in self.LEVELS[n]:
            _, op, line = self.next()
            a = ("bin", op, a, self.binary(n + 1), line)
        return a

    def unary(self):
        self.depth += 1
        if self.depth > 30:
            raise CompileError("Expression is nested too deeply", self.last)
        k, v, line = self.next()
        if k == "num":
            r = ("num", int(v, 16) if v[:2] in ("0x", "0X") else float(v) if "." in v else int(v))
        elif k == "op" and v in "-+!" and v:
            r = ("un", v, self.unary())
        elif v in ("++", "--") and k == "op":
            _, name, ln = self.next()
            r = ("inc", name, v, True, ln)
        elif k == "op" and v == "(":
            if self.peek()[1] in self.TYPES and self.peek(")", 1):
                typ = self.next()[1]
                self.next()
                r = ("cast", "float" if typ in ("float", "double") else "int", self.unary())
            else:
                r = self.expr()
                self.need(")", ") expected")
        elif k == "id":
            if v in WORDS:
                raise CompileError(f"'{v}' is switched off here: shapes only, no words", line)
            if self.eat("("):
                args = []
                while not self.peek(")"):
                    args.append(self.assign())
                    if not self.eat(","):
                        break
                self.need(")", "Function call missing )")
                if v not in QUIET:
                    want = DRAW.get(v, MATH.get(v))
                    if want is None:
                        raise CompileError(f"Function '{v}' should have a prototype", line)
                    if len(args) != want:
                        raise CompileError(f"{'Too few' if len(args) < want else 'Extra'} parameters in call to '{v}'", line)
                r = ("call", v, args, line)
            elif self.peek()[1] in ("++", "--"):
                r = ("inc", v, self.next()[1], False, line)
            else:
                r = ("var", v, line)
        else:
            raise CompileError("Expression syntax", line)
        self.depth -= 1
        return r


class Machine:
    def __init__(self, seed):
        self.vars, self.types, self.steps, self.shapes = {}, {}, 0, []
        self.rng, self.color, self.fill, self.width, self.pen = random.Random(seed), 15, 15, 1, (0, 0)

    def tick(self):
        self.steps += 1
        if self.steps > MAX_STEPS:
            raise CompileError("Program ran for too long. User break")

    def run(self, s):
        self.tick()
        k = s[0]
        if k == "block":
            for x in s[1]:
                self.run(x)
        elif k == "decl":
            self.types[s[2]] = s[1]
            self.put(s[2], self.ev(s[3]) if s[3] else 0, s[4])
        elif k == "do":
            self.ev(s[1])
        elif k == "if":
            if self.ev(s[1]):
                self.run(s[2])
            elif s[3]:
                self.run(s[3])
        elif k == "for":
            if s[1]:
                self.run(s[1])
            while s[2] is None or self.ev(s[2]):
                try:
                    self.run(s[4])
                except Stop as e:
                    if e.args[0] == "break":
                        break
                    if e.args[0] == "return":
                        raise
                if s[3]:
                    self.run(s[3])
                self.tick()
        else:
            raise Stop(k)

    def put(self, name, v, line):
        if name not in self.types:
            raise CompileError(f"Undefined symbol '{name}'", line)
        if isinstance(v, complex) or v != v or abs(v) > 1e9:
            raise CompileError("Floating point error: Overflow", line)
        self.vars[name] = int(v) if self.types[name] == "int" else float(v)
        return self.vars[name]

    def get(self, name, line):
        if name in self.vars:
            return self.vars[name]
        if name in CONST:
            return CONST[name]
        raise CompileError(f"Undefined symbol '{name}'", line)

    def math(self, op, a, b, line):
        if op in "/%" and b == 0:
            raise CompileError("Divide error", line)
        whole = isinstance(a, int) and isinstance(b, int)
        if op == "/":
            v = int(a / b) if whole else a / b
        elif op == "%":
            if not whole:
                raise CompileError("Illegal use of floating point", line)
            v = int(math.fmod(a, b))
        else:
            v = a + b if op == "+" else a - b if op == "-" else a * b
        if abs(v) > 1e12:
            raise CompileError("Floating point error: Overflow", line)
        return v

    def ev(self, e):
        self.tick()
        k = e[0]
        if k == "num":
            return e[1]
        if k == "var":
            return self.get(e[1], e[2])
        if k == "set":
            v = self.ev(e[3])
            return self.put(e[1], v if e[2] == "=" else self.math(e[2][0], self.get(e[1], e[4]), v, e[4]), e[4])
        if k == "inc":
            old = self.get(e[1], e[4])
            new = self.put(e[1], old + (1 if e[2] == "++" else -1), e[4])
            return new if e[3] else old
        if k == "un":
            v = self.ev(e[2])
            return -v if e[1] == "-" else int(not v) if e[1] == "!" else v
        if k == "cast":
            v = self.ev(e[2])
            return int(v) if e[1] == "int" else float(v)
        if k == "?":
            return self.ev(e[2] if self.ev(e[1]) else e[3])
        if k == "bin":
            op, a = e[1], self.ev(e[2])
            if op == "&&":
                return int(bool(a and self.ev(e[3])))
            if op == "||":
                return int(bool(a or self.ev(e[3])))
            b = self.ev(e[3])
            if op in ("<", ">", "<=", ">=", "==", "!="):
                return int({"<": a < b, ">": a > b, "<=": a <= b, ">=": a >= b, "==": a == b, "!=": a != b}[op])
            if op in ("<<", ">>"):
                raise CompileError("Illegal structure operation", e[4])
            return self.math(op, a, b, e[4])
        return self.call(e[1], [self.ev(a) for a in e[2]], e[3])

    def call(self, f, a, line):
        if f in QUIET:
            return 0
        if f in MATH:
            try:
                if f == "rand":
                    return self.rng.randrange(32768)
                if f == "random":
                    return self.rng.randrange(max(1, int(a[0])))
                if f.startswith("getmax"):
                    return {"getmaxx": 639, "getmaxy": 479, "getmaxcolor": 15}[f]
                return {"abs": abs, "fabs": abs}.get(f, getattr(math, f, None))(*a)
            except (ValueError, OverflowError, ZeroDivisionError):
                raise CompileError(f"{f}: DOMAIN error", line)
        if f == "setcolor":
            self.color = int(a[0]) % 16
        elif f == "setfillstyle":
            self.fill = int(a[1]) % 16
        elif f == "setlinestyle":
            self.width = 3 if a[2] > 1 else 1
        elif f == "moveto":
            self.pen = a
        else:
            if len(self.shapes) >= MAX_SHAPES:
                raise CompileError(f"Out of video memory: more than {MAX_SHAPES} shapes", line)
            a = [max(-3000, min(3000, v)) for v in a]
            if f in ("lineto", "linerel"):
                to = a if f == "lineto" else [self.pen[0] + a[0], self.pen[1] + a[1]]
                f, a, self.pen = "line", [*self.pen, *to], to
            filled = f in ("bar", "fillellipse")
            self.shapes.append((f, int(a[2]) % 16 if f == "putpixel" else self.fill if filled else self.color, self.width, a))
        return 0


def run(code):
    """Returns the shapes a program draws, or raises CompileError."""
    if len(code) > MAX_CODE:
        raise CompileError(f"Out of memory: keep it under {MAX_CODE} characters")
    if not code.isascii():
        raise CompileError("Illegal character: plain ASCII only")
    m = Machine(zlib.crc32(code.encode()))
    try:
        tree = Parser(code).program()
        try:
            m.run(tree)
        except Stop:
            pass
    except (RecursionError, OverflowError):
        raise CompileError("Stack overflow")
    if not m.shapes:
        raise CompileError("Warning: Code has no effect. Nothing was drawn")
    return m.shapes


def path(shape):
    """(svg path data, filled?) for one shape."""
    f, _, _, a = shape
    n = lambda v: f"{v:.1f}".rstrip("0").rstrip(".")
    if f == "line":
        return f"M{n(a[0])} {n(a[1])}L{n(a[2])} {n(a[3])}", False
    if f == "putpixel":
        return f"M{n(a[0]-1)} {n(a[1]-1)}h2.4v2.4h-2.4z", True
    if f in ("rectangle", "bar"):
        return f"M{n(a[0])} {n(a[1])}H{n(a[2])}V{n(a[3])}H{n(a[0])}z", f == "bar"
    if f in ("circle", "fillellipse"):
        x, y, rx, ry = (*a, a[2]) if f == "circle" else a
        rx, ry = abs(rx), abs(ry)
        return f"M{n(x-rx)} {n(y)}a{n(rx)} {n(ry)} 0 1 0 {n(2*rx)} 0a{n(rx)} {n(ry)} 0 1 0 {n(-2*rx)} 0z", f != "circle"
    x, y, s, e, rx = a[:5]
    ry = a[5] if f == "ellipse" else rx
    sweep = (e - s) % 360 or 360
    pts = [(x + rx * math.cos(math.radians(s + sweep * i / 24)), y - ry * math.sin(math.radians(s + sweep * i / 24))) for i in range(25)]
    return "M" + "L".join(f"{n(p)} {n(q)}" for p, q in pts), False
