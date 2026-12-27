"""Small LaTeX-to-OMML adapter. Uses latex2mathml + mathml2omml XSLT when installed."""
from pathlib import Path
from lxml import etree
import latex2mathml.converter

XSL_PATH = Path(__file__).parent / "MML2OMML.XSL"

def latex_to_omml(latex):
    if not XSL_PATH.exists():
        return None
    mathml = latex2mathml.converter.convert(latex.strip().strip("$"))
    mathml_root = etree.fromstring(mathml.encode("utf-8"))
    xslt_root = etree.parse(str(XSL_PATH))
    transform = etree.XSLT(xslt_root)
    omml = transform(mathml_root)
    return etree.tostring(omml.getroot(), encoding="unicode")
