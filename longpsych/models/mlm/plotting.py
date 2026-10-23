"""Within/between mediation diagrams from parsed, unstandardized estimates."""
import math
import textwrap
from matplotlib.figure import Figure
from matplotlib.patches import Rectangle, FancyArrowPatch


def mediation_labels(rows, level, publishable=True):
    def number(row, key):
        value = row.get(key) if row else None
        return f'{value:.3f}' if isinstance(value, (int, float)) and math.isfinite(value) else '—'
    def path(target, term, label):
        found = [r for r in rows if r['level'] == level and r['section'] == 'ON' and r['target'] == target and r['term'] == term]
        row = found[0] if len(found) == 1 else None
        p = row.get('p') if row else None
        stars = ('***' if p < .001 else '**' if p < .01 else '*' if p < .05 else '') if publishable and isinstance(p, (int, float)) and 0 <= p <= 1 else ''
        return label + ' = ' + number(row, 'estimate') + stars
    indirect = [r for r in rows if r['level'] == 'DERIVED' and r['term'] == ('IB' if level == 'BETWEEN' else 'IW')]
    row = indirect[0] if len(indirect) == 1 else None
    return [path('MM', 'XX', 'a'), path('YY', 'MM', 'b'), path('YY', 'XX', 'c′'),
            'Indirect effect ab = ' + number(row, 'estimate') + '    95% CI [' + number(row, 'ci_lower') + ', ' + number(row, 'ci_upper') + ']']


def mediation_figure(c, rows, diagnostics, out):
    font = 'DejaVu Sans'
    fig = Figure(figsize=(11, 8.8), facecolor='white')
    ax = fig.add_axes([.04, .17, .92, .81]); ax.set(xlim=(0, 1), ylim=(0, 1)); ax.axis('off')
    valid = diagnostics.get('publishable', False)
    for level, offset, heading in [('BETWEEN', .51, 'Level 2 (Between-person)'), ('WITHIN', 0, 'Level 1 (Within-person)')]:
        ax.text(.015, offset+.455, heading, fontsize=13, fontfamily=font, weight='bold')
        labels = mediation_labels(rows, level, valid)
        for x, y, role in [(.04, .17, 'x'), (.39, .32, 'm'), (.74, .17, 'y')]:
            y += offset
            ax.add_patch(Rectangle((x, y), .22, .095, fill=False, lw=1.5))
            name = '\n'.join(textwrap.wrap(str(c[role]), width=16))
            ax.text(x+.11, y+.0475, role.upper()+' · '+name, ha='center', va='center', fontsize=max(8, 12-len(name)//30), fontfamily=font)
        for start, end in [((.15,.265),(.39,.355)), ((.61,.355),(.85,.265)), ((.26,.2175),(.74,.2175))]:
            ax.add_patch(FancyArrowPatch((start[0], start[1]+offset), (end[0], end[1]+offset), arrowstyle='->', mutation_scale=16, lw=1.4, color='#222222'))
        for x, y, label in [(.25,.35,labels[0]),(.75,.35,labels[1]),(.5,.242,labels[2])]:
            ax.text(x, y+offset, label, ha='center', fontsize=12, fontfamily=font, bbox=dict(facecolor='white', edgecolor='none', pad=2))
        ax.text(.5, offset+.085, labels[3], ha='center', fontsize=12, fontfamily=font)
    ax.plot([.01,.99],[.495,.495], linestyle=(0,(5,4)), color='#888888', lw=1)
    notes = [c['sample_type'] + ' | Unstandardized estimates (B).',
             "a, b: mediation paths; c′: direct effect. * p < .05, ** p < .01, *** p < .001.",
             'Indirect effects: Delta-method 95% CIs, not bootstrap CIs. Same-day associations do not establish causality.']
    if c.get('time_trend') or c.get('covariates'):
        notes.append('Time-trend/covariate paths are omitted for clarity; see Methods and Table 4 for the full model.')
    if not valid: notes.append('DIAGNOSTIC ONLY: required checks failed. No substantive conclusions; inspect the original output.')
    fig.text(.055,.125,'\n'.join(notes), fontsize=9, fontfamily=font, va='top', linespacing=1.7)
    for ext in ('png','svg'): fig.savefig(out/('figure2_mlm_mediation.'+ext), dpi=200)
    return fig
