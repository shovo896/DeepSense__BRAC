from pathlib import Path

from PIL import Image
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (
    Image as RLImage,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)
from reportlab.pdfgen.canvas import Canvas


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "csi_image_research_summary.pdf"
ARCH = ROOT / "final_image_proxy_csi_geometry_architecture.png"


def page_footer(canvas: Canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.HexColor("#667085"))
    canvas.drawString(1.4 * cm, 0.8 * cm, "CSI-Image Beam Prediction Research Summary")
    canvas.drawRightString(A4[0] - 1.4 * cm, 0.8 * cm, f"Page {doc.page}")
    canvas.restoreState()


def scaled_image(path: Path, max_width, max_height):
    with Image.open(path) as img:
        w, h = img.size
    scale = min(max_width / w, max_height / h)
    return RLImage(str(path), width=w * scale, height=h * scale)


def box_table(rows, widths):
    table = Table(rows, colWidths=widths, hAlign="CENTER")
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1f4e79")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#c9d4e2")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f7f9fc")]),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 5),
                ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    return table


def architecture_flow(styles):
    p = lambda text: Paragraph(text, styles["Flow"])
    rows = [
        [p("Camera image<br/>224 x 224 RGB"), p("EfficientNet-B3 backbone<br/>image feature"), p("Image projection / classifier head")],
        [p("Proxy CSI vector<br/>11 normalized columns"), p("CSI MLP encoder<br/>radio feature"), p("Image + CSI concat<br/>512 -> 256")],
        [p("Geometry vector<br/>15 engineered columns"), p("Geometry encoder<br/>LayerNorm -> 128 -> 96"), p("Final fusion classifier<br/>352 -> 768 -> 384 -> 32 beams")],
    ]
    table = Table(rows, colWidths=[5.1 * cm, 5.1 * cm, 6.0 * cm], rowHeights=[2.05 * cm] * 3)
    table.setStyle(
        TableStyle(
            [
                ("BOX", (0, 0), (-1, -1), 0.8, colors.HexColor("#1f4e79")),
                ("INNERGRID", (0, 0), (-1, -1), 0.6, colors.HexColor("#c9d4e2")),
                ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#eaf2f8")),
                ("BACKGROUND", (1, 0), (1, -1), colors.HexColor("#eef7ed")),
                ("BACKGROUND", (2, 0), (2, -1), colors.HexColor("#fff4e6")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("LEFTPADDING", (0, 0), (-1, -1), 7),
                ("RIGHTPADDING", (0, 0), (-1, -1), 7),
            ]
        )
    )
    return table


def main():
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="TitleCenter", parent=styles["Title"], alignment=TA_CENTER, fontSize=20, leading=24))
    styles.add(ParagraphStyle(name="Subtle", parent=styles["Normal"], textColor=colors.HexColor("#475467"), leading=13))
    styles.add(ParagraphStyle(name="H1x", parent=styles["Heading1"], fontSize=15, leading=18, spaceBefore=8, spaceAfter=8))
    styles.add(ParagraphStyle(name="H2x", parent=styles["Heading2"], fontSize=12, leading=15, spaceBefore=6, spaceAfter=4))
    styles.add(ParagraphStyle(name="Bodyx", parent=styles["BodyText"], fontSize=9.5, leading=13, alignment=TA_LEFT))
    styles.add(ParagraphStyle(name="Flow", parent=styles["BodyText"], fontSize=8.4, leading=10, alignment=TA_CENTER))

    doc = SimpleDocTemplate(
        str(OUT),
        pagesize=A4,
        rightMargin=1.4 * cm,
        leftMargin=1.4 * cm,
        topMargin=1.25 * cm,
        bottomMargin=1.3 * cm,
        title="CSI-Image Beam Prediction Research Summary",
    )
    story = []

    story.append(Paragraph("CSI-Image Beam Prediction Research Summary", styles["TitleCenter"]))
    story.append(Paragraph("Notebook analyzed: csi-image.ipynb", styles["Subtle"]))
    story.append(Spacer(1, 0.35 * cm))
    story.append(
        Paragraph(
            "This document summarizes the implemented research pipeline for image-assisted beam prediction using "
            "camera images, geometry-derived proxy CSI, and position/trajectory geometry features. It is structured "
            "so the content can be reused while drafting a research paper.",
            styles["Bodyx"],
        )
    )
    story.append(Spacer(1, 0.25 * cm))
    story.append(
        box_table(
            [
                ["Item", "Notebook Implementation"],
                ["Task", "32-class beam index prediction from scenario 23 data"],
                ["Inputs", "Camera image, position-derived geometry, geometry-derived proxy CSI"],
                ["Dataset size", "11,387 images indexed; train 6,832, validation 3,416, official test 1,139"],
                ["Main backbone", "tf_efficientnet_b3_ns from timm"],
                ["Best fusion result", "Image + CSI concat: 86.57% Top-1, 99.65% Top-3, 99.91% Top-5"],
            ],
            [4.3 * cm, 12.2 * cm],
        )
    )

    story.append(Paragraph("What Was Implemented", styles["H1x"]))
    bullets = [
        "Mounted Google Drive in Colab, copied and freshly extracted scenario23_dev_w_resources.zip to avoid stale partial extraction.",
        "Resolved fixed train/validation/test image CSVs and corresponding position CSVs, then aligned image rows with position rows by index.",
        "Built a filename-to-path index over unit1 camera data and verified that all official test image paths exist.",
        "Merged image and position data, mapped beam labels to 32 classes, and combined train + validation for training while keeping official test separate.",
        "Engineered 15 geometry features and 11 proxy CSI/radio features from x-y position coordinates.",
        "Applied train-only z-score normalization for geometry/proxy features and train-only min-max scaling for absolute proxy CSI values.",
        "Built PyTorch Dataset/DataLoader pipelines with image augmentation for training and deterministic resizing/normalization for testing.",
        "Implemented image-only, CSI-only, image+CSI fusion, and image+CSI+geometry fusion models for ablation.",
        "Trained/evaluated models using Top-1, Top-3, and Top-5 accuracy and saved best checkpoints to Google Drive.",
        "Generated architecture visualization and beam-position visualization for reporting.",
    ]
    for b in bullets:
        story.append(Paragraph(f"- {b}", styles["Bodyx"]))

    story.append(Paragraph("Feature Engineering", styles["H1x"]))
    story.append(
        box_table(
            [
                ["Feature group", "Columns / Formula"],
                ["Geometry", "x, y, r, theta, sin(theta), cos(theta), x^2, y^2, xy, dx, dy, speed, heading, sin(heading), cos(heading)"],
                ["Proxy CSI", "real=x, imag=y, abs=sqrt(x^2+y^2), phase=atan2(y,x), phase sin/cos"],
                ["Channel proxies", "phase_shift=2*pi*distance, path_loss=1/(distance+1e-6), log_distance=log1p(distance), channel real/imag"],
                ["Important limitation", "These are geometry-derived proxy CSI values, not measured CSI samples directly captured by RF hardware."],
            ],
            [4.0 * cm, 12.5 * cm],
        )
    )

    story.append(PageBreak())
    story.append(Paragraph("Model Architecture", styles["H1x"]))
    story.append(architecture_flow(styles))
    story.append(Spacer(1, 0.35 * cm))
    story.append(
        Paragraph(
            "Final architecture logic: image -> EfficientNet-B3 -> image feature; proxy CSI vector -> MLP encoder -> CSI feature; "
            "image and CSI are concatenated and refined to a 256-dimensional representation; geometry is encoded separately to "
            "a 96-dimensional representation; final classifier predicts 32 beam classes.",
            styles["Bodyx"],
        )
    )
    story.append(Spacer(1, 0.25 * cm))
    story.append(
        box_table(
            [
                ["Module", "Implementation details"],
                ["Image branch", "tf_efficientnet_b3_ns, pretrained, num_classes=0; early layers frozen in the PINN concat run"],
                ["CSI branch", "MLP encoder over normalized proxy CSI/radio vector"],
                ["Image + CSI fusion", "concat(image feature, CSI feature) -> Linear 512 -> Linear 256"],
                ["Geometry branch", "LayerNorm(geometry_dim) -> Linear 128 -> GELU -> Dropout -> Linear 96 -> GELU"],
                ["Final classifier", "LayerNorm(352) -> Dropout -> Linear 768 -> GELU -> Dropout -> Linear 384 -> GELU -> Dropout -> Linear 32"],
                ["Loss / optimizer", "CrossEntropyLoss; AdamW with cosine annealing used in later fusion experiments"],
            ],
            [4.4 * cm, 12.0 * cm],
        )
    )

    story.append(PageBreak())
    story.append(Paragraph("Architecture Diagram Generated From Notebook", styles["H1x"]))
    if ARCH.exists():
        story.append(scaled_image(ARCH, 17.0 * cm, 18.0 * cm))
    else:
        story.append(Paragraph("Architecture PNG was not found in the repository.", styles["Bodyx"]))

    story.append(PageBreak())
    story.append(Paragraph("Experimental Results", styles["H1x"]))
    story.append(
        box_table(
            [
                ["Model / Experiment", "Epochs", "Top-1", "Top-3", "Top-5", "Notes"],
                ["EfficientNet-B3 concat + low-weight PINN", "24", "83.49%", "98.95%", "99.74%", "Final test result"],
                ["CSI-only classifier", "100", "58.82%", "91.13%", "97.81%", "Final result; best Top-1 60.32% at epoch 88"],
                ["Image-only classifier", "20", "84.64%", "99.74%", "99.82%", "Final result; best Top-1 85.43% at epoch 17"],
                ["Image + CSI concat", "20", "86.57%", "99.65%", "99.91%", "Best Top-1 at epoch 11"],
                ["Image + CSI + geometry concat", "32", "86.39%", "99.30%", "99.82%", "Best Top-1 at epoch 24"],
            ],
            [4.7 * cm, 1.6 * cm, 1.6 * cm, 1.6 * cm, 1.6 * cm, 5.5 * cm],
        )
    )
    story.append(Spacer(1, 0.25 * cm))
    story.append(
        Paragraph(
            "Interpretation: the proxy CSI-only branch is weaker than vision, while image+CSI fusion improves over the image-only baseline "
            "by roughly 1.14 percentage points in best Top-1 accuracy. Adding geometry in the current frozen-fusion setup produced a very "
            "similar Top-1 score but did not exceed the image+CSI concat best result.",
            styles["Bodyx"],
        )
    )

    story.append(Paragraph("Research Paper Drafting Notes", styles["H1x"]))
    notes = [
        "Suggested title: Multimodal Beam Prediction Using Camera Images and Geometry-Derived Proxy CSI.",
        "Problem statement: predict the best beam index in a mmWave scenario using visual and spatial context.",
        "Method section: describe official scenario split, image preprocessing, position-based feature engineering, proxy CSI construction, normalization, and late-fusion neural architecture.",
        "Ablation section: compare CSI-only, image-only, image+CSI, and image+CSI+geometry to show contribution of each modality.",
        "Threats to validity: clearly state that proxy CSI is derived from geometry and should not be presented as measured RF CSI.",
        "Future work: replace proxy CSI with measured CSI, evaluate cross-scenario generalization, add confidence calibration, and test robustness under image corruption or occlusion.",
    ]
    for n in notes:
        story.append(Paragraph(f"- {n}", styles["Bodyx"]))

    story.append(Paragraph("Reusable Method Paragraph", styles["H2x"]))
    story.append(
        Paragraph(
            "We propose a multimodal beam prediction pipeline that combines camera imagery with position-derived radio and geometry cues. "
            "The image stream is encoded using an EfficientNet-B3 backbone, while proxy CSI and geometry vectors are processed through "
            "separate multilayer perceptrons. The branch embeddings are concatenated and passed through fully connected layers to predict "
            "one of 32 beam classes. Experiments on the official scenario 23 split show that image+CSI fusion achieves the strongest Top-1 "
            "accuracy among the tested variants, outperforming the image-only and CSI-only baselines.",
            styles["Bodyx"],
        )
    )

    doc.build(story, onFirstPage=page_footer, onLaterPages=page_footer)
    print(OUT)


if __name__ == "__main__":
    main()
