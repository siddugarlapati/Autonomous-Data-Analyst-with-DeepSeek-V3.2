const form=document.querySelector("#form"), source=document.querySelector("#source"), status=document.querySelector("#status"), result=document.querySelector("#result"), button=form.querySelector("button");
function line(parent, text, tag="p"){const el=document.createElement(tag);el.textContent=text;parent.append(el);}
form.addEventListener("submit",async event=>{
 event.preventDefault();button.disabled=true;result.replaceChildren();status.textContent="Profiling…";
 try{
  const res=await fetch("./api/profile",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({csv_text:source.value})});
  const data=await res.json();if(!res.ok)throw new Error(typeof data.detail==="string"?data.detail:"Invalid data");
  status.textContent=data.rows+" rows · "+data.columns.length+" columns";
  for(const c of data.columns){const card=document.createElement("article");card.className="card";line(card,c.name,"h2");line(card,c.kind+" · "+c.missing+" missing · "+c.distinct+" distinct");
   if(c.kind==="numeric") for(const key of ["count","min","max","mean","median"])line(card,key+": "+Number(c[key]).toLocaleString(undefined,{maximumFractionDigits:4})); result.append(card);}
 }catch(e){status.textContent=e.message||"Unable to reach local API";}
 finally{button.disabled=false;}
});