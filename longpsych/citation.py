"""How to cite LongPsych. The DOI and the article are placeholders until they exist; update them together with CITATION.cff and the READMEs."""
from . import __version__

DOI='10.5281/zenodo.XXXXXXX'  # placeholder: Zenodo DOI is assigned when the repository is made public
SOFTWARE=f'Bai, S. (2026). LongPsych: A desktop workbench for longitudinal data analysis in psychology (Version {__version__}) [Computer software]. South China Normal University. https://doi.org/{DOI}'
ARTICLE='Bai, S. (in preparation). LongPsych: A desktop workbench for longitudinal data analysis in psychology. Behavior Research Methods.'
BIBTEX=f'''@software{{bai_longpsych_2026,
  author    = {{Bai, Shuliang}},
  title     = {{LongPsych: A desktop workbench for longitudinal data analysis in psychology}},
  version   = {{{__version__}}},
  year      = {{2026}},
  publisher = {{South China Normal University}},
  doi       = {{{DOI}}},
  url       = {{https://github.com/shuliang-bai/LongPsych}}
}}'''
NOTE_ZH='DOI 与论文信息为占位，待 Zenodo 存档和论文发表后更新。分析由 Mplus 估计，请同时引用所用的 Mplus 版本（Muthén & Muthén）。'
NOTE_EN='The DOI and article details are placeholders and will be updated after Zenodo archiving and publication. Estimation is done by Mplus; please also cite the Mplus version you used (Muthén & Muthén).'

def citation_text():
    """Bilingual plain-text citation, used on the home page and in exported report packages."""
    return '\n\n'.join(['如何引用 LongPsych / How to cite LongPsych',SOFTWARE,ARTICLE,BIBTEX,NOTE_ZH,NOTE_EN])+'\n'
