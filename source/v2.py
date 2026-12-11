"""Second pass over the assembled page (Dec 2026):
1. speed: product photos leave the HTML for img/*.webp files, glass blur only where it is worth it;
2. a new hero: one huge wordmark with real bottles and rendered props floating around it, seasons kept;
3. the catalogue shows 8 cards per section with a «show more» button;
4. BeerBox becomes a short teaser and the builder opens in an animated dialog.
Called from build_site.py right before the page is written."""
import json, os, re, base64, shutil

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = f'{HERE}/src'
PROPS = f'{HERE}/props'          # hero pictures: props (rendered, source/r3d/objects.py) and real bottles


def _rep(s, old, new, count=1):
    assert s.count(old) == count, (old[:80], s.count(old))
    return s.replace(old, new)


def _cut(s, start, end):
    """remove s[start .. end] inclusive of both markers; returns (s_without, removed)"""
    a = s.index(start)
    b = s.index(end, a) + len(end)
    return s[:a] + s[b:], s[a:b]


# ------------------------------------------------------------------ 1. photos out of the HTML
def externalize(s, outdir):
    m = re.search(r'window\.__IMG=(\{.*?\});', s, re.S)
    data = json.loads(m.group(1))
    os.makedirs(f'{outdir}/img', exist_ok=True)
    paths = {}
    for k, v in data.items():
        head, b64 = v.split(',', 1)
        ext = 'webp' if 'webp' in head else ('png' if 'png' in head else 'jpg')
        fn = f'img/{k}.{ext}'
        with open(f'{outdir}/{fn}', 'wb') as f:
            f.write(base64.b64decode(b64))
        paths[k] = fn
    s = s[:m.start(1)] + json.dumps(paths, separators=(',', ':')) + s[m.end(1):]
    # the lazy data:URL -> blob converter is no longer needed
    a = s.index("(function(){try{Object.keys(IMG).forEach(function(k){var s=IMG[k],v;Object.defineProperty(")
    b = s.index('})();', a) + 5
    s = s[:a] + s[b:]
    return s, len(paths)


PERF_CSS = r"""
/* ---------- speed: backdrop blur only on the bar and the overlays (cart, 18+, BeerBox dialog) ---------- */
.badge{-webkit-backdrop-filter:none;backdrop-filter:none;background:rgba(255,255,255,.92)}
.tabs .tab{-webkit-backdrop-filter:none;backdrop-filter:none;background:rgba(255,255,255,.84)}
.dlv,.fbar{-webkit-backdrop-filter:none;backdrop-filter:none;background:rgba(255,255,255,.8)}
.pan{-webkit-backdrop-filter:none;backdrop-filter:none;background:linear-gradient(180deg,rgba(255,255,255,.11),rgba(255,255,255,.05))}
.bar{-webkit-backdrop-filter:blur(12px);backdrop-filter:blur(12px)}
/* off-screen sections skip layout and paint until they come near */
#about,#visit,footer{content-visibility:auto;contain-intrinsic-size:auto 800px}
"""


# ------------------------------------------------------------------ 2. hero
def hero_markup(fx):
    letters = ''.join('<span style="--i:%d">%s</span>' % (i, ch) for i, ch in enumerate('УМАНЬ')) + \
              '<span class="w2">' + ''.join('<span style="--i:%d">%s</span>' % (i + 5, ch) for i, ch in enumerate('ПИВО')) + '</span>'
    def obj(cls, src, alt, d, w, h):
        return ('<div class="ob %s" data-d="%s"><div class="ob-f"><img src="hero/%s" alt="%s" width="%d" height="%d" decoding="async" draggable="false"></div></div>'
                % (cls, d, src, alt, w, h))
    O = PROPS_META
    objs_back = ''
    objs_front = (obj('o-hop', 'hop.webp', '', 26, *O['hop.webp'])
                  + obj('o-bot', 'lager.webp', 'Waissburg Lager', 34, *O['lager.webp'])
                  + obj('o-cap', 'cap.webp', '', 42, *O['cap.webp'])
                  + obj('o-gla', 'glass.webp', 'Келих світлого пива', 30, *O['glass.webp'])
                  + obj('o-ope', 'opener.webp', '', 46, *O['opener.webp']))
    themes = ('<div class="hx-th" role="group" aria-label="Тема оформлення">'
              '<button type="button" data-th="spring">Весна</button><button type="button" data-th="classic">Літо</button>'
              '<button type="button" data-th="autumn">Осінь</button><button type="button" data-th="winter">Зима</button>'
              '<button type="button" data-th="newyear">Новий рік</button><button type="button" data-th="auto">Авто</button></div>')
    return ('<header class="hx" id="hero">'
            '<div class="hx-bg" aria-hidden="true"><i class="hx-spot"></i>'
            '<svg class="hx-mark" viewBox="28 24 60 72"><path d="M84.8 26.3v2L71.9 72.9c-4.4 14.5-11.3 21.6-21.6 21.6-8.2 0-13.8-4.5-13.8-12.6 0-6.3 5.1-11 13.4-11.7L34.4 32.7l-3.8-4.4v-2h18.1l14 46.3-1 1.8h-4.9c-4.8 0-8.4 1.8-8.4 6.3 0 3.6 2.3 5.8 5.6 5.8 5.5 0 10.3-7.7 12.1-18.6l5.7-35.4-3.8-4.3v-1.9h16.8z"/></svg>'
            '<i class="hx-grain"></i>'
            + fx + '</div>'
            '<div class="hx-scene" id="stage">'
            + objs_back +
            '<h1 class="hx-word"><span class="sr">Уманьпиво: пиво, сидр і лимонад з Умані</span><span class="w" aria-hidden="true">' + letters + '</span></h1>'
            + objs_front +
            '</div>'
            '<div class="hx-ui">'
            '<p class="hx-kick" id="kick"><span>Пивоварня з Умані · з 1878 року</span></p>'
            '<div class="hx-mid"><p class="hx-sub">Пиво, сидр і лимонад, які варять і розливають в Умані</p>'
            '<div class="hx-cta"><a class="btn fill" href="#catalog">До каталогу</a><a class="btn hx-ghost" href="#beerbox" data-bb-open>Зібрати BeerBox</a></div></div>'
            '<a class="hx-down" href="#lineup"><i><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M12 5v14M6 13l6 6 6-6"/></svg></i><span>Гортайте. Смакуйте.</span></a>'
            + themes +
            '</div>'
            '</header>')


HERO_JS = r"""(function(){
  var D=document.documentElement,hero=document.getElementById('hero');if(!hero)return;
  var LS={get:function(k,d){try{return localStorage.getItem(k)||d}catch(e){return d}},set:function(k,v){try{localStorage.setItem(k,v)}catch(e){}}};
  var N={spring:'Весна',classic:'Літо',autumn:'Осінь',winter:'Зима',newyear:'Новий рік'};
  function kyivDate(){var z=['Europe/Kyiv','Europe/Kiev'],i,o;for(i=0;i<z.length;i++){try{o={};new Intl.DateTimeFormat('en-US',{timeZone:z[i],year:'numeric',month:'numeric',day:'numeric'}).formatToParts(new Date()).forEach(function(p){if(p.type!=='literal')o[p.type]=+p.value});if(o.year&&o.month&&o.day)return o}catch(e){}}var n=new Date();return {year:n.getFullYear(),month:n.getMonth()+1,day:n.getDate()}}
  function autoTheme(){var k=kyivDate(),m=k.month,x=k.day;if((m===12&&x>=30)||(m===1&&x<=5))return 'newyear';if(m===12||m===1||m===2)return 'winter';if(m>=9&&m<=11)return 'autumn';if(m>=3&&m<=5)return 'spring';return 'classic'}
  var pref=LS.get('up-theme2','auto');if(pref!=='auto'&&!N[pref])pref='auto';
  var btns=[].slice.call(hero.querySelectorAll('[data-th]'));
  function kick(t){var k=document.querySelector('#kick span'),kd=kyivDate();if(k)k.textContent=t==='newyear'?'З Новим '+(kd.month>=7?kd.year+1:kd.year)+' роком!':'Пивоварня з Умані · з 1878 року'}
  function apply(p,first){pref=p;if(!first)LS.set('up-theme2',p);var t=p==='auto'?autoTheme():p;D.setAttribute('data-theme',t);kick(t);
    btns.forEach(function(b){var v=b.getAttribute('data-th');b.setAttribute('aria-pressed',String(v===pref));if(v==='auto')b.title='За датою (Київ), зараз: '+N[autoTheme()]})}
  btns.forEach(function(b){b.addEventListener('click',function(){apply(b.getAttribute('data-th'))})});
  apply(pref,true);
  setInterval(function(){if(pref==='auto'&&!document.hidden&&D.getAttribute('data-theme')!==autoTheme())apply('auto',true)},60000);
  /* light mode for reduced motion, data saver and weak devices */
  var c=navigator.connection||{},lite=!!((window.matchMedia&&matchMedia('(prefers-reduced-motion:reduce)').matches)||c.saveData||(navigator.deviceMemory&&navigator.deviceMemory<=2));
  D.setAttribute('data-fx',lite?'lite':'full');
  /* pointer parallax: one rAF loop, transforms only, stops when settled */
  var L=[].map.call(hero.querySelectorAll('[data-d]'),function(el){return{el:el,d:parseFloat(el.getAttribute('data-d'))||0}});
  var tx=0,ty=0,cx=0,cy=0,raf=0,seen=true;
  function step(){cx+=(tx-cx)*.12;cy+=(ty-cy)*.12;if(Math.abs(tx-cx)<.002)cx=tx;if(Math.abs(ty-cy)<.002)cy=ty;
    for(var i=0;i<L.length;i++)L[i].el.style.transform='translate3d('+(-cx*L[i].d).toFixed(1)+'px,'+(-cy*L[i].d*.6).toFixed(1)+'px,0)';
    raf=(cx!==tx||cy!==ty)?requestAnimationFrame(step):0}
  if(!lite&&window.matchMedia&&matchMedia('(pointer:fine)').matches){
    hero.addEventListener('pointermove',function(e){if(!seen)return;var r=hero.getBoundingClientRect();tx=((e.clientX-r.left)/r.width-.5)*2;ty=((e.clientY-r.top)/r.height-.5)*2;if(!raf)raf=requestAnimationFrame(step)},{passive:true});
    hero.addEventListener('pointerleave',function(){tx=ty=0;if(!raf)raf=requestAnimationFrame(step)});
  }
  /* pause the loops while the hero is off screen or the tab is hidden */
  function pause(){hero.classList.toggle('off',!seen||document.hidden)}
  if('IntersectionObserver' in window)new IntersectionObserver(function(es){seen=es[0].isIntersecting;pause()},{threshold:0}).observe(hero);
  document.addEventListener('visibilitychange',pause);
  function size(){hero.style.setProperty('--H',hero.offsetHeight+'px')}
  size();if(window.ResizeObserver)new ResizeObserver(size).observe(hero);else addEventListener('resize',size);
  /* entrance runs once, after the 18+ answer if the gate is up */
  function go(){hero.classList.add('in')}
  if(D.classList.contains('adult'))requestAnimationFrame(function(){requestAnimationFrame(go)});
  else new MutationObserver(function(m,o){if(D.classList.contains('adult')){o.disconnect();go()}}).observe(D,{attributes:true,attributeFilter:['class']});
})();"""

PROPS_META = {}


def webp_size(path):
    """width, height of a WebP file without Pillow (VP8X, VP8L and VP8 headers)"""
    b = open(path, 'rb').read(40)
    kind = b[12:16]
    if kind == b'VP8X':
        return 1 + int.from_bytes(b[24:27], 'little'), 1 + int.from_bytes(b[27:30], 'little')
    if kind == b'VP8L':
        v = int.from_bytes(b[21:25], 'little')
        return 1 + (v & 0x3FFF), 1 + ((v >> 14) & 0x3FFF)
    return int.from_bytes(b[26:28], 'little') & 0x3FFF, int.from_bytes(b[28:30], 'little') & 0x3FFF


def hero(s, outdir, fx_html):
    global PROPS_META
    os.makedirs(f'{outdir}/hero', exist_ok=True)
    for fn in sorted(os.listdir(PROPS)):
        if fn.endswith('.webp'):
            if os.path.abspath(f'{PROPS}/{fn}') != os.path.abspath(f'{outdir}/hero/{fn}'):
                shutil.copyfile(f'{PROPS}/{fn}', f'{outdir}/hero/{fn}')
            PROPS_META[fn] = webp_size(f'{PROPS}/{fn}')
    a = s.index('<header class="hero" id="hero">')
    b = s.index('</script>', s.index('</header>', a)) + len('</script>')
    s = s[:a] + hero_markup(fx_html) + '\n<script>' + HERO_JS + '</script>' + s[b:]
    # the old bottle stage is gone: its builder must not run
    s = _rep(s, "var s=$('#stage'),html='';", "var s=document.createElement('div'),html='';H=[];")   # no bottles; the lines (trio) below still build
    # the big glyphs need the heavy weights
    s = _rep(s, 'family=Geologica:wght@400;500;600;700&', 'family=Geologica:wght@400;500;600;700;800&')
    s = _rep(s, '<a href="#beerbox">BeerBox</a>', '<a href="#beerbox" data-bb-open>BeerBox</a>')
    # preload the two biggest hero pictures
    s = _rep(s, '<link rel="preconnect" href="https://fonts.googleapis.com">',
             '<link rel="preload" as="image" href="hero/lager.webp"><link rel="preload" as="image" href="hero/glass.webp">\n<link rel="preconnect" href="https://fonts.googleapis.com">')
    return s


# ------------------------------------------------------------------ 3. catalogue: 8 cards, then «show more»
def catalogue(s):
    s = _rep(s, '<div class="grid" id="grid"></div>',
             '<div class="grid" id="grid"></div>\n    <div class="more" id="moreW" hidden><button class="btn" id="more" type="button"></button></div>')
    s = _rep(s, "  $('#grid').innerHTML=list.map(card).join('');",
             "  var key=[st.mode,st.cat,st.color,st.vol,st.grp,st.sort].join('|');if(key!==st.key){st.key=key;st.all=false}\n"
             "  var lim=(q||st.all)?list.length:8,rest=list.length-lim;\n"
             "  $('#grid').innerHTML=list.slice(0,lim).map(card).join('');\n"
             "  $('#moreW').hidden=rest<=0;if(rest>0)$('#more').textContent='Показати ще '+rest;")
    s = _rep(s, "$('#sort').addEventListener('change',function(e){st.sort=e.target.value;render()});",
             "$('#sort').addEventListener('change',function(e){st.sort=e.target.value;render()});\n"
             "$('#more').addEventListener('click',function(){var n=$('#grid').children.length;st.all=true;render();var c=$('#grid').children[n];if(c){var b=c.querySelector('button,a');if(b)b.focus({preventScroll:true})}});")
    return s


# ------------------------------------------------------------------ 4. BeerBox: teaser + dialog
def beerbox(s):
    a = s.index('<section class="deep" id="beerbox">')
    b = s.index('</section>', a) + len('</section>')
    old = s[a:b]
    inner = old[old.index('<div class="sec-h">'):old.rindex('</div>\n</section>')]
    teaser = ('<section class="deep bbz" id="beerbox">\n  <div class="wrap bbz-in">\n'
              '    <div class="bbz-t"><h2>Свій BeerBox</h2><p>Коробка на 6 або 12 пляшок по 0,5 л: пиво, сидр і лимонад на ваш смак. За повну коробку знижка 10%.</p>\n'
              '      <div class="bbz-b"><button class="btn fill" type="button" data-bb-open="6">Зібрати на 6</button><button class="btn hx-ghost" type="button" data-bb-open="12">Зібрати на 12</button></div></div>\n'
              '    <button class="bbz-art" type="button" data-bb-open aria-label="Відкрити конструктор BeerBox"><span class="bbz-glow"></span><span class="bbz-bt" id="bbzBt"></span><img id="bbzBox" alt="" decoding="async" loading="lazy"></button>\n'
              '  </div>\n</section>')
    s = s[:a] + teaser + s[b:]
    dialog = ('<div class="bbm" id="bbm" role="dialog" aria-modal="true" aria-labelledby="bbmT" aria-hidden="true">\n'
              '<div class="bbm-veil" data-bb-close></div>\n'
              '<div class="bbm-p deep" id="bbmP"><div class="bbm-lid" aria-hidden="true"></div><button class="iconbtn bbm-x" type="button" data-bb-close aria-label="Закрити конструктор">×</button>\n'
              + inner.replace('<h2>Свій BeerBox</h2>', '<h2 id="bbmT">Свій BeerBox</h2>') +
              '</div>\n</div>\n')
    s = _rep(s, '<!-- cart -->', dialog + '<!-- cart -->')
    js = r"""
/* ---------------- BeerBox dialog ---------------- */
(function(){
  var m=$('#bbm'),p=$('#bbmP'),last=null,open=false;
  var tb=$('#bbzBox');if(tb&&IMG[BOXIMG[6]])tb.src=IMG[BOXIMG[6]];
  var bt=$('#bbzBt');if(bt){var pick=['Waissburg Lager','Медове','Уманський лимонад класичний','Festolino Фраголіно','Waissburg Blanche'].map(function(n){return find(n,'0,5')||find(n)}).filter(function(x){return x&&IMG[x.ph]});
    bt.innerHTML=pick.slice(0,5).map(function(x,i){return '<img src="'+IMG[x.ph]+'" alt="" loading="lazy" style="--i:'+i+'">'}).join('')}
  function show(size,from){
    if(open)return;open=true;last=from||document.activeElement;
    if(size==='12'||size==='6')setSize(+size);
    var r=from&&from.getBoundingClientRect?from.getBoundingClientRect():null,vw=innerWidth,vh=innerHeight;
    var ox=r?(r.left+r.width/2):vw/2,oy=r?(r.top+r.height/2):vh/2;
    p.style.setProperty('--ox',(ox-vw/2).toFixed(0)+'px');p.style.setProperty('--oy',(oy-vh/2).toFixed(0)+'px');
    m.setAttribute('aria-hidden','false');behind(true);
    m.classList.remove('out');void m.offsetWidth;m.classList.add('on');
    setTimeout(function(){var f=$('#s6');if(f)f.focus({preventScroll:true})},60);
  }
  function hide(){if(!open)return;open=false;m.classList.add('out');m.classList.remove('on');
    setTimeout(function(){if(!open){m.setAttribute('aria-hidden','true');m.classList.remove('out')}},380);
    behind(false);if(last&&last.focus)last.focus({preventScroll:true})}
  document.addEventListener('click',function(e){
    var o=e.target.closest('[data-bb-open]');if(o){e.preventDefault();show(o.getAttribute('data-bb-open'),o);return}
    if(e.target.closest('[data-bb-close]'))hide()});
  document.addEventListener('keydown',function(e){if(!open)return;if(e.key==='Escape'){hide();return}
    if(e.key==='Tab'){var f=[].filter.call(p.querySelectorAll('button:not([disabled]),[href],input,select,[tabindex]:not([tabindex="-1"])'),function(x){return x.offsetParent!==null});if(!f.length)return;
      var a=f[0],z=f[f.length-1];if(e.shiftKey&&document.activeElement===a){e.preventDefault();z.focus()}else if(!e.shiftKey&&document.activeElement===z){e.preventDefault();a.focus()}}});
  $('#bbAdd').addEventListener('click',function(){setTimeout(hide,350)});
  if(location.hash==='#beerbox')setTimeout(function(){if(document.documentElement.classList.contains('adult'))show()},300);
})();
"""
    s = _rep(s, "if(!document.documentElement.classList.contains('adult')){behind(true);$('#ageYes').focus()}\n})();",
             js + "if(!document.documentElement.classList.contains('adult')){behind(true);$('#ageYes').focus()}\n})();")
    return s


# ------------------------------------------------------------------ 5. motion: lineup reveal and hover, add-to-cart flight
MOTION_JS = r"""
/* ---------------- motion: lineup and add to cart ---------------- */
(function(){
  var RM=window.matchMedia&&matchMedia('(prefers-reduced-motion:reduce)').matches,cb=$('#openCart');
  function bump(){cb.classList.remove('bump');void cb.offsetWidth;cb.classList.add('bump');var n=$('#cartN');n.classList.remove('pop');void n.offsetWidth;n.classList.add('pop')}
  function foam(x,y){if(RM||!document.body.animate)return;
    for(var i=0;i<8;i++){var f=document.createElement('i'),z=5+Math.random()*8,a=Math.PI*2*i/8+Math.random()*.6,d=26+Math.random()*24;
      f.className='foam';f.style.width=f.style.height=z+'px';f.style.left=(x-z/2)+'px';f.style.top=(y-z/2)+'px';document.body.appendChild(f);
      f.animate([{transform:'translate3d(0,0,0) scale(.3)',opacity:1},{transform:'translate3d('+(Math.cos(a)*d).toFixed(1)+'px,'+(Math.sin(a)*d-10).toFixed(1)+'px,0) scale(1)',opacity:0}],{duration:650,easing:'cubic-bezier(.2,.8,.3,1)'}).onfinish=(function(f){return function(){f.remove()}})(f)}}
  function land(){var r=cb.getBoundingClientRect();bump();foam(r.left+r.width/2,r.top+r.height/2)}
  function fly(btn){
    var card=btn.closest('.card,.qv-p'),img=card&&card.querySelector('.tile img,.qv-art img');
    if(RM||!img||!document.body.animate||!img.getBoundingClientRect().width){land();return}
    var r=img.getBoundingClientRect(),t=cb.getBoundingClientRect(),dx=t.left+t.width/2-(r.left+r.width/2),dy=t.top+t.height/2-(r.top+r.height/2);
    var o=document.createElement('div'),inner=document.createElement('div'),c=img.cloneNode(false);
    c.removeAttribute('loading');c.alt='';o.className='fly';o.style.left=r.left+'px';o.style.top=r.top+'px';o.style.width=r.width+'px';
    inner.appendChild(c);o.appendChild(inner);document.body.appendChild(o);
    /* a big picture (quick view) first shrinks to card size in place, then flies; the arc never leaves the screen */
    var s0=Math.min(1,170/r.height),cy=r.top+r.height/2,ty=t.top+t.height/2,peak=Math.max(30,Math.min(cy,ty)-70)-cy,dur=s0<1?820:Math.min(900,560+Math.hypot(dx,dy)*.25);
    o.animate([{transform:'translate3d(0,0,0)'},{transform:'translate3d(0,0,0)',offset:s0<1?.22:0},{transform:'translate3d('+dx.toFixed(0)+'px,0,0)'}],{duration:dur,easing:'cubic-bezier(.4,0,.6,1)',fill:'forwards'});
    inner.animate([{transform:'translate3d(0,0,0) scale(1) rotate(0)'},
      {transform:'translate3d(0,0,0) scale('+s0.toFixed(3)+') rotate(0)',offset:s0<1?.22:0},
      {transform:'translate3d(0,'+peak.toFixed(0)+'px,0) scale('+(s0*.8).toFixed(3)+') rotate(-12deg)',offset:s0<1?.58:.42},
      {transform:'translate3d(0,'+dy.toFixed(0)+'px,0) scale('+(s0*.16).toFixed(3)+') rotate(-26deg)'}],
      {duration:dur,easing:'cubic-bezier(.4,0,.6,1)',fill:'forwards'}).onfinish=function(){o.remove();land()};
  }
  var TICK='<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg>';
  function tick(b){if(b.classList.contains('ok'))return;var h=b.innerHTML;b.classList.add('ok');b.innerHTML=TICK;setTimeout(function(){b.classList.remove('ok');b.innerHTML=h},1200)}
  document.addEventListener('click',function(e){var b=e.target.closest('[data-add]');if(!b||b.disabled)return;fly(b);tick(b)});
  $('#bbAdd').addEventListener('click',function(){setTimeout(land,420)});
  /* lineup: cards rise in turn, bottles drop onto the counter */
  var t=$('#trio');
  if(t){if(RM||!('IntersectionObserver' in window))t.classList.add('in','done');
    else{var io=new IntersectionObserver(function(es){if(es[0].isIntersecting){io.disconnect();t.classList.add('in');setTimeout(function(){t.classList.add('done')},1900)}},{threshold:.18});io.observe(t)}}

  /* ---------------- quick view: centred window on a computer, bottom sheet on a phone ---------------- */
  var qv=$('#qv'),qp=$('#qvP'),qOpen=false,qList=[],qId=0,qQty=1,qLast=null;
  var KIND={glass:'Скло',pet:'ПЕТ',can:'Банка',keg:'Розлив'};
  function catName(c){var L=(window.CATS_ALL||[]);for(var i=0;i<L.length;i++)if(L[i][0]===c)return L[i][1];return ''}
  function prod(id){return findById(P,id)||findById(U,id)}
  function siblings(p){var pool=P.concat(U).filter(function(x){return x.id!==p.id&&x.c===p.c&&!x.out&&x.ph&&IMG[x.ph]&&x.n!==p.n});
    var same=pool.filter(function(x){return p.br&&x.br===p.br});var rest=pool.filter(function(x){return !(p.br&&x.br===p.br)});return same.concat(rest).slice(0,2)}
  function draw(dir){
    var p=prod(qId);if(!p)return;qQty=1;
    var abv=(p.abv!=null&&p.c!=='lem')?String(p.abv).replace('.',',')+'%':'';
    var pp=per(p),pack=p.q>1?(p.q+' × '+p.v+' л'):(p.v&&p.c!=='keg'?p.v+' л':'');
    var chips=[catName(p.c)].concat(String(p.t||'').split(' · ')).filter(Boolean).slice(0,4);
    var spec=[];if(abv)spec.push(['Міцність',abv]);if(p.v&&p.c!=='keg')spec.push(['Обʼєм',p.v+' л']);if(KIND[p.k])spec.push(['Тара',KIND[p.k]]);if(p.q>1)spec.push(['В упаковці',p.q+' шт.']);
    var sib=siblings(p);
    var img=p.ph&&IMG[p.ph]?'<img src="'+IMG[p.ph]+'" alt="'+esc(p.n)+'">':art(p);
    qp.style.setProperty('--tint',p.lq||'#e8a21a');
    qp.innerHTML='<div class="qv-art">'+(abv?'<span class="qv-abv num">'+abv+'</span>':'')+img+'<i class="qv-fs"></i></div>'+
      '<div class="qv-info"><button class="qv-x" type="button" data-qv-close aria-label="Закрити">×</button>'+
      '<div class="qv-chips">'+chips.map(function(c){return '<span>'+esc(c)+'</span>'}).join('')+'</div>'+
      '<h2 id="qvT">'+esc(p.n)+'</h2>'+
      '<div class="qv-price"><b class="num">'+money(p.p)+'</b>'+(p.old?'<s class="num">'+money(p.old)+'</s>':'')+'<span>'+(pack?(p.q>1?'за упаковку '+pack:pack):'')+(pp?' · '+money(pp)+' за шт.':(p.unit?' · за 1 '+p.unit:''))+'</span></div>'+
      (p.desc?'<p class="qv-desc">'+esc(p.desc)+'</p>':'')+
      (spec.length?'<div class="qv-spec">'+spec.map(function(s){return '<div><small>'+s[0]+'</small><b>'+esc(s[1])+'</b></div>'}).join('')+'</div>':'')+
      (sib.length?'<div class="qv-more"><b>'+(p.br&&sib[0].br===p.br?'Ще з цієї лінійки':'Схоже')+'</b><div>'+sib.map(function(x){return '<button type="button" data-qv="'+x.id+'"><span style="--tint:'+(x.lq||'#e8a21a')+'"><img src="'+IMG[x.ph]+'" alt=""></span><span><b>'+esc(x.n)+'</b><small class="num">'+money(x.p)+(x.q>1?' · '+x.q+' × '+x.v+' л':'')+'</small></span></button>'}).join('')+'</div></div>':'')+
      '<div class="qv-buy"><div class="qv-qty"><button type="button" data-qv-q="-1" aria-label="Менше">−</button><span class="num" id="qvN">1</span><button type="button" data-qv-q="1" aria-label="Більше">+</button></div>'+
      '<button type="button" class="qv-add" data-qv-add'+(p.out?' disabled':'')+'>'+(p.out?'Немає в наявності':'Додати в кошик · <span class="num" id="qvS">'+money(p.p)+'</span>')+'</button></div>'+
      '<p class="qv-note">По Україні Новою поштою 1–4 дні. По Умані безкоштовно при замовленні на сайті.</p></div>';
    if(dir){qp.classList.remove('sl','sr');void qp.offsetWidth;qp.classList.add(dir>0?'sl':'sr')}
    var i=qList.indexOf(qId);qv.classList.toggle('one',qList.length<2);
  }
  function show(id,from,list){qId=id;qList=list&&list.length?list:[id];qLast=from||document.activeElement;draw(0);
    if(!qOpen){qOpen=true;qv.setAttribute('aria-hidden','false');behind(true);qv.classList.remove('out');
      /* decode the big photo first, so the window does not stutter while it animates in */
      var im=qp.querySelector('.qv-art img'),go=function(){if(qOpen){void qv.offsetWidth;qv.classList.add('on')}};
      if(im&&im.decode)Promise.race([im.decode().catch(function(){}),new Promise(function(r){setTimeout(r,160)})]).then(go);else go()}
    setTimeout(function(){var x=qp.querySelector('.qv-add');if(x)x.focus({preventScroll:true})},80)}
  function hide(){if(!qOpen)return;qOpen=false;qv.classList.remove('on');qv.classList.add('out');
    setTimeout(function(){if(!qOpen){qv.setAttribute('aria-hidden','true');qv.classList.remove('out')}},320);behind(false);if(qLast&&qLast.focus)qLast.focus({preventScroll:true})}
  function step(d){if(qList.length<2)return;var i=qList.indexOf(qId);qId=qList[(i+d+qList.length)%qList.length];draw(d)}
  function listFor(el){var box=el.closest('#grid,#shelf,.qv-p');if(!box||box.classList.contains('qv-p'))return qList;return $$('.card',box).map(function(c){return +c.dataset.id})}
  document.addEventListener('click',function(e){
    if(e.target.closest('[data-add]'))return;
    var o=e.target.closest('[data-qv]');if(o){e.preventDefault();show(+o.getAttribute('data-qv'),qOpen?qLast:o,listFor(o));return}
    var c=e.target.closest('.card .tile');if(c){var card=c.closest('.card');show(+card.dataset.id,card.querySelector('.qv-open')||card,listFor(card));return}
    if(!qOpen)return;
    if(e.target.closest('[data-qv-close]')){hide();return}
    var st_=e.target.closest('[data-qv-step]');if(st_){step(+st_.getAttribute('data-qv-step'));return}
    var q=e.target.closest('[data-qv-q]');if(q){var p=prod(qId);qQty=Math.max(1,Math.min(99,qQty+(+q.getAttribute('data-qv-q'))));$('#qvN').textContent=qQty;var sEl=$('#qvS');if(sEl)sEl.textContent=money(p.p*qQty);return}
    var a=e.target.closest('[data-qv-add]');if(a&&!a.disabled){for(var k=0;k<qQty;k++)addToCart(qId);fly(a);a.classList.add('ok');a.innerHTML='Додано ✓';setTimeout(hide,260)}
  });
  document.addEventListener('keydown',function(e){if(!qOpen)return;if(e.key==='Escape'){hide();return}
    if(e.key==='ArrowRight'&&!/input|select|textarea/i.test(e.target.tagName)){step(1);return}if(e.key==='ArrowLeft'&&!/input|select|textarea/i.test(e.target.tagName)){step(-1);return}
    if(e.key==='Tab'){var f=[].filter.call(qv.querySelectorAll('button:not([disabled]),[href]'),function(x){return x.offsetParent!==null});if(!f.length)return;var a=f[0],z=f[f.length-1];
      if(e.shiftKey&&document.activeElement===a){e.preventDefault();z.focus()}else if(!e.shiftKey&&document.activeElement===z){e.preventDefault();a.focus()}}});
  /* phone: swipe the sheet down to close */
  var y0=null;qp.addEventListener('touchstart',function(e){var inf=qp.querySelector('.qv-info');y0=(inf&&inf.scrollTop>0)?null:e.touches[0].clientY},{passive:true});
  qp.addEventListener('touchend',function(e){if(y0!==null&&e.changedTouches[0].clientY-y0>90&&innerWidth<=760)hide();y0=null},{passive:true});

  /* ---------------- the cart survives a reload: saved by name + volume (ids follow list order and would drift) ---------------- */
  var CK='up-cart-v1';
  function save(){try{localStorage.setItem(CK,JSON.stringify(cart.map(function(l){
    return l.custom?{x:l.custom,q:l.qty}:{n:l.p.n,v:l.p.v||'',c:l.p.c,u:U.indexOf(l.p)>-1?1:0,q:l.qty}})))}catch(e){}}
  var dc=drawCart;drawCart=function(){dc.apply(this,arguments);save()};
  try{var saved=JSON.parse(localStorage.getItem(CK)||'[]');
    saved.forEach(function(it){
      if(it.x){cart.push({key:'bb'+Math.random().toString(36).slice(2),custom:it.x,qty:it.q||1});return}
      var L=it.u?U:P,p=L.filter(function(x){return x.n===it.n&&(x.v||'')===it.v&&x.c===it.c})[0];
      if(p&&!p.out)cart.push({key:'p'+p.id,p:p,qty:Math.max(1,Math.min(99,it.q|0))})});
    if(cart.length)drawCart()}catch(e){}
})();
"""

MOTION_CSS = r"""
/* =================================================================== motion: lineup cards */
html.js #trio .pan{opacity:0;translate:0 40px;transition:opacity .7s ease,translate .9s cubic-bezier(.2,1,.3,1)}
html.js #trio.in .pan{opacity:1;translate:0 0}
#trio .pan:nth-child(2){--c:1}#trio .pan:nth-child(3){--c:2}
html.js #trio.in .pan{transition-delay:calc(var(--c,0) * .12s),calc(var(--c,0) * .12s)}
html.js #trio .fb{opacity:0;translate:0 -80px;transition:opacity .35s ease,translate .85s cubic-bezier(.3,1.55,.45,1),transform .55s cubic-bezier(.2,1.35,.35,1)}
html.js #trio.in .fb{opacity:1;translate:0 0;transition-delay:calc(.32s + var(--c,0) * .12s + var(--i,0) * .08s),calc(.32s + var(--c,0) * .12s + var(--i,0) * .08s),0s}
#trio.done .pan,#trio.done .fb{transition-delay:0s!important}
#trio .pan::before{transition:opacity .45s ease;opacity:.78}
@media (hover:hover) and (pointer:fine){
  #trio.done .pan{transition:translate .5s cubic-bezier(.2,1.3,.35,1),border-color .3s}
  #trio.done .pan:hover{translate:0 -8px;border-color:rgba(255,255,255,.28)}
  #trio .pan:hover::before{opacity:1}
  #trio.done .pan:hover .fb{transform:translateX(-50%) rotate(calc(var(--r) * 2.6));translate:calc((var(--i,0) - 1.5) * 10px) -8px}
}
/* =================================================================== motion: add to cart */
.fly{position:fixed;z-index:70;pointer-events:none}
.fly img{display:block;width:100%;height:auto}
.foam{position:fixed;z-index:71;border-radius:50%;pointer-events:none;background:rgba(255,255,255,.95);box-shadow:inset 0 0 0 1.5px rgba(246,182,39,.9)}
.cartbtn.bump{animation:cbump .55s cubic-bezier(.3,1.7,.4,1)}
@keyframes cbump{0%{transform:scale(1)}30%{transform:scale(1.14) rotate(-3deg)}100%{transform:none}}
.cartbtn .n.pop{animation:npop .5s cubic-bezier(.3,1.9,.4,1)}
@keyframes npop{0%{transform:scale(.3)}100%{transform:none}}
.add.ok{background:#2f8a4e!important;color:#fff!important;animation:npop .45s cubic-bezier(.3,1.9,.4,1)}
@media (prefers-reduced-motion:reduce){html.js #trio .pan,html.js #trio .fb{opacity:1!important;translate:none!important;transition:none!important}.cartbtn.bump,.cartbtn .n.pop,.add.ok{animation:none}}
"""


QV_HTML = ('<div class="qv" id="qv" role="dialog" aria-modal="true" aria-labelledby="qvT" aria-hidden="true"><div class="qv-veil" data-qv-close></div>'
           '<button class="qv-nav prev" type="button" data-qv-step="-1" aria-label="Попередній товар"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M15 5l-7 7 7 7"/></svg></button>'
           '<button class="qv-nav next" type="button" data-qv-step="1" aria-label="Наступний товар"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M9 5l7 7-7 7"/></svg></button>'
           '<div class="qv-p" id="qvP"></div></div>\n')


def motion(s):
    s = _rep(s, ";--x:'+X[i]+';--h:'", ";--i:'+i+';--x:'+X[i]+';--h:'")
    s = _rep(s, "'<div class=\"info\"><h3>'+esc(p.n)+'</h3>", "'<div class=\"info\"><h3><button type=\"button\" class=\"qv-open\" data-qv=\"'+p.id+'\">'+esc(p.n)+'</button></h3>")
    s = _rep(s, "function cats(){return st.mode==='uman'?CATS_U:CATS_UA}", "function cats(){return st.mode==='uman'?CATS_U:CATS_UA}\nwindow.CATS_ALL=CATS_UA.concat(CATS_U);")
    s = _rep(s, '<!-- cart -->', QV_HTML + '<!-- cart -->')
    s = _rep(s, "if(!document.documentElement.classList.contains('adult')){behind(true);$('#ageYes').focus()}\n})();",
             MOTION_JS + "if(!document.documentElement.classList.contains('adult')){behind(true);$('#ageYes').focus()}\n})();")
    s = _rep(s, '<html lang="uk">', '<html lang="uk" class="js">')
    return s


def apply(s, outdir, fx_html):
    s, n = externalize(s, outdir)
    s = hero(s, outdir, fx_html)
    s = catalogue(s)
    s = beerbox(s)
    s = motion(s)
    css = MOTION_CSS + PERF_CSS + open(f'{SRC}/v2.css', encoding='utf-8').read().replace(
        '%SLOT_DELAYS%', ''.join('.bbm.on .slots>*:nth-child(%d){animation-delay:%dms}' % (i + 1, 300 + i * 35) for i in range(12)))
    i = s.rindex('</style>', 0, s.index('</head>'))
    s = s[:i] + css + s[i:]
    return s
