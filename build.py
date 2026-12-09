"""Build the static knowledge tree from the two editable data files."""

from html import escape
from pathlib import Path
from urllib.parse import quote
import json
import re

root = Path(__file__).resolve().parent
data = root / 'data'
sections = json.loads((data / 'sections.json').read_text(encoding='utf-8'))

notes = {}
for line in (data / 'knowledge.txt').read_text(encoding='utf-8').splitlines():
    if not line.strip():
        continue
    if line.startswith('@'):
        section_id, page = line[1:].split('|')
        notes[section_id] = {'work': int(page), 'parts': []}
    elif line.startswith('?'):
        practice = line[1:].split('|')
        if len(practice) != 5:
            raise ValueError(f'§{section_id} 的练习需要题名、出处、题干、提示和解析')
        notes[section_id]['practice'] = practice
    else:
        notes[section_id]['parts'].append(line.split('|', 1))

if set(sections) != set(notes):
    raise ValueError('sections.json 与 knowledge.txt 的节号必须对应')

def scriptjson(obj):
    return json.dumps(obj,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')
def fmath(text):
    text=escape(text)
    text=re.sub(r'([_^])\{([^{}]+)\}|([_^])([a-zA-Z0-9α∞])',
        lambda m: '<{0}>{1}</{0}>'.format('sup' if (m[1] or m[3])=='^' else 'sub',m[2] or m[4]),text)
    return text
def fmt(text):
    text=text.replace('—','至').replace('–','至')
    if '«' not in text and ('^' in text or '_{' in text):
        return fmath(text)
    return ''.join('<span class="math">'+fmath(t[1:-1])+'</span>' if t.startswith('«') else escape(t)
        for t in re.split(r'(«[^»]+»)',text))
def el(tag,body,attrs=''):
    return f'<{tag}{(" "+attrs) if attrs else ""}>{body}</{tag}>'
def p(s):
    return el('p',fmt(s))
def a(route,label,attrs=''):
    return el('a',escape(label),f'href="#{route}" {attrs}'.strip())
def source(name,page,label):
    path = Path('references') / name
    if (root / path).is_file():
        return el('a',escape(label),f'href="{quote(path.as_posix())}#page={page}" target="_blank" rel="noopener"')
    return el('span',escape(f'{label}（{name.removesuffix(".pdf")}，PDF 第 {page} 页）'),'class="source-reference"')
def detail(title,body,code=None):
    attr='class="panel"'
    if code: attr+=f' data-case="{code}"'
    return el('article',el('h2',escape(title))+body,attr)
def panel(title,body,code=None):
    return el('li',detail(title,body,code),'class="branch"')
def branch(code,title,label,child,kind,extra=''):
    node=el('a',el('span',title,'class="node-text"')+el('span','','class="chev" aria-hidden="true"'),
        f'id="node-{code}" href="#{code}" class="node {kind}" data-node="{code}" data-title="{escape(label,quote=True)}" aria-controls="{code}-tree"')
    return '\n' + el('li',node+el('ul',child,f'class="subtree" id="{code}-tree" data-owner="{code}"'),('class="branch '+extra+'"').rstrip())
def links(items):
    return el('ul',''.join(el('li',i) for i in items),'class="links"')
def chips(items):
    return el('div',''.join(items),'class="chips"')
def folds(label,body):
    return el('details',el('summary',escape(label))+body,'class="exercise"')
def records(entries):
    return el('dl',''.join(el('div',el('dt',escape(k))+el('dd',fmt(t))) for k,t in entries),'class="records"')

TEXTBOOK='微积分  上册  第3版.pdf'
GUIDE='微积分学习指导教程第2版 [傅英定，高建 主编] 2013年版.pdf'
MAP='微积分上册解题思维图.pdf'
HANDOUT='微积分上册解题与应用讲义.pdf'
REVIEW='微积分上册总复习表.pdf'
examples={e['id']:e for d in sections.values() for e in d['examples']}
search=[]
def in_search(code,title,chapter,key=''):
    search.append([code,title,chapter,key])
def exlinks(refs):
    return [a('x'+ref,'§'+ref.split('-')[0]+' '+examples[ref]['label']+' '+examples[ref]['title']) for ref in refs]
def section_html(sec,d):
    title=d['title']
    o=notes[sec]
    in_search('s'+sec,f'§{sec} {title}',f'第 {sec[0]} 章',d['summary']+' '+ ' '.join(' '.join(r) for r in o['parts']))
    title_node=el('em',f'§{sec}')+escape(title)
    content=[]
    info=el('p',fmt(d['summary']),'class="synopsis"')+records(o['parts'])
    content.append(branch('k'+sec,'知识点与公式','知识点与公式',panel(f'§{sec} {title}',info),'node-leaf key'))
    for i,b in enumerate(d['branches'],1):
        code=f'm{sec}-{i}'
        in_search(code,b['title'],f'§{sec} {title}',b['condition']+' '+b['method'])
        query=el('strong','先判断')+fmt(b['condition'])
        method=el('strong','解题起笔')+fmt(b['method'])
        fork=el('li',el('strong','再按结果继续')+el('ul',''.join(el('li',fmt(r)) for r in b['fork']),'class="options"'))
        body=el('ol',el('li',query)+el('li',method)+fork,'class="steps"')
        if b['refs']:
            body+=el('h3','沿这条支线练')+chips(exlinks(b['refs']))
        if b['related']:
            body+=el('h3','一起用')+chips([a('s'+r,'§'+r+' '+sections[r]['title']) for r in b['related']])
        content.append(branch(code,escape(b['title']),b['title'],panel(b['title'],body),'node-leaf'))
    name,origin,question,hint,answer=o['practice']
    base=el('span',escape(origin),'class="source-note"')+p(question)+folds('看提示',el('p',fmt(hint),'class="answer"'))+folds('看解析',el('p',fmt(answer),'class="answer"'))
    matches=[]
    children=[]
    for e in d['examples']:
        eid=e['id']
        label=e['label']+' '+e['title']
        in_search('x'+eid,label,f'§{sec} {title}',e['source'])
        matches.append(a('x'+eid,label)+el('small',escape(e['source'].replace("—","至").replace("–","至"))))
        image_q=f'<img class="exercise-photo" data-exercise="{eid}" data-image-kind="0" alt="{escape(e["title"],quote=True)}的题干">'
        image_a=f'<img class="exercise-photo" data-exercise="{eid}" data-image-kind="1" alt="{escape(e["title"],quote=True)}的解法与检查">'
        body=el('span',escape(e['source'].replace("—","至").replace("–","至")),'class="source-note"')+image_q+folds('看解析',image_a)
        nav=chips([a('e'+sec,'返回本节练习'),source(MAP,e['page'],'题解页出处')])
        children.append(panel(f'§{sec} {label}',body+nav,'x'+eid))
    body=el('h3',escape(name))+base+el('h3','讲义例题与随堂练习')+links(matches)
    content.append(branch('e'+sec,'练习与解析','练习与解析',panel(f'§{sec} 先独立动笔',body,'e'+sec)+''.join(children),'node-leaf key'))
    refs=[source(TEXTBOOK,d['textbook']+15,f'教材本节起始页 · 书内第 {d["textbook"]} 页'),
          source(TEXTBOOK,o['work']+15,f'教材习题或章复习题 · 书内第 {o["work"]} 页'),
          source(HANDOUT,d['handout'],'解题与应用讲义 · 从本节开始'),
          source(MAP,d['map'],'解题思维图 · 本节分枝')]
    content.append(branch('p'+sec,'教材与讲义页码','教材与讲义页码',panel(f'§{sec} 出处',links(refs)),'node-leaf'))
    return branch('s'+sec,title_node,'§'+sec+' '+title,''.join(content),'node-section')

chapters={
 '1':('函数、极限与连续','建函数、求极限、查连续','一','定义域和趋近方向先决定哪些代入合法。接缝题先区分题目要极限、连续还是可导。递推数列要先有收敛依据，才能代回递推式。','1.1,1.2,1.5,1.6',87),
 '2':('一元函数微分学','求导、证存在、判极值与画图','二','求导计算通向中值定理和图形分析。中值定理从端点联系到内部导数。极值查一阶导变号，拐点查凸向变化，最值再把端点算进去。','2.1,2.3,2.6,2.8,2.9,2.10',196),
 '3':('一元函数积分学','算积分、列面积与体积','三','先读积分上下限和任务。变限求导走基本定理，求值走原函数或换元、分部。出现异常端点先判敛。几何和物理应用先列微元，再回到积分计算。','3.1,3.2,3.4,3.7,3.8,3.9',292),
 '4':('常微分方程','按阶数和方程形式选解法','四','先查阶数、线性和右端。可降阶题通向一阶方法。二阶非齐次要先掌握齐次根型，再试特解，最后统一代初值。','4.1,4.2,4.3,4.4,4.5',356)
}
def preview_tree(items):
    children=''.join(el('li',a(route,title,'class="node node-leaf node-preview"'),'class="branch"') for route,title in items)
    return el('ul',children,'class="subtree preview-tree"')

previews={
 '1':[('s1.1','函数与定义域'),('s1.5','极限与连续')],
 '2':[('s2.3','求导与微分'),('s2.6','中值定理与导数应用')],
 '3':[('s3.4','定积分与不定积分'),('s3.8','积分的几何和物理应用')],
 '4':[('s4.2','一阶微分方程'),('s4.4','降阶与二阶线性方程')]
}
chapter_html=[]
for code,(title,desc,num,review,rel,work) in chapters.items():
    html=''.join(section_html(s,d) for s,d in sections.items() if s[0]==code)
    rels=chips([a('s'+s,'§'+s+' '+sections[s]['title']) for s in rel.split(',')])
    review_sections=[
        a('s'+sec,f'§{sec} {d["title"]}')+el('small',fmt(d['summary']))
        for sec,d in sections.items() if sec[0]==code
    ]
    body=p(review)+rels+el('h3','逐节复盘')+links(review_sections)+links([
        source(TEXTBOOK,work+15,'教材复习题'+num),source(REVIEW,1,'期末总复习表')
    ])
    html+=branch('r'+code,'章末复盘','章末复盘',panel('第'+num+'章复盘',body),'node-section')
    title_node=el('strong',escape(title))+el('small','第'+num+'章 '+escape(desc))
    chapter_html.append(branch('c'+code,title_node,title,html,'node-chapter','chapter-'+code)[:-5]+preview_tree(previews[code])+'</li>')

cross=[
 ('j1','同一个分段点',[('求极限','分别算左、右的趋近值。','m1.2-3'),('求连续参数','左右极限相等后再和点值比较。','m1.6-1'),('求导数','在连续条件下，以同一个点值写左右差商。','m2.1-1')]),
 ('j2','同一个驻点',[('切线与法线','f′(a)=0 给水平切线、铅直法线。','m2.1-3'),('求极值或最值','极值查一阶变号。闭区间最值还要比较端点。','m2.9-1'),('找拐点','看连续曲线两侧的凸向是否改变。','m2.10-2')]),
 ('j3','看到积分号',[('固定上下限','求原函数再作上限值减下限值。','m3.2-1'),('积分限随 x 变','端点代回并乘端点导数。','m3.2-2'),('无穷限或无界点','每个异常位置分开截断再取极限。','s3.7')]),
 ('j4','题目写了“齐次”',[('一阶比值型','y′=φ(y/x) 用 u=y/x。','m4.2-2'),('一阶线性齐次','把 y′+P(x)y=0 作为 Q(x)=0 的一阶线性情形。','m4.2-3'),('二阶常系数齐次','特征方程的根型决定通解。','s4.4')])
]
cross_html=''
for code,title,items in cross:
    body=records([(a,b) for a,b,_ in items])+chips([a(r,tl) for tl,_,r in items])
    cross_html+=branch(code,escape(title),title,panel(title,body),'node-section')
    in_search(code,title,'跨节辨析',' '.join(' '.join(x[:2]) for x in items))
appendix=records([
 ('直角坐标或隐式关系','三次抛物线、半立方抛物线、正态分布形曲线、箕舌线、蔓叶线、笛卡儿叶形线。选隐式求导或化为参数式。'),
 ('参数式','星形线 x=a cos³t、y=a sin³t。摆线 x=a(t−sin t)、y=a(1−cos t)。弧长或围成面积先选刚好覆盖一遍的参数范围。'),
 ('极坐标','心形线、阿基米德螺线、对数螺线、双曲螺线、伯努利双纽线及玫瑰线。求面积先定扫角及是否重复。')
])+chips([a('s2.3','隐式与参数求导'),a('s2.12','弧微分'),a('s3.8','几何应用'),source(TEXTBOOK,373,'教材常用曲线图 p.358')])
cross_html+=branch('appendix','附录常用曲线','附录常用曲线',panel('附录常用曲线',appendix),'node-section')
cross_html+=branch('overview','绪论','绪论',panel('绪论',p('本册研究函数的变化与累积。极限给出导数与定积分的定义，微积分基本定理把求导和积分接起来。微分方程用已知的变化规律反求函数。')+chips([source(TEXTBOOK,16,'教材绪论 p.1')])),'node-section')
in_search('appendix','附录常用曲线','附录','参数式 极坐标 心形线 玫瑰线 摆线 双纽线 星形线')
chapter_html.append(branch('extra',el('strong','跨节辨析与附录')+el('small','同一条件，不同问法'),'跨节辨析与附录',cross_html,'node-chapter','extra')[:-5]+preview_tree([('j1','跨节辨析'),('appendix','常用曲线')])+'</li>')
root_node=el('div',el('div',el('strong','题目要你<br>求什么？')+el('small','从左往右读')),'class="node node-root"')
tree=el('ul',el('li',root_node+el('ul',''.join(chapter_html),'class="subtree" data-visible'),'class="branch"'),'class="tree"')
quick=''.join(a(route,label,'class="quick-link"') for route,label in [
 ('s1.5','求极限'),('s2.6','证存在'),('m2.9-2','求最值'),('m3.2-2','变限求导'),('m3.8-2','求旋转体体积'),('s4.2','解微分方程')])
outfile=root / 'index.html'
outfile.write_text(f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>微积分上册知识树</title>
<meta name="description" content="按教材章序展开微积分上册知识树，从题面条件找到解题方法和练习。">
<script>document.documentElement.classList.add('js');</script>
<link rel="stylesheet" href="styles.css">
<script defer src="assets/exercises.js"></script>
<script defer src="app.js"></script>
</head>
<body>
<header class="site-top"><div class="wrap top-inner">
  <a class="brand" href="#home"><span class="brand-icon" aria-hidden="true">∫</span>微积分上册</a>
  <form role="search" class="search" id="search-form" data-js>
    <label for="query">查知识点</label>
    <input type="search" id="query" name="query" placeholder="泰勒、旋转体、§4.2" autocomplete="off" aria-controls="results">
    <kbd aria-hidden="true">/</kbd><div id="results" class="search-results" hidden></div>
  </form>
</div></header>
<main class="wrap">
  <div class="page-head">
    <div><h1>微积分上册知识树</h1><p>从题目出发，沿横向分枝找条件、方法和练习。</p></div>
    <div class="scope"><span>教材第 3 版</span><strong>四章 36 节</strong></div>
  </div>
  <nav class="shortcuts" aria-label="按题目查找"><strong>按题目查找</strong>{quick}</nav>
  <section class="workbench" aria-label="知识树画布">
    <div class="toolbar">
      <nav id="path" class="path" aria-label="当前路径"><a href="#home">全书总图</a></nav>
      <div class="tools" data-js>
        <button type="button" class="tool home" id="fit" title="让当前知识树完整进入画布">适应画布</button>
        <button type="button" class="tool zoom" id="smaller" aria-label="缩小">−</button>
        <button type="button" class="tool scale" id="reset" aria-label="恢复原大小">100%</button>
        <button type="button" class="tool zoom" id="larger" aria-label="放大">+</button>
      </div>
    </div>
    <div id="viewport" class="viewport" tabindex="0" aria-label="可滚动画布，拖动空白可平移">
      <div id="stage" class="stage">{tree}</div>
    </div>
    <div class="footer-line"><span>点击节点展开，拖动画布空白处可平移。</span>{source(REVIEW,1,'期末复习优先级与网课对照')}</div>
  </section>
  <footer class="document-footer">节次依据《微积分（第三版）上册》。练习参考《微积分学习指导教程（第2版）》及本文件夹讲义。{source(GUIDE,466,'学习指导上册期末样卷')}</footer>
</main>
<script type="application/json" id="lookup">{scriptjson(search)}</script>
</body></html>
""",encoding='utf-8')
print(f"生成 {outfile.name}，共 {len(sections)} 节、{len(examples)} 道讲义练习")
