/* Balancear gRPC, contado como una cocina: el camarero es el cliente, cada cuerda es una conexión HTTP/2, cada comanda es una llamada y cada cocinero es una instancia.
   Cuatro formas de repartir las mismas seis comandas. El cocinero C entra después de la tercera, como una réplica del autoescalado. */
const COOKS = {A:{y:300,shirt:PAL.sky,hair:'short'}, B:{y:560,shirt:PAL.sage,hair:'bun'}, C:{y:820,shirt:PAL.gold,hair:'curly'}};
const CX = 960, CW = 150, CD = 56, CH = 62, HAND = [262,628], MID = [612,540];
const hook = k => { const [x,y] = at(CX,COOKS[k].y-60); return P(x,y+CD,CH+8); };
const sag = (a,b,drop = 34) => Array.from({length:25},(_,i) => { const t = i/24; return [lerp(a[0],b[0],t),lerp(a[1],b[1],t)+drop*4*t*(1-t)]; });
const letra = (x,y,s,{size = 27,anchor = 'start',col = INK,id = '',cls = 'it'} = {}) => out.push(`<text ${id ? `id="${id}"` : ''} x="${x}" y="${y}" text-anchor="${anchor}" class="${cls}" font-size="${size}" fill="${col}">${s}</text>`);
const cuerda = (id,pts) => out.push(`<g id="${id}" class="lit" style="display:none"><path d="${pathOf(pts)}" fill="none" stroke="${INK}" stroke-width="7" stroke-linecap="round"/><path d="${pathOf(pts)}" fill="none" stroke="${RED}" stroke-width="4" stroke-linecap="round"/></g>`);
const papel = (x,y,w,h,fn) => { const q = [[x,y],[x+w,y],[x+w,y+h],[x,y+h]]; flat(q,'#fffdf6'); rim(q,1.6,INK); fn && fn(); };
function isla(sx,sy,w,d){ const [x,y] = at(sx,sy); board(x-20,y-46,w+40,d+70,9,'#efe9da','#c8bfa9',12); cast(x,y,w,d,60); layShades(); }
function puesto(k){ const c = COOKS[k], [x,y] = at(CX,c.y-60);
  isla(CX,c.y-60,CW,CD);
  const p = P(x+CW*.55,y-22); person(p[0],p[1],{hair:c.hair,shirt:c.shirt,apron:'#fffdf6',arm:'front',look:-1,size:1.15,say:`Soy ${k}`});
  lifeCounter(x,y,CW,CD,CH,'#ece4d4',PAL.wood,{n:14});
  lifeTurn(x+104,y+28,CH,[[20,0],[22,3],[22,20],[23,22]],'#8f999d',{cap:'#d9a07a',wall:2,sink:4,seam:false});
  letra(1172,c.y-52,`Cocinero ${k}`,{size:31});
  letra(1172,c.y-18,`instancia ${k}`,{size:25,col:'#5e4c3d'});
  for (let i = 0; i < 6; i++) out.push(`<g id="n${k}${i}" style="display:none"><rect x="${1174+i*31}" y="${c.y}" width="25" height="32" rx="2" fill="#fffdf6" stroke="${INK}" stroke-width="1.7"/><path d="M${1179+i*31} ${c.y+11}h15M${1179+i*31} ${c.y+20}h10" stroke="${RED}" stroke-width="2.2"/></g>`);
}
function draw(seed){ begin(seed); OX = 700; OY = 420;
  title('la cuerda es la conexión, la comanda es la llamada','Seis comandas');
  isla(110,640,96,60);
  person(196,694,{hair:'bob',shirt:PAL.rose,apron:'#fffdf6',arm:'front',look:1,size:1.35,say:'¡Marchando!'});
  letra(176,806,'Camarero',{size:31,anchor:'middle'}); letra(176,840,'cliente gRPC',{size:25,anchor:'middle',col:'#5e4c3d'});
  // la lista que el camarero lleva en el bolsillo: solo importa cuando reparte él
  group('id="lista" style="display:none" data-state="directa"',() => { papel(66,350,300,136); letra(84,390,'Lista del camarero',{size:23}); letra(84,428,'A, B',{size:31}); letra(84,466,'C no figura',{size:24,id:'falta',col:RED}); });
  for (const [id,quien,que,shirt,hair] of [['portero','Portero','balanceador L4',PAL.blue,'cap'],['jefe','Jefe de pase','proxy L7',PAL.pink,'hat']])
    group(`id="${id}" style="display:none" data-state="${id === 'jefe' ? 'pase' : 'fija'}"`,() => { isla(546,560,80,50); person(612,604,{hair,cap:shirt,shirt,arm:'front',look:1,size:1.35,say:id === 'jefe' ? 'Leo cada comanda' : 'Yo solo ato la cuerda'}); letra(596,712,quien,{size:31,anchor:'middle'}); letra(596,746,que,{size:25,anchor:'middle',col:'#5e4c3d'}); });
  group('id="reloj" style="display:none" data-state="turno"',() => { papel(450,270,330,98); letra(470,308,'La cuerda vence',{size:27}); letra(470,344,'cada dos comandas',{size:25,col:'#5e4c3d'}); });
  puesto('A'); puesto('B');
  group('id="cC" style="opacity:.22"',() => puesto('C'));
  letra(1172,870,'todavía no llegó',{size:25,id:'espera',col:RED});
  flush();
  cuerda('q-m',sag(HAND,MID)); for (const k of 'ABC'){ cuerda('q-'+k,sag(MID,hook(k),22)); cuerda('d-'+k,sag(HAND,hook(k),30)); }
  out.push(`<g id="token" style="display:none"><rect x="-21" y="-6" width="42" height="54" rx="3" fill="#fffdf6" stroke="${INK}" stroke-width="2.4"/><rect x="-7" y="-13" width="14" height="13" rx="2" fill="${PAL.gold}" stroke="${INK}" stroke-width="1.8"/><text id="tn" x="0" y="34" text-anchor="middle" class="it" font-size="30" fill="${RED}">1</text></g>`);
  letra(72,956,'Escena ilustrativa: el orden y el número de comandas son un ejemplo, no una medición.',{size:22,col:'#5e4c3d'});
  finish(); }
/* cada modo es un guion: una letra es una comanda para ese cocinero, '+' es la llegada de C y '*X' es una cuerda nueva atada a X */
const MODOS = {
  fija:{mid:'portero',guion:['*A','A','A','A','+','A','A','A'],abre:'El portero ata la cuerda del camarero al cocinero A. No lee las comandas.',fin:'A hizo las 6. B y C miran. El portero reparte cuerdas, y aquí hay una sola.'},
  pase:{mid:'jefe',guion:['*AB','A','B','A','+','C','B','C'],abre:'El jefe de pase recibe todo y lee cada comanda antes de pasarla.',fin:'2, 2 y 2. El reparto es por comanda, y C trabaja desde que llega.'},
  directa:{mid:null,guion:['*AB','A','B','A','+','B','A','B'],abre:'El camarero tiene una cuerda con cada cocinero de su lista y va por turnos.',fin:'3, 3 y 0. Sin nadie en medio, pero C no recibe nada hasta que se renueve la lista.'},
  turno:{mid:'portero',guion:['*A','A','A','*B','B','+','B','*C','C','C'],abre:'Mismo portero, pero la cuerda vence cada dos comandas.',fin:'2, 2 y 2. Cada cuerda nueva dio otra ocasión de elegir, y así C entró en el reparto.'}
};
function init(ctx){
  const el = id => document.getElementById(id), show = (id,v) => { el(id).style.display = v ? '' : 'none'; }, token = el('token');
  let modo = null, i = 0, wait = 0, vuelo = null, no = 0, n = {A:0,B:0,C:0}, atada = [];
  const cuerdas = ks => { atada = ks; const m = MODOS[modo].mid; show('q-m',m && ks.length); for (const k of 'ABC'){ show('q-'+k,m && ks.includes(k)); show('d-'+k,!m && ks.includes(k)); } };
  const llega = v => { el('cC').style.opacity = v ? 1 : .22; show('espera',!v); };
  function empezar(m){ if (modo === m && i < MODOS[m].guion.length) return ctx.say('Espera: todavía viajan comandas de esta vuelta.');
    modo = m; i = 0; no = 0; vuelo = null; wait = ctx.calm ? 0 : 1.6; n = {A:0,B:0,C:0}; show('token',false);
    for (const k of 'ABC') for (let j = 0; j < 6; j++) show('n'+k+j,false);
    show('portero',MODOS[m].mid === 'portero'); show('jefe',MODOS[m].mid === 'jefe'); show('lista',m === 'directa'); show('reloj',m === 'turno'); show('falta',false); llega(false); cuerdas([]);
    btns.forEach(([k,b]) => b.setAttribute('aria-pressed',k === m)); ctx.say(MODOS[m].abre); if (MODOS[m].guion[0][0] === '*') cuerdas([...MODOS[m].guion[i++].slice(1)]); }
  // en el teléfono el dibujo no cabe entero: el marco se desplaza con la comanda
  const marco = el('frame'), sigue = x => { const w = marco.scrollWidth, v = marco.clientWidth; if (w > v+4) marco.scrollLeft = Math.max(0,Math.min(w-v,(x+220)/1400*w-v*.62)); };
  const entrega = k => { show('n'+k+n[k],true); n[k]++; show('token',false); };
  function paso(){ const g = MODOS[modo].guion, s = g[i++];
    if (s === '+'){ llega(true); if (modo === 'pase') cuerdas([...'ABC']); if (modo === 'directa') show('falta',true); ctx.say({fija:'Llega el cocinero C. La cuerda sigue atada a A.',pase:'Llega el cocinero C. El jefe de pase le tiende una cuerda.',directa:'Llega el cocinero C, pero no figura en la lista del camarero.',turno:'Llega el cocinero C. Tendrá su ocasión cuando venza la cuerda.'}[modo]); wait = 1.8; }
    else if (s[0] === '*'){ cuerdas([...s.slice(1)]); ctx.say(`Venció la cuerda: el camarero pide otra y el portero la ata a ${s[1]}.`); wait = 1.5; }
    else { no++; el('tn').textContent = no; const m = MODOS[modo].mid; vuelo = {k:s,d:0,path:m ? [...sag(HAND,MID),...sag(MID,hook(s),22)] : sag(HAND,hook(s),30)}; if (ctx.calm){ entrega(s); vuelo = null; } else show('token',true); }
  }
  const btns = [['fija','1 · Una cuerda fija'],['pase','2 · Jefe de pase'],['directa','3 · Una cuerda por cocinero'],['turno','4 · Cuerda que vence']].map(([k,t]) => [k,ctx.button(t,() => empezar(k))]);
  show('portero',true); ctx.say('Pulsa 1 para ver el problema. Después, 2, 3 y 4 son las tres salidas.');
  return { tick(t,dt){ if (!modo) return;
    if (vuelo){ vuelo.d += dt/1.15; const p = vuelo.path, u = Math.min(1,vuelo.d), e = u*u*(3-2*u)*(p.length-1), j = Math.min(p.length-2,Math.floor(e)), f = e-j; token.setAttribute('transform',`translate(${n1(lerp(p[j][0],p[j+1][0],f))} ${n1(lerp(p[j][1],p[j+1][1],f))})`); sigue(lerp(p[j][0],p[j+1][0],f)); if (u >= 1){ entrega(vuelo.k); vuelo = null; wait = .15; } return; }
    if (wait > 0){ wait -= dt; return; }
    if (i < MODOS[modo].guion.length){ do paso(); while (ctx.calm && i < MODOS[modo].guion.length); if (i >= MODOS[modo].guion.length && !vuelo) ctx.say(MODOS[modo].fin); }
    else if (i === MODOS[modo].guion.length){ i++; ctx.say(MODOS[modo].fin); } } };
}
