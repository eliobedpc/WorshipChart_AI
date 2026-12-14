/* Submit unsaved chart to a native browser print view, without server storage. */
$('print-preview').addEventListener('click', () => {
  updateNumbers();
  if (!chart || chart.beats.some(b => b.number === 'INVALID')) return status('Correct invalid chords first.');
  readChart();
  const payload = JSON.parse(JSON.stringify(chart));
  // Reuse the same transposition requested in the normal export controls.
  const shift = Number($('transpose').value) || 0;
  if (!Number.isInteger(shift) || shift < -11 || shift > 11) return status('Transposition must be -11 through 11.');
  if (shift) {
    const names=['C','C#','D','D#','E','F','F#','G','G#','A','A#','B'];
    const stepRoot = n => names[(pcs[n]+shift+120)%12];
    payload.key=stepRoot(payload.key.split(' ')[0])+' '+payload.key.split(' ')[1];
    payload.beats.forEach(x=>{
      const m=x.chord.match(/^([A-G](?:#|b)?)(m7|maj7|sus4|sus2|add9|m|7|dim|aug)?(?:\/([A-G](?:#|b)?))?$/);
      if(m)x.chord=stepRoot(m[1])+(m[2]||'')+(m[3]?'/'+stepRoot(m[3]):'');
    });
  }
  const form=document.createElement('form');
  form.action='/api/print-preview';form.method='POST';form.target='_blank';form.hidden=true;
  const input=document.createElement('input'); input.type='hidden';input.name='chart';input.value=JSON.stringify(payload);
  form.append(input);document.body.append(form);form.submit();form.remove();
  status('Opening printable chart in a new tab. Use Print / Save as PDF if desired.');
});
