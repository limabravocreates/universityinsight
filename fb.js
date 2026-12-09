(function(){
var KEY='1a095ae7-0166-443c-9042-d09952a95a33',URL_='https://api.web3forms.com/submit',type='';
function g(id){return document.getElementById(id)}
function ctx(){var o={view:'',provider:''};try{o.view={lead:'Sector view',share:'University view',screen:'Prospect screener'}[bd.mode]||bd.mode;if(bd.mode!=='lead')o.provider=D.prov[bd.sel].n}catch(e){}return o}
var b=document.createElement('button');b.id='fbb';b.type='button';b.textContent='Feedback';b.setAttribute('aria-haspopup','dialog');document.body.appendChild(b);
var ov=document.createElement('div');ov.id='fbo';document.body.appendChild(ov);
var p=document.createElement('div');p.id='fbp';p.setAttribute('role','dialog');p.setAttribute('aria-label','Send feedback');document.body.appendChild(p);
function form(){p.innerHTML='<button class="fbx" type="button" aria-label="Close">\u00d7</button><h2>Your feedback</h2><div class="cap" style="margin:0">It takes about 20 seconds.</div><div class="fbt" role="group" aria-label="Type of feedback"><button type="button" data-t="Useful">Useful</button><button type="button" data-t="Not useful">Not useful</button><button type="button" data-t="I have an idea">I have an idea</button></div><label for="fbm">What would you like to tell us?</label><textarea id="fbm" maxlength="2000" placeholder="One or two sentences is plenty"></textarea><label for="fbe">Your email, only if you would like a reply (optional)</label><input id="fbe" type="email" autocomplete="email" placeholder="name@example.com"><input class="fbh" type="checkbox" id="fbc" tabindex="-1" autocomplete="off" aria-hidden="true"><div class="fbe" id="fber" role="alert"></div><button class="fbs" id="fbs" type="button">Send feedback</button><p class="fbn">Your comment and the view you were looking at go to the site owner to improve this tool. Your email, if given, is used only to reply.</p>';
p.querySelector('.fbx').onclick=close;
p.querySelectorAll('.fbt button').forEach(function(x){x.onclick=function(){type=x.dataset.t;p.querySelectorAll('.fbt button').forEach(function(y){y.classList.toggle('on',y===x)})}});
g('fbs').onclick=send}
function open_(){type='';form();ov.style.display='block';p.style.display='block';g('fbm').focus()}
function close(){ov.style.display='none';p.style.display='none';b.focus()}
ov.onclick=close;document.addEventListener('keydown',function(e){if(e.key==='Escape'&&p.style.display==='block')close()});b.onclick=open_;
function send(){var m=g('fbm').value.trim(),em=g('fbe').value.trim(),er=g('fber');er.textContent='';
if(!type&&!m){er.textContent='Please pick an option or write a short note.';return}
if(em&&!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(em)){er.textContent='This email address does not look right. Please check it or leave it blank.';return}
var c=ctx(),s=g('fbs');s.disabled=true;s.textContent='Sending...';
var body={access_key:KEY,subject:'[UI feedback] '+(type||'Comment')+(c.provider?' - '+c.provider:''),from_name:'University Insight feedback',type:type||'(none chosen)',message:m||'(no text)',view:c.view,provider:c.provider,screen_width:String(window.innerWidth),page:location.href.split('#')[0],botcheck:g('fbc').checked};
if(em){body.email=em;body.reply_to_given='yes'}
fetch(URL_,{method:'POST',headers:{'Content-Type':'application/json',Accept:'application/json'},body:JSON.stringify(body)}).then(function(r){return r.json()}).then(function(j){if(!j.success)throw 0;p.innerHTML='<button class="fbx" type="button" aria-label="Close">\u00d7</button><h2>Thank you</h2><p>Your feedback has been received.'+(em?' If it needs a reply, you will hear back by email.':'')+'</p><button class="fbs" type="button" id="fbd">Done</button>';p.querySelector('.fbx').onclick=close;g('fbd').onclick=close;setTimeout(function(){if(p.style.display==='block'&&g('fbd'))close()},6000)}).catch(function(){s.disabled=false;s.textContent='Send feedback';er.textContent='Your message did not send. Please try again in a moment.'})}
})();
