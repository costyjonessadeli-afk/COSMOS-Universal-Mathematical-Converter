"""Best-effort LaTeX -> MathML -> Office Math Markup Language conversion."""
def latex_to_omml(latex):
    try:
        import latex2mathml.converter
        from lxml import etree
        from mathml2omml import convert
        mathml = latex2mathml.converter.convert(latex)
        omml_xml = convert(mathml)
        element = etree.fromstring(omml_xml.encode("utf-8") if isinstance(omml_xml, str) else omml_xml)
        return element
    except Exception:
        return None
