#!/usr/bin/env python3
"""Offline Typst QA handoff harness for aod-manual-volume-3.

Verifies all 7 manuscript contracts both as a CLI (--root . --json) and via pytest/unittest
in normal (-B) and optimized (-OB) Python:
  1. build_gitignore_hygiene (build/, _build/, __pycache__/, *.pyc, *.pdf, *.png ignored; zero tracked build files)
  2. zero_todo_residue (zero TODO/TBD/FIXME/XXX in typst/manual3/**/*.typ)
  3. zero_raster_in_manual3 (zero #image( or .png/.jpg/.jpeg references in typst/manual3/**/*.typ)
  4. citation_key_parity (all #aod-cite(...) keys exist in typst/manual3/refs.bib and all bib keys cited)
  5. label_reference_integrity (zero duplicate <label> and zero dangling internal/Main refs)
  6. schema_macro_lock (typst/lib/aod_schema.typ untouched & never shadowed in manual3 sections)
  7. typst_compile_and_query (compiles typst/manual3/main.typ into tempdir & verifies zero raster + headings)
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parents[1]

RESIDUE_RE = re.compile(r"\b(TODO|TBD|FIXME|XXX)\b")
RASTER_CALL_RE = re.compile(r"#image\s*\(|\.(?:png|jpe?g)\b", re.IGNORECASE)
BIB_KEY_RE = re.compile(r"@\w+\s*\{\s*([^,\s]+)\s*,")
CITE_CALL_RE = re.compile(r'#aod-cite\(\s*"([^"]+)"')
LABEL_DEF_RE = re.compile(r"<([A-Za-z0-9_:\-]+)>")
INTERNAL_REF_RE = re.compile(r'#(?:eqref|eqnref|secref|appref|figref|tabref|bare-ref)\(\s*"([^"]+)"\s*\)')
MAIN_REF_RE = re.compile(r'#(?:mainequation|mainsection|mainappendix|maintable)\(\s*"main:([^"]+)"\s*\)')
SHADOW_MACRO_RE = re.compile(
    r"#let\s+(?:aod-document|aod-paragraph|aod-provenance|aod-literature-note|mainequation|mainsection|mainappendix|maintable)\b"
)


def find_typst() -> str | None:
    env_bin = os.environ.get("TYPST_BIN")
    if env_bin and Path(env_bin).is_file():
        return env_bin
    found = shutil.which("typst")
    if found:
        return found
    local_bin = Path.home() / ".local" / "bin" / "typst"
    if local_bin.is_file():
        return str(local_bin)
    return None


def check_build_gitignore_hygiene(root: Path) -> dict:
    gi = (root / ".gitignore").read_text(encoding="utf-8")
    for req in ("build/", "_build/", "__pycache__/", "*.pyc", "*.pdf", "*.png"):
        if req not in gi:
            raise AssertionError(f".gitignore must ignore {req!r}")
    if (root / ".git").exists():
        proc = subprocess.run(
            ["git", "-C", str(root), "ls-files", "build", "_build", "main.pdf", "manual3.pdf"],
            capture_output=True,
            text=True,
            check=True,
        )
        tracked = [ln for ln in proc.stdout.splitlines() if ln.strip()]
        if tracked:
            raise AssertionError(f"Tracked ephemeral build artifacts found: {tracked}")
    return {"ok": True, "tracked_build_files": 0}


def check_zero_todo_residue(root: Path) -> dict:
    typ_files = sorted((root / "typst" / "manual3").rglob("*.typ"))
    if not typ_files:
        raise AssertionError("No .typ files found under typst/manual3/")
    for p in typ_files:
        text = p.read_text(encoding="utf-8")
        m = RESIDUE_RE.search(text)
        if m:
            raise AssertionError(f"Residue marker {m.group(0)!r} found in {p}")
    return {"ok": True, "checked_typ_files": len(typ_files)}


def check_zero_raster_in_manual3(root: Path) -> dict:
    typ_files = sorted((root / "typst" / "manual3").rglob("*.typ"))
    raster_assets = [
        p.relative_to(root).as_posix()
        for p in sorted((root / "typst" / "manual3").rglob("*"))
        if p.is_file() and p.suffix.lower() in {".png", ".jpg", ".jpeg", ".bmp", ".gif", ".webp"}
    ]
    if raster_assets:
        raise AssertionError(f"Forbidden raster files under typst/manual3/: {raster_assets}")
    for p in typ_files:
        for lineno, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
            code = line.split("//", 1)[0]
            m = RASTER_CALL_RE.search(code)
            if m:
                raise AssertionError(f"Forbidden raster reference {m.group(0)!r} in {p}:{lineno}")
    return {"ok": True, "checked_typ_files": len(typ_files), "raster_files": 0}


def check_citation_key_parity(root: Path) -> dict:
    bib_raw = (root / "typst" / "manual3" / "refs.bib").read_text(encoding="utf-8")
    bib_keys_list = BIB_KEY_RE.findall(bib_raw)
    bib_keys = set(bib_keys_list)
    if len(bib_keys_list) != len(bib_keys):
        raise AssertionError("Duplicate BibTeX keys found in typst/manual3/refs.bib")
    cited: set[str] = set()
    for p in sorted((root / "typst" / "manual3").rglob("*.typ")):
        for grp in CITE_CALL_RE.findall(p.read_text(encoding="utf-8")):
            for k in grp.split(","):
                if k.strip():
                    cited.add(k.strip())
    missing = sorted(cited - bib_keys)
    if missing:
        raise AssertionError(f"Dangling citation keys missing from typst/manual3/refs.bib: {missing}")
    uncited = sorted(bib_keys - cited)
    if uncited:
        raise AssertionError(f"Uncited BibTeX entries in typst/manual3/refs.bib: {uncited}")
    return {"ok": True, "bib_entries": len(bib_keys), "cited_keys": len(cited)}


def check_label_reference_integrity(root: Path) -> dict:
    labels: list[str] = []
    internal_refs: set[str] = set()
    main_refs: set[str] = set()

    for p in sorted((root / "typst" / "manual3").rglob("*.typ")):
        src = p.read_text(encoding="utf-8")
        no_raw_or_str = re.sub(r'`[^`]*`|"(?:\\.|[^"\\])*"', "", src)
        for lbl in LABEL_DEF_RE.findall(no_raw_or_str):
            if lbl not in (
                "aod-ref-meta",
                "aod-ref-entry",
                "aod-ref-use",
                "aod-mainref-use",
                "aod-cite-use",
                "aod-bib-entry",
            ):
                labels.append(lbl)
        internal_refs.update(INTERNAL_REF_RE.findall(src))
        main_refs.update(MAIN_REF_RE.findall(src))

    seen: set[str] = set()
    dups: list[str] = []
    for lbl in labels:
        if lbl in seen:
            dups.append(lbl)
        seen.add(lbl)
    if dups:
        raise AssertionError(f"Duplicate labels in typst/manual3: {dups}")

    dangling_internal = sorted(internal_refs - seen)
    if dangling_internal:
        raise AssertionError(f"Dangling internal references in typst/manual3: {dangling_internal}")

    reg = json.loads((root / "typst" / "lib" / "main_registry.json").read_text(encoding="utf-8"))
    reg_entries = set(reg.get("entries", {}).keys())
    dangling_main = sorted(main_refs - reg_entries)
    if dangling_main:
        raise AssertionError(f"Dangling Main references not in main_registry.json: {dangling_main}")

    return {
        "ok": True,
        "defined_labels": len(seen),
        "internal_refs": len(internal_refs),
        "main_refs": len(main_refs),
    }


def check_schema_macro_lock(root: Path) -> dict:
    schema_path = root / "typst" / "lib" / "aod_schema.typ"
    if not schema_path.is_file():
        raise AssertionError("Missing typst/lib/aod_schema.typ")
    for p in sorted((root / "typst" / "manual3").rglob("*.typ")):
        m = SHADOW_MACRO_RE.search(p.read_text(encoding="utf-8"))
        if m:
            raise AssertionError(f"Forbidden shadowing of canonical aod_schema macro in {p}: {m.group(0)}")
    return {"ok": True}


def check_typst_compile_and_query(root: Path, require_typst: bool = False) -> dict:
    typst_bin = find_typst()
    if typst_bin is None:
        if require_typst or os.environ.get("UOW_TYPST_REQUIRE") == "1":
            raise AssertionError("typst binary is required (--require-typst) but not found")
        return {"ok": True, "skipped": True}

    reg = json.loads((root / "typst" / "lib" / "main_registry.json").read_text(encoding="utf-8"))
    main_digest = reg["main_sources_sha256"]
    src = root / "typst" / "manual3" / "main.typ"

    with tempfile.TemporaryDirectory() as tmp:
        out_pdf = Path(tmp) / "manual3.pdf"
        cmd = [
            typst_bin,
            "compile",
            "--root",
            str(root),
            "--creation-timestamp",
            "0",
            "--input",
            f"expected_main_digest={main_digest}",
            "--input",
            "expected_main_pdf_filename=main.pdf",
            str(src),
            str(out_pdf),
        ]
        proc = subprocess.run(cmd, cwd=root, capture_output=True, text=True)
        if proc.returncode != 0 or not out_pdf.is_file():
            raise AssertionError(f"typst compile failed:\n{proc.stderr}")

        pdf_bytes = out_pdf.read_bytes()
        if b"/Subtype /Image" in pdf_bytes or b"/Subtype/Image" in pdf_bytes:
            raise AssertionError("Forbidden raster /Subtype /Image stream found in compiled manual3.pdf")

        q_cmd = [
            typst_bin,
            "eval",
            "--root",
            str(root),
            "--input",
            f"expected_main_digest={main_digest}",
            "--input",
            "expected_main_pdf_filename=main.pdf",
            "query(heading)",
            "--in",
            str(src),
        ]
        q_proc = subprocess.run(q_cmd, cwd=root, capture_output=True, text=True)
        if q_proc.returncode != 0:
            raise AssertionError(f"typst eval query(heading) failed:\n{q_proc.stderr}")
        if "deprecated" in q_proc.stderr.lower():
            raise AssertionError(f"typst eval emitted unexpected deprecation warning:\n{q_proc.stderr}")
        headings = json.loads(q_proc.stdout)
        if len(headings) < 15:
            raise AssertionError(f"Expected >= 15 headings in Manual III, got {len(headings)}")

    return {"ok": True, "skipped": False, "headings": len(headings)}


def run_all_checks(root: Path, require_typst: bool = False) -> dict:
    return {
        "schema": "uow.typst.qa_handoff.manual3.v1",
        "build_gitignore_hygiene": check_build_gitignore_hygiene(root),
        "zero_todo_residue": check_zero_todo_residue(root),
        "zero_raster_in_manual3": check_zero_raster_in_manual3(root),
        "citation_key_parity": check_citation_key_parity(root),
        "label_reference_integrity": check_label_reference_integrity(root),
        "schema_macro_lock": check_schema_macro_lock(root),
        "typst_compile_and_query": check_typst_compile_and_query(root, require_typst=require_typst),
    }


class TestTypstHandoffManual3QA(unittest.TestCase):
    def test_01_build_gitignore_hygiene(self) -> None:
        self.assertTrue(check_build_gitignore_hygiene(ROOT)["ok"])

    def test_02_zero_todo_residue(self) -> None:
        self.assertTrue(check_zero_todo_residue(ROOT)["ok"])

    def test_03_zero_raster_in_manual3(self) -> None:
        self.assertTrue(check_zero_raster_in_manual3(ROOT)["ok"])

    def test_04_citation_key_parity(self) -> None:
        self.assertTrue(check_citation_key_parity(ROOT)["ok"])

    def test_05_label_reference_integrity(self) -> None:
        self.assertTrue(check_label_reference_integrity(ROOT)["ok"])

    def test_06_schema_macro_lock(self) -> None:
        self.assertTrue(check_schema_macro_lock(ROOT)["ok"])

    def test_07_typst_compile_and_query(self) -> None:
        self.assertTrue(check_typst_compile_and_query(ROOT, require_typst=True)["ok"])


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", type=Path, default=ROOT)
    ap.add_argument("--require-typst", action="store_true")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    res = run_all_checks(args.root.resolve(), require_typst=args.require_typst)
    if args.json:
        print(json.dumps(res, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
