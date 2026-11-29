"""Compare an existing public book; never change its DOCX or publish site assets."""
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import signal
import statistics
import subprocess
import time
import unicodedata
import uuid
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from fontTools.ttLib import TTFont
from pypdf import PdfReader, PdfWriter

SOURCE = Path("sources/akiva/docx/Tzidkas_HaTzaddik_Volume_I_7x10.docx").resolve()
LO_BINARY = os.environ.get("LO_BINARY", "/usr/bin/libreoffice")
EXPECTED_SHA256 = "1a899ad293821014a7c932be1e4017ea8537db363531004aad8165aa3d682806"
OUTPUT = Path("benchmark-output").resolve()
OUTPUT.mkdir(exist_ok=True)
NS = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main",
      "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships"}
W = "{" + NS["w"] + "}"
R = "{" + NS["r"] + "}"


def run(args, **kwargs):
    return subprocess.run(args, text=True, capture_output=True, check=True, **kwargs)


def convert(source, destination, profile, timeout=300):
    command = [LO_BINARY, f"-env:UserInstallation={profile.as_uri()}",
               "--headless", "--nologo", "--nodefault", "--norestore",
               "--convert-to", "pdf:writer_pdf_Export", "--outdir", str(destination), str(source)]
    process = subprocess.Popen(command, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                               env=environment, start_new_session=True)
    try:
        stdout, stderr = process.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        os.killpg(process.pid, signal.SIGKILL)
        stdout, stderr = process.communicate()
        (OUTPUT / "conversion-timeout.json").write_text(json.dumps({"engine": version,
            "timeout_seconds": timeout, "source": source.name, "stdout": stdout[-1000:], "stderr": stderr[-2000:]}))
        raise RuntimeError(f"LibreOffice conversion timed out after {timeout} seconds; see diagnostic artifact")
    if process.returncode:
        raise RuntimeError(f"LibreOffice failed: {stderr[:2000]}")
    return stdout, stderr


def text_of(element):
    return " ".join(item.text or "" for item in element.iter(W + "t"))


def english_tokens(text):
    return re.findall(r"[a-z0-9]+", unicodedata.normalize("NFKC", text).casefold())


def boundary_coverage(items, pdf_text):
    haystack = " " + " ".join(english_tokens(pdf_text)) + " "
    eligible = []
    missing = []
    for identifier, content in items:
        tokens = english_tokens(content)
        if len(tokens) < 8:
            continue
        eligible.append(identifier)
        # A text-extraction heuristic, not a visual or semantic proof.
        first = " " + " ".join(tokens[:5]) + " "
        last = " " + " ".join(tokens[-5:]) + " "
        if first not in haystack or last not in haystack:
            missing.append(identifier)
    return {"eligible": len(eligible), "both_boundaries_found": len(eligible) - len(missing),
            "unmatched_ids": missing, "method": "First and last five English/number tokens in extracted PDF text; heuristic only"}


source_sha = hashlib.sha256(SOURCE.read_bytes()).hexdigest()
if source_sha != EXPECTED_SHA256:
    raise RuntimeError("The public source does not match the local Sefer Pro benchmark input")

with ZipFile(SOURCE) as package:
    doc = ET.fromstring(package.read("word/document.xml"))
    notes_xml = ET.fromstring(package.read("word/footnotes.xml"))
    body = doc.find("w:body", NS)
    paragraphs = [(index + 1, text_of(p)) for index, p in enumerate(body.findall("w:p", NS))]
    notes = [(int(n.get(W + "id")), text_of(n)) for n in notes_xml.findall("w:footnote", NS)
             if int(n.get(W + "id")) > 0]
    references = [int(n.get(W + "id")) for n in doc.iter(W + "footnoteReference")]
    font_table = ET.fromstring(package.read("word/fontTable.xml"))
    relationships = ET.fromstring(package.read("word/_rels/fontTable.xml.rels"))
    targets = {item.get("Id"): item.get("Target") for item in relationships}
    font_directory = Path(os.environ["RUNNER_TEMP"]) / "sefer-pro-comparison-fonts"
    font_directory.mkdir(exist_ok=True)
    fonts = []
    for font in font_table.findall("w:font", NS):
        for embedded in font:
            relationship = embedded.get(R + "id")
            if relationship not in targets:
                continue
            target = targets[relationship]
            data = bytearray(package.read("word/" + target))
            key = uuid.UUID(embedded.get(W + "fontKey").strip("{}")).bytes[::-1]
            for index in range(min(32, len(data))):
                data[index] ^= key[index % 16]
            if data[:4] not in (b"\x00\x01\x00\x00", b"OTTO", b"ttcf"):
                raise RuntimeError("Embedded font deobfuscation failed")
            path = font_directory / (re.sub(r"[^A-Za-z0-9]", "", relationship) + ".ttf")
            path.write_bytes(data)
            parsed = TTFont(path)
            family = parsed["name"].getDebugName(1)
            fonts.append({"document_family": font.get(W + "name"), "embedded_family": family,
                          "subfamily": parsed["name"].getDebugName(2), "bytes": len(data)})
            parsed.close()

# Expose exactly the DOCX's own embedded fonts to this isolated process. They are
# not uploaded separately or installed on the user's computer.
fontconfig = OUTPUT / "fontconfig.xml"
fontconfig.write_text(
    '<?xml version="1.0"?><!DOCTYPE fontconfig SYSTEM "fonts.dtd"><fontconfig>'
    '<include ignore_missing="yes">/etc/fonts/fonts.conf</include>'
    f'<dir>{font_directory}</dir>'
    '<alias binding="strong"><family>Times New Roman</family><prefer><family>Tinos</family></prefer></alias>'
    '</fontconfig>', encoding="utf-8")
environment = dict(os.environ, FONTCONFIG_FILE=str(fontconfig), SAL_USE_VCLPLUGIN="svp")
run(["fc-cache", "-f", str(font_directory)], env=environment)
font_match = run(["fc-match", "Times New Roman"], env=environment).stdout.strip()
version = run([LO_BINARY, "--version"], env=environment).stdout.strip()
print(json.dumps({"engine": version, "font_match": font_match}), flush=True)

control = OUTPUT / "engine-control.txt"
control.write_text("Sefer Pro comparison engine control\nA one page control verifies that headless PDF export works.\n")
control_directory = OUTPUT / "control"
control_directory.mkdir(exist_ok=True)
control_start = time.perf_counter()
convert(control, control_directory, Path(os.environ["RUNNER_TEMP"]) / "sefer-pro-control-profile", timeout=45)
if not (control_directory / "engine-control.pdf").is_file():
    raise RuntimeError("The control PDF was not created")
print(json.dumps({"control_seconds": round(time.perf_counter() - control_start, 3), "control_passed": True}), flush=True)

timings = []
outputs = []
for attempt in range(1, 4):
    destination = OUTPUT / f"run-{attempt}"
    destination.mkdir(exist_ok=True)
    profile = Path(os.environ["RUNNER_TEMP"]) / f"sefer-pro-libreoffice-profile-{attempt}"
    start = time.perf_counter()
    stdout, stderr = convert(SOURCE, destination, profile)
    elapsed = time.perf_counter() - start
    pdf = destination / (SOURCE.stem + ".pdf")
    if not pdf.is_file() or pdf.stat().st_size < 10000:
        raise RuntimeError("LibreOffice returned without a usable PDF: " + stderr[:1000])
    timings.append(round(elapsed, 3))
    outputs.append(pdf)
    print(json.dumps({"conversion": attempt, "seconds": round(elapsed, 3), "pdf_bytes": pdf.stat().st_size}), flush=True)

pdf = outputs[0]
reader = PdfReader(pdf)
sizes = sorted({(round(float(p.mediabox.width), 3), round(float(p.mediabox.height), 3)) for p in reader.pages})
annotations = sum(len(p.get("/Annots", [])) for p in reader.pages)
pdf_text = run(["pdftotext", "-layout", str(pdf), "-"]).stdout
font_report = run(["pdffonts", str(pdf)]).stdout
(OUTPUT / "pdffonts.txt").write_text(font_report)
font_rows = [row.split() for row in font_report.splitlines()[2:] if row.strip()]
all_fonts_embedded = bool(font_rows) and all(row[-5] == "yes" for row in font_rows)

# Keep the raw conversion for comparison. The separately named print proof has
# no link annotations, matching the user's KDP interior preference.
writer = PdfWriter()
writer.clone_document_from_reader(reader)
for print_page in writer.pages:
    print_page.pop("/Annots", None)
print_pdf = OUTPUT / "Tzidkas_Volume_I_LibreOffice_Comparison.pdf"
with print_pdf.open("wb") as stream:
    writer.write(stream)
print_reader = PdfReader(print_pdf)

sample_pages = sorted({1, 2, 3, 10, 50, 100, 150, 200, 250, 300, len(reader.pages)})
sample_pages = [page for page in sample_pages if page <= len(reader.pages)]
images = OUTPUT / "page-samples"
images.mkdir(exist_ok=True)
for page in sample_pages:
    run(["pdftoppm", "-f", str(page), "-l", str(page), "-singlefile", "-r", "96", "-png",
         str(print_pdf), str(images / f"page-{page:04d}")], timeout=60)

report = {
    "source_path": str(SOURCE.relative_to(Path.cwd())), "source_sha256": source_sha,
    "source_bytes": SOURCE.stat().st_size, "source_paragraphs": len(paragraphs),
    "source_footnotes": len(notes), "source_footnote_references": len(references),
    "source_reference_ids_match_notes": set(references) == {identifier for identifier, _ in notes},
    "environment": {"engine": version, "platform": platform.platform(),
                    "runner": "GitHub Actions ubuntu-24.04", "processor": platform.processor(),
                    "cpu_count": os.cpu_count(), "times_font_match": font_match,
                    "embedded_source_fonts": fonts},
    "conversion_seconds": timings, "median_seconds": round(statistics.median(timings), 3),
    "timing_scope": "Fresh LibreOffice process and fresh user profile, load DOCX through completed PDF; dependencies/font setup excluded; OS cache may be warm on runs 2 and 3",
    "comparison_limit": "Different hardware and rendering engine from Sefer Pro in Chrome plus Cloudflare; timings are observed workflows, not a controlled same-machine ranking",
    "pdf_pages": len(reader.pages), "pdf_page_sizes_points": sizes,
    "all_pages_exact_7x10": sizes == [(504.0, 720.0)],
    "raw_pdf_bytes": pdf.stat().st_size, "raw_pdf_annotations": annotations,
    "print_proof_bytes": print_pdf.stat().st_size,
    "print_proof_annotations": sum(len(p.get("/Annots", [])) for p in print_reader.pages),
    "all_fonts_embedded": all_fonts_embedded, "pdf_font_report": font_report,
    "extracted_characters": len(pdf_text),
    "extracted_hebrew_characters": sum("\u0590" <= char <= "\u05ff" for char in pdf_text),
    "footnote_text_boundary_coverage": boundary_coverage(notes, pdf_text),
    "body_text_boundary_coverage": boundary_coverage(paragraphs, pdf_text),
    "visual_sample_pages": sample_pages,
    "readiness": "Comparison proof only. Automated counts and extracted text do not establish KDP acceptance or visual correctness of every page."
}
(OUTPUT / "comparison.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
# Do not print manuscript text, tokens or the embedded font data to the job log.
print("BENCHMARK_REPORT " + json.dumps(report), flush=True)
summary = os.environ.get("GITHUB_STEP_SUMMARY")
if summary:
    with open(summary, "a", encoding="utf-8") as stream:
        stream.write("## Full book LibreOffice comparison\n\n")
        stream.write(f"{version}. {len(reader.pages)} pages. Median conversion {report['median_seconds']} seconds.\n\n")
        stream.write("See comparison.json and the PDF artifact for the exact input hash, three timings, fonts, trim checks, and qualification.\n")
