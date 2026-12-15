from pathlib import Path
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.section import WD_SECTION
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.colors import HexColor
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak


OUT = Path(r"C:\Users\Shuvo\Downloads")

slides = [
    (
        "Slide 1 — Title and introduction",
        "0:00–0:40",
        "Good morning, respected session chair, reviewers, and participants. "
        "I am Md. Ahadul Haque Suvo from Aviation and Aerospace University, Bangladesh. "
        "Today I am presenting our work, titled ‘Bellman-Guided Warm-Start Search for LSTM "
        "Configuration in ECG Forecasting,’ co-authored with Mohana Chowdhury. Our goal is to "
        "develop a reproducible and leakage-controlled framework for sequential LSTM configuration "
        "search, while making checkpoint reuse, uncertainty, and computational cost fully visible."
    ),
    (
        "Slide 2 — Research opportunity and contributions",
        "0:40–1:30",
        "Sequential hyperparameter searches frequently discard trained weights, even when two "
        "candidate LSTMs differ by only one local architectural choice. Reusing a compatible "
        "checkpoint may preserve useful temporal representations and reduce repeated learning. "
        "However, it also creates an important methodological challenge: the measured validation "
        "loss can reflect both the current architecture and the training history inherited from a "
        "previous candidate. We address this challenge in three ways. First, we formulate a compact "
        "and transparent Bellman-guided search. Second, we introduce a validation gate that directly "
        "compares inherited and freshly initialized branches. Third, we use controlled ablations and "
        "common final retraining to separate controller, optimizer, and checkpoint-age effects."
    ),
    (
        "Slide 3 — Forecasting task and leakage controls",
        "1:30–2:25",
        "We use ECG5000 as a one-step signal-forecasting benchmark. Each ECG beat contains 140 "
        "samples. From a history window of 20 standardized amplitudes, the LSTM predicts the next "
        "standardized amplitude. The diagnostic class label is not an input and is not a prediction "
        "target. The official archive contains 500 development traces and 4,500 test traces. For "
        "each seed, we first divide the development traces into trace-disjoint training and validation "
        "sets. Only after this partition do we generate windows. The scaler is fitted exclusively on "
        "training-trace samples and then applied to validation and test data. This ordering prevents "
        "overlapping windows from the same trace from crossing development subsets. Most importantly, "
        "the official test partition is not accessed during controller learning, early stopping, or "
        "architecture selection."
    ),
    (
        "Slide 4 — The 18-state Bellman search",
        "2:25–3:20",
        "The controller state is defined by hidden width, recurrent depth, and dropout. Hidden width "
        "takes values 32, 64, or 128; depth is one or two layers; and dropout is zero, 0.2, or 0.4. "
        "Their Cartesian product gives 18 states. Seven local actions increase or decrease one "
        "coordinate, or preserve the current state. The reward is the negative validation MSE, and "
        "the tabular Q-values are updated through the standard Bellman rule. We run 12 search episodes. "
        "Each candidate branch receives three epochs, with epsilon equal to 0.5, learning rate alpha "
        "equal to 0.4, and discount factor gamma equal to 0.8. After search, the minimum-validation-MSE "
        "configuration is selected. All search weights are then discarded, and the selected LSTM is "
        "retrained from scratch with Adam for at most 50 epochs and early stopping patience of five."
    ),
    (
        "Slide 5 — Validation-gated checkpoint inheritance",
        "3:20–4:15",
        "This slide shows the central warm-start mechanism. After a local action proposes the next "
        "configuration, we compare the tensor shapes of the candidate model with the previous checkpoint. "
        "If the shapes are incompatible, the candidate is trained from a fresh initialization. If the "
        "shapes match, we instantiate two branches: one inherited and one fresh. Both receive exactly "
        "the same three-epoch budget, and the branch with lower validation MSE becomes the next checkpoint. "
        "The selected validation loss supplies the reward for the Bellman update. This gate turns the "
        "reuse decision into an observable local counterfactual instead of assuming that compatible "
        "weights are always beneficial. It is an empirical safeguard rather than a theoretical guarantee, "
        "and we explicitly include its additional gradient updates in the compute accounting."
    ),
    (
        "Slide 6 — Controlled five-arm design",
        "4:15–5:10",
        "To isolate the contribution of each implementation choice, we evaluate five arms over the "
        "same partitions and the five declared seeds 11, 22, 33, 44, and 55. The primary arm combines "
        "Q-learning, Adam, and validation-gated reuse. A matched random controller isolates the effect "
        "of Q-learning. Replacing Adam with SGD isolates the search optimizer. A cold-start arm removes "
        "reuse, while a direct-reuse arm removes the validation gate. The state space, action set, reward, "
        "episode budget, and data are otherwise fixed. After search, every selected architecture is "
        "reinitialized and trained under the same final Adam and early-stopping protocol. We report "
        "seed-level means, 95 percent Student-t interval half-widths, and mean gradient-update counts. "
        "This design allows predictive quality and search cost to be interpreted together."
    ),
    (
        "Slide 7 — Controlled forecasting results",
        "5:10–6:25",
        "Across all five controlled variants, the final predictors retain strong forecasting performance. "
        "The primary Q-learning, Adam, and validation-gated arm achieves a test MSE of 0.02355 plus or "
        "minus 0.00162, and an R-squared value of 0.9616 plus or minus 0.0026. The cold-start Q-learning "
        "arm obtains the best numerical MSE, 0.02288 plus or minus 0.00092, with R-squared equal to "
        "0.9627 plus or minus 0.0015. The random-controller, SGD-search, and direct-reuse arms remain "
        "within the same narrow performance range. The 95 percent intervals overlap, so the responsible "
        "interpretation is not a winner-take-all ranking. Instead, the result demonstrates that the "
        "leakage-controlled pipeline consistently identifies high-quality LSTM configurations while "
        "exposing the uncertainty around small numerical differences. This is important because it "
        "prevents optimizer history or accumulated checkpoint age from being mistaken for an architectural advantage."
    ),
    (
        "Slide 8 — Accuracy and compute trade-off",
        "6:25–7:15",
        "The compute analysis adds a practical perspective. The primary validation-gated arm averages "
        "4,128 gradient updates, compared with 3,320 for cold start. Therefore, the gate introduces a "
        "premium of 808 updates in this comparison. Direct reuse uses 3,344 updates, while the other "
        "gated variants exceed 4,100. Wall-clock time is noisier because the experiments ran on shared "
        "CPU resources, so update count is the more portable measure. The practical conclusion is that "
        "validation-gated inheritance offers an explicit safeguard against harmful local transfer, but "
        "its cost should be budgeted. The framework makes this safety-versus-compute choice transparent."
    ),
    (
        "Slide 9 — Contribution, scope, and next validation",
        "7:15–8:15",
        "The study delivers four concrete outcomes: trace-disjoint development splitting, train-only "
        "normalization, untouched official test evaluation, and an auditable ablation of controller, "
        "optimizer, reuse, and gating choices. It also reports uncertainty and optimization cost together. "
        "The scope is intentionally precise. ECG5000 originates from a single source record, five seeds "
        "provide limited statistical precision, the tabular controller does not scale gracefully to a "
        "large action space, and the endpoint is one-step amplitude forecasting rather than diagnosis. "
        "The next validation frontier is therefore clear: larger paired-seed studies with matched gradient "
        "budgets, external multi-patient and multi-lead cohorts, and modern forecasting and HPO baselines "
        "evaluated on the identical endpoint. Clinical interpretation would additionally require prospectively "
        "defined clinical outcomes and appropriate expert governance."
    ),
    (
        "Slide 10 — Take-home messages",
        "8:15–8:55",
        "To conclude, Bellman-guided search makes local LSTM configuration decisions transparent. "
        "Validation-gated reuse makes checkpoint-transfer decisions directly auditable. Common final "
        "retraining separates architecture quality from inherited optimization age. Finally, reporting "
        "uncertainty together with gradient-update cost enables evidence-based hyperparameter-search design. "
        "Our contribution is therefore not only a forecasting result, but a reproducible framework for "
        "evaluating when sequential checkpoint reuse is justified and what it costs. Thank you very much "
        "for your attention. I welcome your questions."
    ),
]

title = "Conference Presentation Speech — Paper 93"
subtitle = "Bellman-Guided Warm-Start Search for LSTM Configuration in ECG Forecasting"

# Plain text
txt_lines = [title, subtitle, "Presenter: Md. Ahadul Haque Suvo", "Target duration: approximately 9 minutes", ""]
for heading, timing, body in slides:
    txt_lines.extend([f"{heading}  [{timing}]", body, ""])
txt_lines.extend([
    "Delivery reminders",
    "- Speak at approximately 125–135 words per minute.",
    "- Pause briefly after each result rather than reading numbers too quickly.",
    "- Say 'R squared' for R² and 'mean squared error' the first time MSE appears.",
    "- Keep the interpretation confident but evidence-calibrated.",
])
txt_path = OUT / "93_conference_speech.txt"
txt_path.write_text("\n".join(txt_lines), encoding="utf-8")

# DOCX
doc = Document()
sec = doc.sections[0]
sec.top_margin = Inches(0.65)
sec.bottom_margin = Inches(0.65)
sec.left_margin = Inches(0.75)
sec.right_margin = Inches(0.75)
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run(title)
r.bold = True
r.font.size = Pt(20)
r.font.color.rgb = RGBColor(11, 31, 58)
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run(subtitle)
r.bold = True
r.font.size = Pt(13)
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("Presenter: Md. Ahadul Haque Suvo  |  Target duration: approximately 9 minutes")
r.font.size = Pt(10.5)
for heading, timing, body in slides:
    h = doc.add_paragraph()
    h.paragraph_format.space_before = Pt(10)
    h.paragraph_format.space_after = Pt(3)
    rr = h.add_run(f"{heading}  [{timing}]")
    rr.bold = True
    rr.font.size = Pt(13)
    rr.font.color.rgb = RGBColor(162, 26, 97)
    p = doc.add_paragraph(body)
    p.paragraph_format.line_spacing = 1.15
    p.paragraph_format.space_after = Pt(5)
    for run in p.runs:
        run.font.size = Pt(11)
doc.add_heading("Delivery reminders", level=1)
for item in [
    "Speak at approximately 125–135 words per minute.",
    "Pause briefly after each result rather than reading numbers too quickly.",
    "Say ‘R squared’ for R² and ‘mean squared error’ the first time MSE appears.",
    "Keep the interpretation confident but evidence-calibrated.",
]:
    p = doc.add_paragraph(item, style="List Bullet")
    for run in p.runs:
        run.font.size = Pt(10.5)
docx_path = OUT / "93_conference_speech.docx"
doc.save(docx_path)

# PDF
pdfmetrics.registerFont(TTFont("Arial", r"C:\Windows\Fonts\arial.ttf"))
pdfmetrics.registerFont(TTFont("Arial-Bold", r"C:\Windows\Fonts\arialbd.ttf"))
styles = getSampleStyleSheet()
styles.add(ParagraphStyle(name="SpeechTitle", fontName="Arial-Bold", fontSize=18, leading=22,
                          alignment=TA_CENTER, textColor=HexColor("#0B1F3A"), spaceAfter=8))
styles.add(ParagraphStyle(name="SpeechSub", fontName="Arial-Bold", fontSize=11.5, leading=15,
                          alignment=TA_CENTER, textColor=HexColor("#172033"), spaceAfter=5))
styles.add(ParagraphStyle(name="SlideHead", fontName="Arial-Bold", fontSize=12.5, leading=16,
                          textColor=HexColor("#A21A61"), spaceBefore=9, spaceAfter=4))
styles.add(ParagraphStyle(name="SpeechBody", fontName="Arial", fontSize=10.4, leading=14.4,
                          textColor=HexColor("#172033"), spaceAfter=5))
styles.add(ParagraphStyle(name="Small", fontName="Arial", fontSize=9.5, leading=13,
                          textColor=HexColor("#596579"), alignment=TA_CENTER, spaceAfter=8))
pdf_path = OUT / "93_conference_speech.pdf"
pdf = SimpleDocTemplate(str(pdf_path), pagesize=A4, rightMargin=17*mm, leftMargin=17*mm,
                        topMargin=15*mm, bottomMargin=15*mm,
                        title=title, author="Md. Ahadul Haque Suvo")
story = [Paragraph(title, styles["SpeechTitle"]), Paragraph(subtitle, styles["SpeechSub"]),
         Paragraph("Presenter: Md. Ahadul Haque Suvo &nbsp; | &nbsp; Target duration: approximately 9 minutes", styles["Small"])]
for heading, timing, body in slides:
    story.append(Paragraph(f"{heading} &nbsp; [{timing}]", styles["SlideHead"]))
    story.append(Paragraph(body, styles["SpeechBody"]))
story.append(Spacer(1, 8))
story.append(Paragraph("Delivery reminders", styles["SlideHead"]))
for item in [
    "• Speak at approximately 125–135 words per minute.",
    "• Pause briefly after each result rather than reading numbers too quickly.",
    "• Say ‘R squared’ for R² and ‘mean squared error’ the first time MSE appears.",
    "• Keep the interpretation confident but evidence-calibrated.",
]:
    story.append(Paragraph(item, styles["SpeechBody"]))
pdf.build(story)

word_count = sum(len(body.split()) for _, _, body in slides)
print(txt_path)
print(docx_path)
print(pdf_path)
print(f"Speech words: {word_count}")
