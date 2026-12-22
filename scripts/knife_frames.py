"""Independent DaSCI frames, never treated as contiguous video."""

from xml.etree import ElementTree
import json
import cv2
from backend.app.core.settings import ROOT, defaults
from backend.app.vision.detection import YoloX
from backend.app.services.evaluation import box_metrics


def evaluate():
    model = YoloX(defaults())
    data = ROOT / "datasets/cctv/dasci"
    truth = []
    predicted = []
    for label in sorted(data.glob("*.xml")):
        tree = ElementTree.parse(label)
        file = data / (
            label.stem + (".JPG" if label.stem.startswith("DSC") else ".jpg")
        )
        if not file.is_file():
            continue
        image = cv2.imread(str(file))
        assert image.shape[:2] == tuple(
            int(tree.findtext("size/" + k)) for k in ("height", "width")
        )
        for obj in tree.findall("object"):
            if obj.findtext("name") != "knife":
                continue
            box = tuple(
                int(obj.findtext("bndbox/" + key))
                for key in ("xmin", "ymin", "xmax", "ymax")
            )
            truth.append((file.name, 0, "knife", box, None, 1.0))
        _, boxes = model.analyze(image, True)
        predicted.extend((file.name, 0, "knife", b.xyxy, None, b.score) for b in boxes)
        print(file.name, len(boxes), flush=True)
    if not truth:
        raise ValueError("No annotated examples")
    return dict(
        samples=sorted(set(t[0] for t in truth)), metrics=box_metrics(truth, predicted)
    )


if __name__ == "__main__":
    report = evaluate()
    print(report["metrics"])
    (ROOT / "reports/knife_frames.json").write_text(json.dumps(report, indent=2))
