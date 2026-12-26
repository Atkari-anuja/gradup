"""PDF reports built from saved records."""
import io
from datetime import datetime
from pathlib import Path
from xml.sax.saxutils import escape

import matplotlib
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from src.forecast import target_status

FONTS = Path(matplotlib.get_data_path()) / "fonts" / "ttf"
pdfmetrics.registerFont(TTFont("Body", str(FONTS / "DejaVuSans.ttf")))
pdfmetrics.registerFont(TTFont("Bold", str(FONTS / "DejaVuSans-Bold.ttf")))
PINK, YELLOW, BLUE = (colors.HexColor(c) for c in ("#FFD9E6", "#FFE14D", "#BDE3FF"))


def _styles():
    styles = getSampleStyleSheet()
    for name in ("Title", "Heading2", "Heading3", "Normal"):
        styles[name].fontName = "Body" if name == "Normal" else "Bold"
    return styles


def _p(text, style="Normal"):
    return Paragraph(escape(str(text)), _styles()[style])


def _table(rows, widths=None):
    cells = [[_p(value) for value in row] for row in rows]
    table = Table(cells, colWidths=widths, repeatRows=1)
    table.setStyle(TableStyle([
        ("BOX", (0, 0), (-1, -1), 2, colors.black),
        ("INNERGRID", (0, 0), (-1, -1), 0.7, colors.black),
        ("BACKGROUND", (0, 0), (-1, 0), BLUE), ("VALIGN", (0, 0), (-1, -1), "TOP")]))
    return table


def _header(canvas, doc):
    width, height = A4
    canvas.setFillColor(PINK)
    canvas.rect(0, 0, width, height, fill=1, stroke=0)
    canvas.setFillColor(colors.white)
    canvas.rect(24, 24, width - 48, height - 100, fill=1, stroke=1)
    canvas.setLineWidth(3)
    canvas.setFillColor(YELLOW)
    canvas.rect(24, height - 66, width - 48, 46, fill=1, stroke=1)
    canvas.setFillColor(colors.black)
    canvas.setFont("Bold", 20)
    canvas.drawString(36, height - 46, "GradUP")
    canvas.setFont("Body", 9)
    canvas.drawRightString(width - 36, height - 46, "Your Grades. Your Growth. Your Future.")
    canvas.setFont("Body", 8)
    canvas.drawRightString(width - 36, 12, f"Page {doc.page}")


def _build(story) -> bytes:
    buffer = io.BytesIO()
    SimpleDocTemplate(buffer, pagesize=A4, topMargin=88, bottomMargin=40, leftMargin=40,
                      rightMargin=40, title="GradUP report").build(
        story, onFirstPage=_header, onLaterPages=_header)
    return buffer.getvalue()


def when(stamp: str) -> str:
    return datetime.fromisoformat(stamp).astimezone().strftime("%d %b %Y, %H:%M")


def span(values, digits=0) -> str:
    return f"{values[0]:.{digits}f} - {values[1]:.{digits}f}"


def _prediction(forecast: dict) -> list:
    goals, overall = forecast["academics"], forecast.get("overall")
    story = [_p(f"Prediction date: {when(forecast['created_at'])}"), Spacer(1, 8),
             _table([["Previous percentage", "Previous CGPA"],
                     [f"{goals['prev_percentage']:g}%", f"{goals['prev_cgpa']:g}"]])]
    if overall:
        rows = [["Measure", "Expected", "Target", "Status"]]
        for label, key, goal, digits in (("Percentage", "percentage", "target_percentage", 0),
                                         ("CGPA (demo)", "cgpa", "target_cgpa", 1)):
            rows.append([label, span(overall[key], digits), f"{goals[goal]:g}",
                         target_status(*overall[key], goals[goal])])
        story += [_p("Semester outlook", "Heading2"), _table(rows)]
    rows = [["Subject", "Test average", "Predicted range /100", "Trend"]]
    for s in forecast["subjects"]:
        average = s["stats"]["average"]
        rows.append([s["name"], "-" if average is None else f"{average:.1f}",
                     span(s["range"]) if s["range"] else "-", s["stats"]["trend"] or "-"])
    story += [_p("Subjects", "Heading2"), _table(rows, [180, 90, 135, 90]),
              _p("Recommendations", "Heading2")]
    for s in forecast["subjects"]:
        story.append(_p(s["name"], "Heading3"))
        story += [_p(f"• {tip}") for tip in s["advice"]]
    story += [_p(f"• {item}") for item in forecast.get("plan", [])]
    story += [Spacer(1, 10), _p("Estimates from past data, not guaranteed results. CGPA uses "
                               "a simplified demonstration formula.")]
    return story


def result_pdf(name: str, forecast: dict) -> bytes:
    """The report a student downloads for one prediction."""
    return _build([_p(f"Result report: {name}", "Title")] + _prediction(forecast))


def student_pdf(student: dict) -> bytes:
    """Admin report: profile, current tests, history and the latest prediction."""
    p = student["profile"]
    story = [_p(f"Student report: {student['name']}", "Title"), _p(student["email"]),
             _p(f"{p.get('institution', '-')} | {p.get('class_year', '-')}"),
             _p("Current test marks", "Heading2"),
             _table([["Subject", "Marks in order taken"]] + [
                 [s["name"], ", ".join(f"{t['marks']:g}" for t in s["tests"]) or "-"]
                 for s in student["subjects"]], [180, 315])]
    if student["forecasts"]:
        story += [_p("Prediction history", "Heading2"), _table(
            [["Date", "Expected %", "Expected CGPA"]] + [
                [when(f["created_at"]), span(f["overall"]["percentage"]),
                 span(f["overall"]["cgpa"], 1)]
                for f in student["forecasts"] if f.get("overall")]),
            _p("Latest prediction", "Heading2")] + _prediction(student["forecasts"][-1])
    else:
        story.append(_p("No predictions yet."))
    return _build(story)


def summary_rows(students: list) -> list:
    """Header plus one row per student for the overall report."""
    rows = [["Name", "Email", "School/College", "Predictions", "Latest expected %",
             "Target %"]]
    for s in students:
        done = [f for f in s["forecasts"] if f.get("overall")]
        rows.append([s["name"], s["email"], s["profile"].get("institution", "-"),
                     len(s["forecasts"]) + len(s["quick"]),
                     span(done[-1]["overall"]["percentage"]) if done else "-",
                     s["profile"].get("target_percentage", "-")])
    return rows


def overall_pdf(students: list) -> bytes:
    return _build([_p("Overall student performance", "Title"),
                   _p(f"{len(students)} registered students"), Spacer(1, 8),
                   _table(summary_rows(students), [85, 125, 90, 65, 70, 60])])
