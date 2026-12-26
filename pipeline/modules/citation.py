"""How to cite IntonaSphere AI.

Every run prints this request, writes it to CITATION.txt in the output folder
and puts it in the README and PARAMETERS sheets of intonasphere_results.xlsx.
The citation itself is not translated: it is a reference, and stays the same
in every language. Keep it in step with CITATION.cff and the README.
"""
from pathlib import Path

from .i18n import t as tr

CITATION_APA = (
    "Okoroji, J. U. (2026). IntonaSphere AI: A transcription and Praat-based prosody "
    "analysis toolkit (Version 0.3.1) [Computer software]. Department of Modern Languages "
    "and Classics, Barefield College of Arts and Sciences, The University of Alabama; "
    "Zenodo. https://doi.org/10.5281/zenodo.23290622"
)


def request() -> str:
    """One line asking for the citation, in the current language."""
    return tr('If you use IntonaSphere AI or its results in published work, please cite it:')


def text() -> str:
    """The request followed by the citation, for printing or a text file."""
    return request() + "\n" + CITATION_APA


def write(folder) -> Path:
    """Write CITATION.txt into an output folder and return its path."""
    p = Path(folder) / "CITATION.txt"
    p.write_text(text() + "\n", encoding="utf-8")
    return p
