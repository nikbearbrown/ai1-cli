(()=>{
const slides=[...document.querySelectorAll('.slide')], $=id=>document.getElementById(id);
if(!slides.length)return;
let current=0,reveal=0;
const steps=()=>[...slides[current].querySelectorAll('.step')];
const max=()=>steps().length;
const focus=()=>slides[current].querySelector('h1,h2').focus({preventScroll:true});
function draw(move=false){
 slides.forEach((s,i)=>{s.classList.toggle('active',i===current);s.setAttribute('aria-hidden',String(i!==current));if(i!==current)s.querySelectorAll('.step').forEach(f=>f.dataset.hidden='true')});
 steps().forEach((s,i)=>{s.dataset.hidden=String(i>=reveal);s.setAttribute('aria-hidden',String(i>=reveal))});
 $('status').textContent=(current+1)+' / '+slides.length+(max()?' · reveal '+reveal+' / '+max():'');
 $('progress').max=slides.length;$('progress').value=current+1;$('jump').value=current;
 $('back').disabled=current===0&&reveal===0;$('next').disabled=current===slides.length-1&&reveal===max();
 $('notes').textContent=slides[current].dataset.notes;
 if(move)focus();
}
function go(index){current=Math.min(slides.length-1,Math.max(0,index));reveal=0;draw(true)}
function forward(){if(reveal<max()){reveal++;draw()}else if(current<slides.length-1)go(current+1)}
function back(){if(reveal){reveal--;draw()}else if(current>0){current--;reveal=max();draw(true)}}
slides.forEach((s,i)=>{const o=new Option((i+1)+'. '+s.dataset.title,i);$('jump').add(o)});
$('next').addEventListener('click',forward);$('back').addEventListener('click',back);
$('jump').addEventListener('change',e=>go(Number(e.target.value)));
$('toggle').addEventListener('click',()=>{$('notes').hidden=!$('notes').hidden;$('toggle').setAttribute('aria-expanded',String(!$('notes').hidden))});
$('full').addEventListener('click',()=>{if(document.fullscreenElement)document.exitFullscreen().catch(()=>{});else if(document.documentElement.requestFullscreen)document.documentElement.requestFullscreen().catch(()=>{})});
document.addEventListener('keydown',e=>{if(e.altKey||e.metaKey||e.ctrlKey||/^(INPUT|SELECT|TEXTAREA|BUTTON|A)$/.test(e.target.tagName))return;
if(['ArrowRight','PageDown',' '].includes(e.key)){e.preventDefault();forward()}
if(['ArrowLeft','PageUp'].includes(e.key)){e.preventDefault();back()}
if(e.key==='Home'){e.preventDefault();go(0)}if(e.key==='End'){e.preventDefault();go(slides.length-1)}
if(e.key.toLowerCase()==='n')$('toggle').click()
});
document.documentElement.classList.add('js');draw();
})();
