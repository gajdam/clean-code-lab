from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Tuple
import xml.etree.ElementTree as ET

from .utils import normalize_plate


@dataclass(frozen=True)
class GT:
    filename: str
    bbox_xyxy: Tuple[float, float, float, float]
    plate_text: str


def load_cvat_annotations(xml_path: str) -> Dict[str, GT]:
    """
    CVAT XML:
    <image name="1.jpg"...>
      <box xtl=".." ytl=".." xbr=".." ybr="..">
        <attribute name="plate number">SCZ26114</attribute>
      </box>
    </image>
    """
    tree = ET.parse(xml_path)
    root = tree.getroot()

    out: Dict[str, GT] = {}
    for img in root.findall("image"):
        name = img.attrib.get("name")
        if not name:
            continue

        box = img.find("box")
        if box is None:
            continue

        xtl = float(box.attrib["xtl"])
        ytl = float(box.attrib["ytl"])
        xbr = float(box.attrib["xbr"])
        ybr = float(box.attrib["ybr"])

        plate_attr = ""
        for attr in box.findall("attribute"):
            if attr.attrib.get("name") == "plate number":
                plate_attr = (attr.text or "").strip()
                break

        out[name] = GT(
            filename=name,
            bbox_xyxy=(xtl, ytl, xbr, ybr),
            plate_text=normalize_plate(plate_attr),
        )

    return out
