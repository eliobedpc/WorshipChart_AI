let chart=null;const $=id=>document.getElementById(id);const notes=['C','C#','Db','D','D#','Eb','E','F','F#','Gb','G','G#','Ab','A','A#','Bb','B'];
for(const root of notes)for(const mode of ['major','minor']){const opt=document.createElement('option');opt.value=`${root} ${mode}`;opt.textContent=opt.value;$('key').append(opt)}
function status(s){$('message').textContent=s}
function readChart(){if(!chart)return;chart.title=$('title').value;chart.key=$('key').value;}
function display(){if(!chart)return;$('chart-id').textContent=chart.id;$('meta').textContent=`${chart.bpm} BPM · ${chart.time_signature||chart.beats_per_bar+'/4'} · ${chart.duration}s · ${chart.method} · ${chart.beats.length} grid cells`;renderKeyGuide();
 const tbody=$('rows');tbody.textContent='';for(const b of chart.beats){const tr=document.createElement('tr');const values=[b.bar,b.beat,b.start.toFixed(1)+'s'];for(const val of values){const td=document.createElement('td');td.textContent=val;tr.append(td)}
 const chord=document.createElement('td');const ci=document.createElement('input');ci.value=b.chord;ci.className='chord';ci.setAttribute('aria-label',`Chord at bar ${b.bar} beat ${b.beat}`);ci.addEventListener('change',()=>{b.chord=ci.value.trim();updateNumbers()});chord.append(ci);tr.append(chord);
 const number=document.createElement('td');number.className='number';number.textContent=b.number||'';tr.append(number);
 const section=document.createElement('td');const si=document.createElement('input');si.value=b.section||'';si.placeholder=b.beat===1?'Verse / Chorus / Bridge':'';si.addEventListener('change',()=>b.section=si.value.slice(0,50));section.append(si);tr.append(section);
 const match=document.createElement('td');match.textContent=(typeof b.score==='number'?b.score.toFixed(2):'—');tr.append(match);tbody.append(tr)}updateNumbers()}
// Nashville conversion on the client supports major/minor triads, 7, maj7, m7, sus, add9 and slash chords.
const pcs={C:0,'C#':1,Db:1,D:2,'D#':3,Eb:3,E:4,F:5,'F#':6,Gb:6,G:7,'G#':8,Ab:8,A:9,'A#':10,Bb:10,B:11};const degrees=['1','b2','2','b3','3','4','#4','5','b6','6','b7','7'];
function numberOf(chord,key){if(chord==='N'||chord==='?')return chord;const m=chord.match(/^([A-G](?:#|b)?)(m7|maj7|sus4|sus2|add9|m|7|dim|aug)?(?:\/([A-G](?:#|b)?))?$/);if(!m)return 'INVALID';const tonic=pcs[key.split(' ')[0]];const root=degrees[(pcs[m[1]]-tonic+12)%12];return root+(m[2]||'')+(m[3]?'/'+degrees[(pcs[m[3]]-tonic+12)%12]:'')}
function updateNumbers(){if(!chart)return;readChart();let cells=$('rows').rows;for(let i=0;i<cells.length;i++){const b=chart.beats[i];b.number=numberOf(b.chord,chart.key);cells[i].cells[4].textContent=b.number;cells[i].classList.toggle('invalid',b.number==='INVALID');cells[i].cells[3].querySelector('input').classList.toggle('invalid-input',b.number==='INVALID')} }
$('upload').addEventListener('submit',async e=>{e.preventDefault();const f=$('audio').files[0];if(!f)return;const data=new FormData();data.append('audio',f);data.append('bpm',$('bpm').value);data.append('meter',$('meter').value);data.append('backend',$('backend').value);$('analyze').disabled=true;status('Analyzing audio… CPU processing can take some time.');try{const r=await fetch('/api/analyze',{method:'POST',body:data});const v=await r.json();if(!r.ok)throw Error(v.error||'Analysis failed');chart=v;$('editor').hidden=false;$('title').value=v.title;$('key').value=v.key;display();status('Analysis complete. Review all changes before use.')}catch(err){status(err.message)}finally{$('analyze').disabled=false}});
$('key').addEventListener('change',()=>{updateNumbers();renderKeyGuide()});$('title').addEventListener('change',readChart);$('view').addEventListener('change',()=>{document.body.classList.toggle('numbers-view',$('view').value==='nashville')});
$('save').addEventListener('click',async()=>{updateNumbers();if(!chart)return;if(chart.beats.some(b=>b.number==='INVALID'))return status('Fix invalid chord spellings first.');const r=await fetch('/api/save',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(chart)});status(r.ok?(await r.json()).persistent?'Chart saved in PostgreSQL.':'Chart saved temporarily. Download JSON to keep it.':'Save failed: '+(await r.json()).error)});
// For exports, transposition is done in the server. It is applied to a copy.
document.querySelectorAll('[data-format]').forEach(b=>b.addEventListener('click',async()=>{updateNumbers();if(!chart||chart.beats.some(b=>b.number==='INVALID'))return status('Fix invalid chord spellings first.');let steps=Number($('transpose').value)||0;if(!Number.isInteger(steps)||steps<-11||steps>11)return status('Transposition must be -11 through 11');const payload=JSON.parse(JSON.stringify(chart));if(steps){const names=['C','C#','D','D#','E','F','F#','G','G#','A','A#','B'];const stepRoot=n=>names[(pcs[n]+steps+120)%12];payload.key=stepRoot(payload.key.split(' ')[0])+' '+payload.key.split(' ')[1];payload.beats.forEach(x=>{const m=x.chord.match(/^([A-G](?:#|b)?)(m7|maj7|sus4|sus2|add9|m|7|dim|aug)?(?:\/([A-G](?:#|b)?))?$/);if(m)x.chord=stepRoot(m[1])+(m[2]||'')+(m[3]?'/'+stepRoot(m[3]):'')})}
const format=b.dataset.format;const r=await fetch('/api/export/'+format,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)});if(!r.ok)return status('Export failed: '+(await r.json()).error);const blob=await r.blob(),url=URL.createObjectURL(blob);const a=document.createElement('a');a.href=url;a.download=`worshipchart-${format}.${format==='csv'?'csv':format==='json'?'json':format.startsWith('chordpro')?'cho':format==='pdf'?'pdf':'txt'}`;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);status('Exported '+format+' successfully.')}));

// Free preview: no heavy ML packages required.
$('demo').addEventListener('click', async () => {
  status('Loading example…');
  try {
    const r = await fetch('/api/demo', {method:'POST'});
    const data = await r.json();
    if (!r.ok) throw new Error(data.error || 'Demo failed');
    chart = data; $('editor').hidden = false;
    $('title').value = data.title; $('key').value = data.key;
    display(); status('Example loaded. Edit chords or export a chart.');
    $('editor').scrollIntoView({behavior:'smooth'});
  } catch(e) {status(e.message)}
});
fetch('/api/config').then(r=>r.json()).then(config=>{
  $('deployment-status').textContent = (config.audio_enabled ? 'Audio transcription enabled.' : 'Free preview: audio transcription disabled; example editor available.') + ' ' + (config.persistent ? 'PostgreSQL chart storage enabled.' : 'Changes are temporary: export JSON to keep your work.');
  if (!config.audio_enabled) {
    $('analyze').disabled=true;
    $('analyze').title='Enable CPU audio processing in Render and install requirements-audio.txt';
  }
}).catch(()=>{});

$('open-chart').addEventListener('click', async () => {
  const id = $('open-id').value.trim();
  if (!/^[0-9a-f]{32}$/.test(id)) return status('Enter a valid 32-character chart ID.');
  try {
    const r=await fetch('/api/chart/'+id); const data=await r.json();
    if(!r.ok) throw new Error(data.error || 'Unable to load chart');
    chart=data; $('editor').hidden=false; $('title').value=data.title; $('key').value=data.key;
    display(); status('Saved chart opened.');
    $('editor').scrollIntoView({behavior:'smooth'});
  } catch(e){status(e.message)}
});

// Key signature and diatonic harmony reference; never limits entered chords.
let guideRequest=0;
async function renderKeyGuide(){
  if(!chart)return;
  const req=++guideRequest, key=chart.key;
  try{
    const resp=await fetch('/api/theory/key-guide?key='+encodeURIComponent(key));
    const data=await resp.json();
    if(req!==guideRequest)return;
    if(!resp.ok)throw new Error(data.error||'Guide unavailable');
    const summary=$('signature-summary'),list=$('diatonic-chords');
    const accidental=data.signature===0?'No sharps or flats':`${Math.abs(data.signature)} ${data.accidental_type}`;
    summary.textContent=`${data.key} · ${accidental} · Scale: ${data.scale.join(' · ')}`;
    list.replaceChildren();
    for(const c of data.diatonic){
      const el=document.createElement('span');el.className='duration-pill';
      el.textContent=`${c.nashville}  ${c.chord}`;list.append(el);
    }
    $('harmony-guidance').textContent=data.guidance;
    $('progression-suggestions').textContent='Common starting progressions: '+data.progressions.map(p=>p.name+' → '+p.chords.join(' · ')).join('   |   ');
  }catch(e){$('signature-summary').textContent='Key guide unavailable: '+e.message;}
}
