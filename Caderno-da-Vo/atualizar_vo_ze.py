#!/usr/bin/env python3
"""Atualiza o site local e registra as fotos de pratos antes da publicação."""
from pathlib import Path
import sys, json, re, shutil, hashlib, tempfile, os

site = Path(sys.argv[1] if len(sys.argv)>1 else '/home/hr/Caderno-da-Vo').expanduser().resolve()
index = site/'index.html'
if not index.is_file():
    sys.exit(f'Não encontrei {index}. Passe a pasta que contém index.html como argumento.')
original = index.read_text(encoding='utf-8')
html = original
def trocar(antes,depois):
    global html
    if html.count(antes)!=1:
        sys.exit('Versão do site diferente da esperada. O HTML foi preservado.')
    html=html.replace(antes,depois)

tag='const pratosDoCaderno='
if tag not in html: sys.exit('Use a versão que já possui a pasta pratos.')
CSS=r"""#heading,#panel,#applyFilters,#toggleFilters{display:none}
main.exploring{width:min(1050px,92%);margin:0 auto auto}
.exploring #heading{display:flex;align-items:center;margin:0 auto 22px;position:relative;justify-content:center}
#heading h2{font:38px fr,Georgia;letter-spacing:-1.4px;margin:0}
#heading button{position:absolute;left:0;color:var(--red);padding-left:0}
.exploring .tags,.exploring #catalog{display:none}
.exploring #layout{display:grid;grid-template-columns:284px minmax(0,1fr);gap:34px;margin:30px auto 0;align-items:start}
.exploring #panel{display:block;text-align:left;color:#52392b;border:1px solid #e5d6bf;border-radius:23px;background:#fffcf6}
#criteria{padding:22px;font:15px/1.4 dm,sans-serif}
#criteria h2{font:28px fr;color:var(--red);margin:0}
#criteria>label,#criteria legend{display:block;font-weight:bold;padding:0;margin:0 0 7px}
#criteria>label,#criteria fieldset{margin-top:18px}
#criteria fieldset{min-width:0;border:0;padding:0;margin-left:0;margin-right:0}
#criteria fieldset label{display:flex;align-items:center;gap:9px;padding:5px 0;cursor:pointer}
#criteria input[type=checkbox]{flex:none;width:17px;height:17px;margin:0;accent-color:var(--red)}
#criteria input:focus-visible,#criteria select:focus-visible{outline:2px solid #ac5638;outline-offset:2px}
#criteria select,#ingredients{background:#fffefa;width:100%;border:1px solid #dfcfba;border-radius:11px;font:16px dm,sans-serif;color:#513725;padding:10px}
#criteria small{display:block;color:#785f4b;font-size:13px;margin:6px 0 0}
#quick{display:flex;flex-wrap:wrap;gap:5px;margin-top:10px}
#quick button{padding:5px 9px;border-radius:18px;border:1px solid #e6d6bf;font-size:13px}
#quick button[aria-pressed=true]{background:#f7e4d5;border-color:#cc8f76;color:#853117}
.exploring #total,.exploring #resultados{max-width:none;margin:0}
#matches{min-width:0}
#matches .preview div{min-width:0;overflow-wrap:anywhere}
#matches .preview>svg{flex:none}
@media(max-width:780px){
.exploring #layout{display:block;margin-top:17px}
.exploring #panel{margin-bottom:12px;border-radius:17px}
#heading h2{font-size:26px;letter-spacing:-1px}
.exploring #heading{justify-content:space-between;margin-bottom:17px}
#heading button{position:static}
#toggleFilters{display:flex;width:100%;justify-content:space-between;padding:13px 16px;color:var(--red)}
#toggleFilters:after{content:'+';font-size:21px}
#toggleFilters[aria-expanded=true]:after{content:'−'}
#toggleFilters[aria-expanded=false]+#criteria,#criteria h2{display:none}
#criteria{padding:0 17px 17px}
#criteria>label:first-of-type{margin-top:4px}
#applyFilters{display:flex;width:100%;background:var(--red);color:white;border-radius:22px;margin-top:12px}
#total{font-size:14px}
}
@media(max-width:360px){.logo{font-size:18px}#heading h2{font-size:22px}}
#panel{transform:none;margin-top:0;padding:0;font:16px dm,sans-serif}
#criteria label{padding:0;border:none}
#criteria fieldset label input{align-self:center}
#criteria fieldset label:hover{color:var(--red)}
@media(min-width:781px) and (min-height:600px){
.exploring #panel{position:sticky;top:14px;max-height:calc(100vh - 28px);overflow:auto;scrollbar-width:thin;scrollbar-color:#d4bda5 transparent}
}
"""
JS=r"""let picked=new Set(),active='',all=false,current=null,page=0,results=[],offset=0
const ingredientField=$('#ingredients'),kind=$('#kind'),originFilter=$('#originFilter'),toggle=$('#toggleFilters')
const equipment=[
 ['Liquidificador',/\bliqui(?:dificador)?\b/],['Batedeira',/\bbatedeira\b/],
 ['Forno',/\b(?:forno|asse|assar|assa|assando)\b/],['Micro-ondas',/\bmicro ?ondas?\b/],
 ['Panela de pressão',/\b(?:panela de pressao|na pressao)\b/],['Geladeira',/\b(?:geladeira|refrigerador)\b/],
 ['Freezer',/\b(?:freezer|congelador)\b/],['Frigideira',/\bfrigideira\b/]
]
function singular(w){
 if(w==='paes')return 'pao'
 if(w==='ovos')return 'ovo'
 if(w==='arroz'||w==='gas')return w
 return w.replace(/oes$/,'ao').replace(/aes$/,'ao').replace(/([aeiou])s$/,'$1')
}
function clean(v){return norm(v).split(' ').map(singular).join(' ')}
for(let d of recipes){
 d.food=d.blocks.reduce((arr,g)=>arr.concat(g.i),[]).map(i=>' '+clean(i)+' ')
 let prep=norm(d.name+' '+d.blocks.map(g=>[g.name,...g.i,...g.p].join(' ')).join(' ')).replace(/micro ?ondas/g,'microondas')
 d.tools=equipment.map(pair=>pair[1].test(prep))
}
const controls=[]
for(let c of Object.keys(count).sort((a,b)=>a.localeCompare(b,'pt-BR')))node(kind,'option',c).value=c
equipment.forEach(([label],i)=>{
 if(!recipes.some(d=>d.tools[i]))return
 let row=node($('#tools'),'label'),box=node(row,'input')
 box.type='checkbox';box.value=i;row.append(label);controls.push(box)
})
function terms(){return [...new Set(ingredientField.value.split(/[,;\n]/).map(clean).filter(Boolean))]}
const shortcuts=['Morango','Carne','Frango','Chocolate','Milho','Queijo'].map(name=>{
 let btn=node($('#quick'),'button',name)
 btn.onclick=()=>{
  let list=ingredientField.value.split(/[,;\n]/).map(v=>v.trim()).filter(Boolean)
  ingredientField.value=(terms().includes(clean(name))?list.filter(v=>clean(v)!==clean(name)):list.concat(name)).join(', ')
  refresh()
 }
 return btn
})
function detailed(){
 let food=terms(),tools=controls.filter(b=>b.checked).map(b=>+b.value),src=originFilter.value,photo=$('#withDish').checked,notes=$('#withNotes').checked
 shortcuts.forEach(b=>b.setAttribute('aria-pressed',food.includes(clean(b.textContent))))
 let amount=food.length+tools.length+Number(!!src)+Number(!!kind.value)+Number(photo)+Number(notes)
 $('#toggleFilters span').textContent=amount?amount+' ativo'+(amount===1?'':'s'):''
 return d=>(!kind.value||d.cat===kind.value)&&(!src||archive[d.id].some(n=>sourceOf(n)===src))&&
 (!photo||!!imagemPrato(d))&&(!notes||d.notes.length)&&tools.every(i=>d.tools[i])&&
 food.every(t=>d.food.some(line=>line.includes(' '+t+' ')))
}
function clearPanel(){
 kind.value=originFilter.value=ingredientField.value=''
 document.querySelectorAll('#criteria input[type=checkbox]').forEach(b=>b.checked=false)
}
ingredientField.oninput=refresh
$('#criteria').onchange=e=>{if(e.target!==ingredientField)refresh()}
toggle.onclick=()=>toggle.setAttribute('aria-expanded',toggle.getAttribute('aria-expanded')!=='true')
$('#applyFilters').onclick=()=>{toggle.setAttribute('aria-expanded','false');toggle.focus();$('#panel').scrollIntoView()}
ingredientField.onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();if(innerWidth<=780)$('#applyFilters').click()}}
$('#homeBtn').onclick=()=>browse()
"""
PANEL=r"""<div id="layout">
<aside id="panel" aria-label="Filtros de receitas">
<button id="toggleFilters" aria-expanded="false" aria-controls="criteria">Filtros <span></span></button>
<div id="criteria">
<h2>Filtros</h2>
<label for="kind">Categoria</label><select id="kind"><option value="">Todas as categorias</option></select>
<label for="ingredients">Ingredientes</label>
<input id="ingredients" autocomplete="off" placeholder="Ex. morango, leite" aria-describedby="how">
<small id="how">Separe por vírgulas para combinar ingredientes.</small>
<div id="quick"></div>
<fieldset id="tools"><legend>Equipamentos</legend></fieldset>
<small>Marque os que a receita deve mencionar. Podem incluir opções.</small>
<label for="originFilter">Origem</label>
<select id="originFilter"><option value="">Todas as origens</option><option>Caderno 1</option><option>Caderno 2</option><option>Folha avulsa</option></select>
<fieldset><legend>Na ficha</legend>
<label><input type="checkbox" id="withDish">Foto do prato</label>
<label><input type="checkbox" id="withNotes">Anotações da vó</label></fieldset>
<button id="applyFilters">Ver resultados</button>
</div></aside>
<div id="matches">
"""
HEADING=r"""<div id="heading"><button id="homeBtn">← Início</button><h2>Todas as receitas</h2></div>
"""
if 'id="toggleFilters"' not in html:
    def trecho(a,b,v=''):
        if a not in html or b not in html[html.index(a):]:
            sys.exit('HTML incompatível. Nenhum arquivo foi alterado.')
        trocar(html[html.index(a):html.index(b,html.index(a))],v)
    html=html.replace('Caderno da Vó','Receitas da Vó Zê')
    trecho('<button id="fav"', '</nav>')
    trecho('<div class="heroActions">','</div></div>\n<div id="notice">')
    trecho('<details hidden id="original"', '<aside id="notes"')
    trecho('let saved=new Set()', 'function card(d)', JS)
    trecho('function sync(){','const archive=')
    trecho(" $('#original').hidden=", " let notes=$('#notes')")
    trocar('current=d;sync()', 'current=d')
    trocar(" $('#tip').textContent=''","")
    trocar("+(saved.has(d.id)?'  ♥':'')",'')
    html=html.replace("#fav[aria-pressed=true]{color:var(--red)}","")
    trocar("||onlyFav",'')
    trocar(" $('#fav').setAttribute('aria-pressed',onlyFav)", """ home.classList.toggle('exploring',all)
 const accept=all?detailed():()=>true
 $('.back').textContent=all?'← Voltar às receitas':'← Voltar à busca'""")
    trocar('(!onlyFav||saved.has(d.id))','accept(d)')
    trocar("(onlyFav?'Favoritas · ':'')+",'')
    trecho("onlyFav&&!saved.size?", "'Nenhuma receita encontrada.")
    trocar("function browse(c='',fav=false,every=false){","function browse(c='',every=false){")
    trocar("active=c;onlyFav=fav;all=every;", "clearPanel();active=c;all=every;toggle.setAttribute('aria-expanded','false');")
    trocar("browse('',false,true)","browse('',true)")
    trocar("browse(c,false,!c)","browse(c,!c)")
    trecho("$('#fav').onclick=", "$('#more').onclick=", """$('#reset').onclick=()=>{if(!all)return browse();clearPanel();q.value='';refresh()}
""")
    trocar("&&!onlyFav","")
    trocar(" if(!results.length)node(out,", """ $('#applyFilters').textContent=results.length===1?'Ver 1 receita':'Ver '+results.length+' receitas'
 if(!results.length)node(out,""")
    trocar("document.activeElement!==q","!['INPUT','SELECT','TEXTAREA'].includes(document.activeElement.tagName)")
    trocar('</style>',CSS+'</style>')
    trocar('<main>','<main>'+HEADING)
    trocar('<div id="total"',PANEL+'<div id="total"')
    trocar('</main>','</div></div></main>')
    html=re.sub(r'#save(?:\[aria-pressed=true\])?(?: svg)?\{[^}]*\}', '', html)
    if any(x in html for x in ('onlyFav','saved.has','Favoritar','id="original"','id="fav"')):
        sys.exit('Não foi possível concluir a atualização. HTML preservado.')
data=json.loads(html.split('<script id="data" type="application/json">',1)[1].split('</script>',1)[0])
ids={d['id'] for d in data}
folder=site/'pratos'
folder.mkdir(exist_ok=True)
photos={}
for path in sorted(folder.iterdir()):
    if not path.is_file() or path.name.startswith('.'): continue
    if not re.fullmatch(r'[0-9]{3}\.(jpg|jpeg|webp|png|avif)',path.name,re.I) or 'r'+path.stem not in ids:
        print('Ignorado (use o número da ficha, por exemplo 003.jpg):',path.name)
        continue
    key='r'+path.stem
    if key in photos: sys.exit('Mantenha uma única foto para a ficha '+path.stem+'. HTML preservado.')
    if not path.stat().st_size: sys.exit('Arquivo vazio: '+path.name)
    version=hashlib.sha256(path.read_bytes()).hexdigest()[:12]
    photos[key]='pratos/'+path.name+'?v='+version
line=next(x for x in html.splitlines() if x.startswith(tag))
trocar(line,tag+json.dumps(photos,separators=(',',':')))
if html!=original:
    backup=site.parent/(site.name+'-antes-dos-filtros.html.bak')
    if not os.path.lexists(backup):
        with backup.open('xb') as out,index.open('rb') as inp: shutil.copyfileobj(inp,out)
    with tempfile.NamedTemporaryFile(dir=site,delete=False,mode='w',encoding='utf-8') as out:
        out.write(html)
    shutil.copymode(index,out.name)
    os.replace(out.name,index)
print(f'{len(data)} receitas. Fotos de pratos cadastradas: {len(photos)}.')
print('Coloque as imagens em',folder,'com o número da ficha (ex.: 156.jpg).')
print('Execute este script novamente sempre que mudar as fotos.')
print('Abra',index)
