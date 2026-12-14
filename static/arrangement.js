/* Editable beat-grid and lyric word anchors. Shared chart is owned by app.js. */
function groupedBars(){
  const groups=new Map();
  for(const beat of chart.beats){
    if(!groups.has(beat.bar)) groups.set(beat.bar,[]);
    groups.get(beat.bar).push(beat);
  }
  return [...groups.entries()].map(([bar,beats])=>({bar,beats:beats.sort((a,b)=>a.beat-b.beat)}));
}
function changesFor(beats){
  const spans=[];
  for(const b of beats){
    const prev=spans[spans.length-1];
    if(prev&&prev.chord===b.chord){prev.count++;}
    else spans.push({chord:b.chord,beat:b.beat,count:1,number:b.number});
  }
  return spans;
}
function lyricEntry(bar){
  chart.lyrics ||= [];
  let line=chart.lyrics.find(x=>x.bar===bar);
  if(!line){line={bar,text:'',anchors:[]};chart.lyrics.push(line)}
  return line;
}
function node(tag,cls,text){const e=document.createElement(tag);if(cls)e.className=cls;if(text!==undefined)e.textContent=text;return e}
function renderMusician(){
  if(!chart)return;
  const bars=$('bar-cards'),lyrics=$('lyric-cards');bars.replaceChildren();lyrics.replaceChildren();
  const mode=$('view').value;const time=chart.time_signature||chart.beats_per_bar+'/4'; const unit=time.endsWith('/8')?'eighth-note units':time.endsWith('/2')?'half-note beats':'quarter-note beats';
  for(const {bar,beats} of groupedBars()){
    const spans=changesFor(beats);const m=node('article','measure-card');
    const head=node('div','measure-heading');head.append(node('strong','',`Bar ${bar}`),node('span','',`${time} · ${beats.find(b=>b.section)?.section||''}`));m.append(head);
    const strip=node('div','beat-strip');
    for(const b of beats){
      const chip=node('button','beat-chip',mode==='nashville'?b.number||b.chord:b.chord);
      chip.type='button';chip.title=`Bar ${bar}, unit ${b.beat}: click to change chord`;
      chip.setAttribute('aria-label',chip.title);
      chip.append(node('small','',`Unit ${b.beat}`));
      chip.addEventListener('click',()=>{
        const value=window.prompt(`Chord at bar ${bar}, unit ${b.beat} (e.g. Cmaj7 or Am)`,b.chord);
        if(value===null)return;
        const clean=value.trim();if(!/^([A-G](?:#|b)?)(m7|maj7|sus4|sus2|add9|m|7|dim|aug)?(?:\/[A-G](?:#|b)?)?$/.test(clean)&&!['N','?'].includes(clean)){
          status('Unsupported chord spelling. Example: Cmaj7, Am, D/F#');return;
        }
        b.chord=clean;updateNumbers();display();
      });strip.append(chip);
    }
    m.append(strip);
    const spanline=node('div','measure-summary');for(const sp of spans){
      const name=mode==='nashville'?(sp.number||sp.chord):sp.chord;
      spanline.append(node('span','duration-pill',`${name} · ${sp.count} ${unit} (${sp.beat}–${sp.beat+sp.count-1})`));
    }
    m.append(spanline);bars.append(m);

    const item=lyricEntry(bar);const lc=node('article','lyric-card');
    lc.append(node('strong','',`Bar ${bar}`));
    const input=node('textarea','lyric-input');input.rows=2;input.placeholder='Type lyrics sung during this bar…';input.value=item.text||'';
    input.setAttribute('aria-label',`Lyrics for bar ${bar}`);
    input.addEventListener('change',()=>{item.text=input.value;item.anchors=[];renderMusician()});lc.append(input);
    const tokens=(item.text||'').trim().match(/\S+/g)||[];
    if(tokens.length){
      for(const sp of spans){
        const label=node('label','word-picker',`${sp.chord} · beat ${sp.beat}`);
        const select=node('select');select.append(new Option('Not aligned',''));
        tokens.forEach((word,i)=>select.append(new Option(`${i+1}. ${word}`,String(i))));
        const active=item.anchors.find(x=>x.beat===sp.beat);
        select.value=active?String(active.word_index):'';
        select.addEventListener('change',()=>{
          item.anchors=item.anchors.filter(a=>a.beat!==sp.beat);
          if(select.value!=='')item.anchors.push({beat:sp.beat,word_index:Number(select.value)});
        });label.append(select);lc.append(label);
      }
    }else lc.append(node('p','footnote','No lyrics entered; this bar will export as an instrumental chord cue.'));
    lyrics.append(lc);
  }
}
const originalDisplay=display;
display=function(){originalDisplay();renderMusician();};
const originalUpdateNumbers=updateNumbers;
updateNumbers=function(){originalUpdateNumbers();if(chart)renderMusician();};
$('view').addEventListener('change',renderMusician);
