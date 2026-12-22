(function(){
  var feld=document.getElementById('notizen'), inhalt=document.querySelector('.inhalt');
  if(!feld) return;
  var daten=JSON.parse(document.getElementById('lb-daten').textContent),
      platz='lernblatt-notizen:'+daten.fach+':'+daten.laenge,
      koepfe=Array.from(inhalt.querySelectorAll('h2[id],h3[id]')),
      knopf=feld.querySelector('summary'), form=feld.querySelector('form'),
      wahl=form.querySelector('select'), eingabe=form.querySelector('textarea'),
      zitatfeld=form.querySelector('blockquote'), liste=feld.querySelector('ol'),
      meldung=feld.querySelector('[role=status]'), datei=feld.querySelector('input[type=file]'),
      notizen=[], auswahl=null, stelle=null;

  koepfe.forEach(function(k){ wahl.add(new Option(k.textContent,k.id)); });

  function bereich(id){
    var i=koepfe.findIndex(function(k){ return k.id===id; });
    if(i<0) return null;
    var r=document.createRange();
    r.setStartBefore(koepfe[i]);
    if(koepfe[i+1]) r.setEndBefore(koepfe[i+1]); else r.setEnd(inhalt,inhalt.childNodes.length);
    return r;
  }

  // Auswahl als Zitat mit etwas Text davor und danach, begrenzt auf einen Abschnitt.
  function lies(){
    var s=getSelection();
    if(!s.rangeCount || s.isCollapsed) return null;
    var r=s.getRangeAt(0).cloneRange(), kopf=null;
    koepfe.forEach(function(k){
      if(bereich(k.id).isPointInRange(r.startContainer,r.startOffset)) kopf=k;
    });
    if(!kopf) return null;
    var ganz=bereich(kopf.id), text=ganz.toString();
    if(r.compareBoundaryPoints(Range.END_TO_END,ganz)>0) r.setEnd(ganz.endContainer,ganz.endOffset);
    var roh=r.toString(), zitat=roh.trim();
    if(!zitat) return null;
    ganz.setEnd(r.startContainer,r.startOffset);
    var a=ganz.toString().length+roh.indexOf(zitat), e=a+zitat.length;
    return {abschnitt:kopf.id, zitat:zitat,
            davor:text.slice(Math.max(0,a-40),a), danach:text.slice(e,e+40)};
  }

  // Dieselbe Suche wie in feedback.py: erst mit Umfeld, dann der Text allein.
  function finde(n){
    var r=bereich(n.abschnitt);
    if(!r || !n.zitat) return null;
    var text=r.toString();
    function einmal(t){ var i=text.indexOf(t); return i>=0 && text.indexOf(t,i+1)<0 ? i : -1; }
    var i=einmal(n.davor+n.zitat+n.danach);
    i = i>=0 ? i+n.davor.length : einmal(n.zitat);
    if(i<0) return null;
    var e=i+n.zitat.length, pos=0, ziel=document.createRange(), start=false, k,
        gang=document.createTreeWalker(inhalt,NodeFilter.SHOW_TEXT);
    while((k=gang.nextNode())){
      if(!r.intersectsNode(k)) continue;
      if(!start && i<pos+k.length){ ziel.setStart(k,i-pos); start=true; }
      if(start && e<=pos+k.length){ ziel.setEnd(k,e-pos); return ziel; }
      pos+=k.length;
    }
    return null;
  }

  function gueltig(n){
    return n && /^n-[0-9a-f]{8,32}$/.test(n.id) &&
      ['laenge','stand','abschnitt','zitat','davor','danach','notiz','zeit'].every(function(f){
        return typeof n[f]==='string'; });
  }
  function laden(){
    try{ var n=JSON.parse(localStorage.getItem(platz)||'[]'); return n.filter(gueltig); }
    catch(e){ return []; }
  }
  function sichern(){
    try{ localStorage.setItem(platz,JSON.stringify(notizen)); return true; }
    catch(e){ return false; }
  }
  function status(n){ return daten.status[n.id]||'offen'; }

  function zeige(){
    liste.replaceChildren.apply(liste,notizen.map(function(n){
      var li=document.createElement('li'), ort=document.createElement('a'),
          text=document.createElement('p'), weg=document.createElement('button'),
          kopf=document.getElementById(n.abschnitt), s=status(n);
      ort.href='#'+n.abschnitt;
      ort.textContent=n.zitat ? '„'+(n.zitat.length>90 ? n.zitat.slice(0,90)+'…' : n.zitat)+'“'
                              : (kopf ? kopf.textContent : n.abschnitt);
      ort.addEventListener('click',function(e){
        var r=finde(n);
        if(!r) return;
        e.preventDefault();
        r.startContainer.parentElement.scrollIntoView({block:'center'});
      });
      text.textContent=(s==='offen' ? '' : s.toUpperCase()+' · ')+(n.notiz||'(nur markiert)');
      weg.type='button'; weg.textContent='Löschen';
      weg.addEventListener('click',function(){
        notizen=notizen.filter(function(m){ return m!==n; });
        fertig('Notiz gelöscht.');
      });
      li.append(ort,text,weg);
      return li;
    }));
    if(window.Highlight && CSS.highlights){
      var h=new Highlight();
      notizen.forEach(function(n){
        var r=status(n)==='offen' && finde(n);
        if(r) h.add(r);
      });
      CSS.highlights.set('notiz',h);
    }
    beschrifte();
  }
  function beschrifte(){
    var offen=notizen.filter(function(n){ return status(n)==='offen'; }).length;
    knopf.textContent = !feld.open && auswahl ? '+ Notiz' : 'Notizen'+(offen ? ' ('+offen+')' : '');
  }
  function fertig(text){
    meldung.textContent = sichern() ? text
      : text+' Dieser Browser speichert nicht: Exportiere, bevor du die Seite schließt.';
    zeige();
  }

  document.addEventListener('selectionchange',function(){
    if(feld.contains(document.activeElement) && feld.open) return;
    auswahl=lies(); beschrifte();
  });
  // Der Klick auf den Knopf soll die Auswahl im Text nicht aufheben.
  knopf.addEventListener('mousedown',function(e){ e.preventDefault(); });
  feld.addEventListener('toggle',function(){
    if(feld.open){
      stelle=auswahl;
      zitatfeld.hidden=!stelle; zitatfeld.textContent=stelle ? stelle.zitat : '';
      wahl.disabled=!!stelle;
      var oben=koepfe.filter(function(k){ return k.getBoundingClientRect().top<innerHeight/2; });
      wahl.value=stelle ? stelle.abschnitt : (oben.pop()||koepfe[0]).id;
      eingabe.focus();
    }
    beschrifte();
  });
  form.addEventListener('submit',function(e){
    e.preventDefault();
    var notiz=eingabe.value.trim();
    if(!notiz && !stelle){ meldung.textContent='Schreib zuerst eine Notiz.'; return; }
    var zufall=Array.from(crypto.getRandomValues(new Uint8Array(6)),function(b){
      return b.toString(16).padStart(2,'0'); }).join('');
    notizen.push(Object.assign({id:'n-'+zufall, laenge:daten.laenge, stand:daten.stand,
      abschnitt:wahl.value, zitat:'', davor:'', danach:''}, stelle,
      {notiz:notiz, zeit:new Date().toISOString()}));
    eingabe.value=''; stelle=auswahl=null; zitatfeld.hidden=true; wahl.disabled=false;
    getSelection().removeAllRanges();
    fertig('Gespeichert. Exportiere die Notizen, wenn du fertig bist.');
  });

  feld.querySelector('.export').addEventListener('click',function(){
    var offen=notizen.filter(function(n){ return status(n)==='offen'; });
    if(!offen.length){ meldung.textContent='Keine offenen Notizen.'; return; }
    var a=document.createElement('a'), url=URL.createObjectURL(new Blob([JSON.stringify(
      {format:'lernblatt-notizen', version:1, fach:daten.fach, notizen:offen},null,1)],
      {type:'application/json'}));
    a.href=url; a.download='Notizen_'+daten.fach+'_'+daten.laenge+'.json';
    a.click();
    setTimeout(function(){ URL.revokeObjectURL(url); },1000);
    meldung.textContent=offen.length+' Notizen exportiert, siehe Downloads.';
  });
  feld.querySelector('.import').addEventListener('click',function(){ datei.click(); });
  datei.addEventListener('change',function(){
    var f=datei.files[0];
    datei.value='';
    if(!f) return;
    f.text().then(function(t){
      var d=JSON.parse(t);
      if(d.format!=='lernblatt-notizen' || d.version!==1 || d.fach!==daten.fach ||
         !d.notizen.every(gueltig)) throw 0;
      var neu=d.notizen.filter(function(n){
        return !notizen.some(function(m){ return m.id===n.id; }); });
      notizen=notizen.concat(neu);
      fertig(neu.length+' Notizen importiert.');
    }).catch(function(){ meldung.textContent='Die Datei passt nicht zu diesem Lernblatt.'; });
  });

  notizen=laden();
  zeige();
})();
