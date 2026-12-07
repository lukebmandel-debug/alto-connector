"""Lossless slimming of the private page: comments and indentation out of the
inline <script> and <style> blocks.

A private page is stored gzipped under Firestore's ~1 MiB cap and the engine
carries thousands of lines of commentary and indentation the browser never
needs. This removes exactly that and nothing else: comments, indentation,
trailing blanks and blank lines, outside every string, template and regex
literal. Every token the browser sees is unchanged, and a newline is kept
wherever one stood (so automatic semicolon insertion reads the same). If a
block does not lex cleanly to its end it is returned untouched.
"""
from __future__ import annotations

import re

_BLOCK = re.compile(r'(<(script|style)\b([^>]*)>)(.*?)(</\2\s*>)', re.S | re.I)
_REGEX_AFTER_WORDS = frozenset((
    "return", "typeof", "instanceof", "in", "of", "new", "delete", "void",
    "throw", "case", "do", "else", "yield", "await"))
_ID = re.compile(r'[A-Za-z0-9_$]+')


def _js(s: str) -> str | None:
    n, i = len(s), 0
    out: list[str] = []
    stack: list[int] = []          # brace depth at each open template ${
    depth = 0
    regex_ok = True
    ls = True                      # at a line start in plain code
    while i < n:
        c = s[i]
        if c == "\n":
            while out and out[-1] in (" ", "\t"):
                out.pop()
            if not ls:
                out.append("\n")
            ls = True
            i += 1
            continue
        if c in " \t\r":
            if not ls:
                out.append(c)
            i += 1
            continue
        if c == "/" and s.startswith("//", i):
            j = s.find("\n", i)
            i = n if j < 0 else j
            continue
        if c == "/" and s.startswith("/*", i):
            j = s.find("*/", i + 2)
            if j < 0:
                return None
            if "\n" in s[i:j]:
                while out and out[-1] in (" ", "\t"):
                    out.pop()
                if not ls:
                    out.append("\n")
                    ls = True
            elif not ls:
                out.append(" ")
            i = j + 2
            continue
        ls = False
        if c in "'\"":
            j = i + 1
            while j < n and s[j] != c:
                if s[j] == "\\":
                    j += 1
                elif s[j] == "\n":
                    return None
                j += 1
            if j >= n:
                return None
            out.append(s[i:j + 1])
            i, regex_ok = j + 1, False
            continue
        if c == "`":
            j = i + 1
            while j < n and s[j] != "`":
                if s[j] == "\\":
                    j += 1
                elif s[j] == "$" and s.startswith("${", j):
                    break
                j += 1
            if j >= n:
                return None
            if s[j] == "`":
                out.append(s[i:j + 1])
                i, regex_ok = j + 1, False
            else:
                out.append(s[i:j + 2])
                stack.append(depth)
                depth += 1
                i, regex_ok = j + 2, True
            continue
        if c == "/" and regex_ok:
            j, cls = i + 1, False
            while j < n:
                d = s[j]
                if d == "\\":
                    j += 1
                elif d == "\n":
                    return None
                elif d == "[":
                    cls = True
                elif d == "]":
                    cls = False
                elif d == "/" and not cls:
                    break
                j += 1
            if j >= n:
                return None
            j += 1
            while j < n and (s[j].isalnum() or s[j] in "_$"):
                j += 1
            out.append(s[i:j])
            i, regex_ok = j, False
            continue
        m = _ID.match(s, i)
        if m:
            out.append(m.group())
            regex_ok = m.group() in _REGEX_AFTER_WORDS
            i = m.end()
            continue
        if c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if stack and depth == stack[-1]:      # the } that closes a template ${ : the template resumes
                stack.pop()
                j = i + 1
                while j < n and s[j] != "`":
                    if s[j] == "\\":
                        j += 1
                    elif s[j] == "$" and s.startswith("${", j):
                        break
                    j += 1
                if j >= n:
                    return None
                if s[j] == "`":
                    out.append(s[i:j + 1])
                    i, regex_ok = j + 1, False
                else:
                    out.append(s[i:j + 2])
                    stack.append(depth)
                    depth += 1
                    i, regex_ok = j + 2, True
                continue
        out.append(c)
        regex_ok = c not in ")]}"
        i += 1
    if stack or depth != 0:
        return None
    return "".join(out)


def _css(s: str) -> str | None:
    n, i = len(s), 0
    out: list[str] = []
    ls = True
    while i < n:
        c = s[i]
        if c == "\n":
            while out and out[-1] in (" ", "\t"):
                out.pop()
            if not ls:
                out.append("\n")
            ls = True
            i += 1
        elif c in " \t\r":
            if not ls:
                out.append(c)
            i += 1
        elif c == "/" and s.startswith("/*", i):
            j = s.find("*/", i + 2)
            if j < 0:
                return None
            if "\n" in s[i:j]:
                while out and out[-1] in (" ", "\t"):
                    out.pop()
                if not ls:
                    out.append("\n")
                ls = True
            else:
                out.append(" ")
            i = j + 2
        elif c in "'\"":
            ls = False
            j = i + 1
            while j < n and s[j] != c:
                if s[j] == "\\":
                    j += 1
                j += 1
            if j >= n:
                return None
            out.append(s[i:j + 1])
            i = j + 1
        else:
            ls = False
            out.append(c)
            i += 1
    return "".join(out)


def slim_page(html: str) -> str:
    """The page with comments and indentation removed from its inline script and style blocks."""
    def one(m):
        tag, kind, attrs, body, close = m.groups()
        a = attrs.lower()
        if kind.lower() == "script":
            if "src=" in a or ("type=" in a and "javascript" not in a and "module" not in a):
                return m.group(0)
            new = _js(body)
        else:
            new = _css(body)
        return m.group(0) if new is None else tag + new + close
    return _BLOCK.sub(one, html)
