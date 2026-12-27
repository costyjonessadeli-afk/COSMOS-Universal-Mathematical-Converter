const form=document.getElementById('convertForm'), input=document.getElementById('pdf'), drop=document.getElementById('dropZone');
const fileName=document.getElementById('fileName'), progress=document.getElementById('progress'), result=document.getElementById('result'), btn=document.getElementById('convertBtn');
input.addEventListener('change',()=>fileName.textContent=input.files[0]?.name||'No file selected');
['dragenter','dragover'].forEach(e=>drop.addEventListener(e,x=>{x.preventDefault();drop.classList.add('drag')}));
['dragleave','drop'].forEach(e=>drop.addEventListener(e,x=>{x.preventDefault();drop.classList.remove('drag')}));
drop.addEventListener('drop',e=>{const f=e.dataTransfer.files[0];if(f&&f.name.toLowerCase().endsWith('.pdf')){const dt=new DataTransfer();dt.items.add(f);input.files=dt.files;fileName.textContent=f.name;}});
form.addEventListener('submit',async e=>{
 e.preventDefault(); if(!input.files.length)return;
 progress.classList.remove('hidden');result.classList.add('hidden');btn.disabled=true;btn.textContent='Converting…';
 const data=new FormData();data.append('pdf',input.files[0]);data.append('mode',document.getElementById('mode').value);data.append('ocr',document.getElementById('ocr').checked?'true':'false');
 try{const r=await fetch('/api/convert',{method:'POST',body:data});const j=await r.json();if(!r.ok)throw new Error(j.error||'Conversion failed');
 const q=j.report;result.innerHTML=`<h3>Conversion completed</h3><p>${q.pages_processed} pages · ${q.images_preserved} images detected · ${q.tables_identified} tables detected · ${q.equations_identified} equations reconstructed as Word equations.</p><a class="download" href="${j.download_url}">Download ${j.filename} ↓</a>${q.warnings?.length?`<p><b>Review notes</b><br>${q.warnings.map(x=>'• '+escapeHtml(x)).join('<br>')}</p>`:''}`;
 result.classList.remove('hidden');
 }catch(err){result.innerHTML=`<h3>Conversion could not be completed</h3><p>${escapeHtml(err.message)}</p>`;result.classList.remove('hidden');}
 finally{progress.classList.add('hidden');btn.disabled=false;btn.innerHTML='Convert PDF to Word <span>→</span>';}
});
function escapeHtml(s){return String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));}
