"""Small escaped Markdown renderer for local reports and the bundled manual."""
from ..i18n import tr,trf
import html,re
from urllib.parse import urlparse
STYLE='''*{box-sizing:border-box}html{scroll-behavior:smooth}body{font:16px/1.8 system-ui,-apple-system,"PingFang SC","Microsoft YaHei",sans-serif;color:#253946;background:#f4f7f8;margin:0}main{max-width:1120px;margin:32px auto;background:white;padding:36px 44px;border-radius:12px}h1{font-size:30px;line-height:1.4;margin:0 0 22px}h2{font-size:23px;margin:38px 0 16px;border-bottom:2px solid #dce9eb;padding-bottom:8px;color:#245765}h3{font-size:18px;margin:24px 0 10px}p{margin:10px 0 16px}li{margin:7px 0}blockquote{margin:20px 0;padding:12px 18px;border-left:4px solid #38848a;background:#eef6f7}blockquote p{margin:0}pre{white-space:pre-wrap;overflow-wrap:anywhere;padding:18px;background:#f1f4f6;font:14px/1.65 monospace}code{background:#f1f4f6;padding:1px 4px}a{color:#1f6d87}img{max-width:100%;height:auto}.table-wrap{overflow-x:auto;margin:16px 0 24px;border:1px solid #dce3e7;border-radius:6px}table{border-collapse:collapse;min-width:100%;font-size:14px}td,th{text-align:left;vertical-align:top;padding:10px 12px;border-bottom:1px solid #e3e9ec;white-space:normal}th{background:#eef4f5;color:#244953}tr:nth-child(even){background:#fafcfc}.toc{background:#edf4f5;padding:18px 24px;border-radius:8px}.toc a{display:inline-block;margin-right:18px}.badge{font-size:13px;color:#5e7480}.figure{margin:24px 0}.footnote{font-size:14px;color:#516977}@media(max-width:700px){main{margin:0;padding:22px 16px;border-radius:0}h1{font-size:25px}h2{font-size:21px}}@media print{body{background:white}main{margin:0;max-width:none;padding:0}.toc{break-after:page}h1,h2,h3{break-after:avoid}tr{break-inside:avoid}a{color:inherit}.table-wrap{overflow:visible}table{font-size:10px}td,th{padding:5px}.figure{break-inside:avoid}}'''

def inline(s):
    s=html.escape(s)
    s=re.sub(r'\*\*(.+?)\*\*',r'<strong>\1</strong>',s)
    s=re.sub(r'`([^`]+)`',r'<code>\1</code>',s)
    def link(m):
        dest=html.unescape(m[2]);scheme=urlparse(dest).scheme
        return '<a href="'+html.escape(dest,quote=True)+'">'+m[1]+'</a>' if scheme in ('','https','http') else m[1]
    return re.sub(r'\[([^\]]+)\]\(([^)]+)\)',link,s)

def markdown(text,toc=False):
    lines=text.splitlines();out=[];headings=[];i=0;section=0
    while i<len(lines):
        s=lines[i].strip()
        if not s:i+=1;continue
        if s.startswith('```'):
            code=[];i+=1
            while i<len(lines) and not lines[i].startswith('```'):code.append(lines[i]);i+=1
            out.append('<pre><code>'+html.escape('\n'.join(code))+'</code></pre>');i+=1;continue
        m=re.match(r'^(#{1,3})\s+(.+)',s)
        if m:
            level=len(m[1]);section+=1;anchor='s'+str(section);out.append(f'<h{level} id="{anchor}">'+inline(m[2])+f'</h{level}>')
            if level==2:headings.append((anchor,m[2]))
            i+=1;continue
        if s.startswith('|') and i+1<len(lines) and re.fullmatch(r'[\s|:\-]+',lines[i+1]):
            header=[v.strip() for v in s.strip('|').split('|')];i+=2;rows=[]
            while i<len(lines) and lines[i].strip().startswith('|'):rows.append([v.strip() for v in lines[i].strip().strip('|').split('|')]);i+=1
            out.append('<div class="table-wrap"><table><thead><tr>'+''.join('<th>'+inline(v)+'</th>' for v in header)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+inline(v)+'</td>' for v in row)+'</tr>' for row in rows)+'</tbody></table></div>');continue
        if s.startswith('> '):out.append('<blockquote><p>'+inline(s[2:])+'</p></blockquote>');i+=1;continue
        if re.match(r'^([-*]|\d+\.)\s+',s):
            ordered=bool(re.match(r'^\d+\.',s));tag='ol' if ordered else 'ul';items=[]
            while i<len(lines) and re.match(r'^([-*]|\d+\.)\s+',lines[i].strip()):items.append(re.sub(r'^([-*]|\d+\.)\s+','',lines[i].strip()));i+=1
            out.append('<'+tag+'>'+''.join('<li>'+inline(v)+'</li>' for v in items)+'</'+tag+'>');continue
        paragraph=[s];i+=1
        while i<len(lines) and lines[i].strip() and not re.match(r'^(#|>|\||```|[-*] |\d+\. )',lines[i].strip()):paragraph.append(lines[i].strip());i+=1
        out.append('<p>'+inline(' '.join(paragraph))+'</p>')
    nav=tr('<nav class="toc"><strong>目录</strong><br>')+''.join('<a href="#'+a+'">'+html.escape(t)+'</a>' for a,t in headings)+'</nav>' if toc else ''
    return nav+'\n'.join(out)

def document(title,body):
    return '<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+html.escape(title)+'</title><style>'+STYLE+'</style></head><body><main>'+body+'</main></body></html>'
