const input=document.getElementById('pdf-input'), drop=document.getElementById('dropzone'), name=document.getElementById('file-name'), form=document.getElementById('convert-form');
if(input){
 const showFiles=()=>{const files=Array.from(input.files||[]);name.textContent=files.length?`${files.length} PDF file(s): ${files.map(f=>f.name).join(', ')}`:'No files selected';};
 input.addEventListener('change',showFiles);
 ['dragenter','dragover'].forEach(e=>drop.addEventListener(e,ev=>{ev.preventDefault();drop.classList.add('dragover')}));
 ['dragleave','drop'].forEach(e=>drop.addEventListener(e,ev=>{ev.preventDefault();drop.classList.remove('dragover')}));
 drop.addEventListener('drop',ev=>{const files=Array.from(ev.dataTransfer.files).filter(f=>f.name.toLowerCase().endsWith('.pdf'));if(files.length){const dt=new DataTransfer();files.forEach(f=>dt.items.add(f));input.files=dt.files;showFiles();}});
 form.addEventListener('submit',()=>{document.getElementById('submit-btn').disabled=true;document.getElementById('submit-btn').textContent='Converting selected PDFs…';document.getElementById('progress-wrap').style.display='block';});
}
