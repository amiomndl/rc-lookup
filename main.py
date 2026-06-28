from fastapi import FastAPI, Query
from fastapi.responses import HTMLResponse
from fastapi.middleware.cors import CORSMiddleware
import httpx, uuid, os

app = FastAPI()
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

CF_CLIENT_ID     = os.getenv("CF_CLIENT_ID", "CF1036793D90KD40141OC73DNOD3G")
CF_CLIENT_SECRET = os.getenv("CF_CLIENT_SECRET", "cfsk_ma_prod_6657fa694ab51edc5a512b8f07e77ad5_adf2815f")
CF_API_URL       = "https://api.cashfree.com/verification/vehicle-rc"

HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>RC Lookup — Cashfree SecureID</title>
<style>
  *{box-sizing:border-box;margin:0;padding:0}
  body{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;background:#f4f4f2;color:#1a1a18;min-height:100vh;padding:2rem 1rem;display:flex;justify-content:center}
  .wrap{width:100%;max-width:620px}
  h1{font-size:18px;font-weight:500;margin-bottom:4px}
  .sub{font-size:13px;color:#666;margin-bottom:1.5rem}
  .search-card{background:#fff;border-radius:12px;border:0.5px solid #ddd;padding:1.25rem;margin-bottom:16px}
  label{font-size:13px;color:#555;display:block;margin-bottom:4px}
  input[type=text]{width:100%;padding:8px 12px;border:0.5px solid #ccc;border-radius:8px;font-size:14px;outline:none;height:36px;background:#fff;color:#1a1a18}
  input[type=text]:focus{border-color:#378add;box-shadow:0 0 0 3px rgba(55,138,221,.15)}
  .row{display:flex;gap:10px;align-items:flex-end}
  button{height:36px;padding:0 20px;background:#fff;border:0.5px solid #aaa;border-radius:8px;font-size:14px;cursor:pointer;display:flex;align-items:center;gap:6px;white-space:nowrap;color:#1a1a18}
  button:hover{background:#f0f0ee}
  button:disabled{opacity:.5;cursor:not-allowed}
  .spinner{display:none;width:14px;height:14px;border:2px solid #ddd;border-top-color:#378add;border-radius:50%;animation:sp .7s linear infinite}
  @keyframes sp{to{transform:rotate(360deg)}}
  .err{background:#fff0f0;border:0.5px solid #f09595;border-radius:8px;padding:10px 14px;color:#a32d2d;font-size:13px;margin-bottom:12px;display:none}
  .card{background:#fff;border-radius:12px;border:0.5px solid #ddd;padding:1.25rem;margin-bottom:12px}
  .profile-row{display:flex;align-items:center;gap:12px;margin-bottom:12px}
  .avatar{width:48px;height:48px;border-radius:50%;background:#e6f1fb;display:flex;align-items:center;justify-content:center;font-size:15px;font-weight:500;color:#185fa5;flex-shrink:0}
  .profile-name{font-size:17px;font-weight:500;color:#1a1a18}
  .profile-sub{font-size:13px;color:#666;margin-top:2px}
  .badges{margin-left:auto;display:flex;flex-direction:column;align-items:flex-end;gap:5px}
  .badge{display:inline-flex;align-items:center;gap:4px;padding:3px 10px;border-radius:999px;font-size:12px;font-weight:500}
  .ok{background:#eaf3de;color:#3b6d11}
  .warn{background:#faeeda;color:#854f0b}
  .neutral{background:#f1efe8;color:#5f5e5a;border:0.5px solid #d3d1c7}
  .address-row{font-size:12px;color:#888;margin-bottom:14px;line-height:1.6}
  .grid2{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-bottom:12px}
  .metric{background:#f4f4f2;border-radius:8px;padding:12px 14px}
  .metric-label{font-size:12px;color:#888;margin-bottom:4px}
  .metric-val{font-size:15px;font-weight:500;color:#1a1a18}
  .sec{font-size:10px;font-weight:600;color:#aaa;letter-spacing:.07em;text-transform:uppercase;margin-bottom:6px}
  .fr{display:flex;justify-content:space-between;align-items:flex-start;padding:7px 0;border-bottom:0.5px solid #f0f0ee;font-size:13.5px}
  .fr:last-child{border-bottom:none}
  .fk{color:#666;flex-shrink:0;margin-right:16px}
  .fv{color:#1a1a18;font-weight:500;text-align:right;word-break:break-word;max-width:60%}
  .fv-ok{color:#3b6d11}
  .fv-warn{color:#854f0b}
  .fv-muted{color:#aaa;font-weight:400}
  #results{display:none}
</style>
</head>
<body>
<div class="wrap">
  <h1>Vehicle RC lookup</h1>
  <p class="sub">Cashfree SecureID</p>
  <div class="search-card">
    <div class="row">
      <div style="flex:1">
        <label>Registration number</label>
        <input type="text" id="reg" value="" placeholder="e.g. DL8CAT2020" style="text-transform:uppercase;letter-spacing:.05em"/>
      </div>
      <button id="btn" onclick="lookup()" style="margin-top:18px">
        🔍 Look up <div class="spinner" id="spin"></div>
      </button>
    </div>
  </div>
  <div class="err" id="err"></div>
  <div id="results"></div>
</div>
<script>
function fmt(d){
  if(!d)return'—';
  const p=d.split(/[-\/]/);
  if(p.length===3){const m=['','Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
  if(p[0].length===4)return p[2]+' '+m[+p[1]]+' '+p[0];
  if(p[2].length===4)return p[0]+' '+m[+p[1]]+' '+p[2];}return d;}
function initials(n){if(!n)return'?';return n.trim().split(/\s+/).slice(0,2).map(w=>w[0]).join('').toUpperCase();}
function v(val,cls){if(!val||val==='null'||val==='')return'<span class="fv fv-muted">—</span>';return'<span class="fv'+(cls?' '+cls:'')+'">'+(val)+'</span>';}
function render(d){
  const reg=d.reg_no||d.vehicle_number||'';
  const owner=d.owner||'';
  const status=d.status||'VALID';
  const rcStatus=d.rc_status||'';
  const addr=d.present_address||'';
  const pincode=d.split_present_address&&d.split_present_address.pincode?d.split_present_address.pincode:'';
  const addrFull=addr+(pincode?' — '+pincode:'');
  const isNoc=rcStatus.toLowerCase().includes('noc');
  const isBlacklisted=d.blacklist_status&&d.blacklist_status.trim()!=='';
  let html='';
  html+='<div class="card"><div class="profile-row">';
  html+='<div class="avatar">'+initials(owner)+'</div>';
  html+='<div><div class="profile-name">'+(owner||'—')+'</div>';
  html+='<div class="profile-sub">'+reg+' &nbsp;·&nbsp; Owner '+(d.owner_count||'1')+' of '+(d.owner_count||'1')+'</div></div>';
  html+='<div class="badges"><span class="badge ok">✓ '+status+'</span>';
  if(isNoc)html+='<span class="badge warn">△ NOC issued</span>';
  if(isBlacklisted)html+='<span class="badge" style="background:#fff0f0;color:#a32d2d">⚠ Blacklisted</span>';
  if(!isNoc&&!isBlacklisted)html+='<span class="badge neutral">Clear</span>';
  html+='</div></div>';
  if(addrFull)html+='<div class="address-row">📍 '+addrFull+'</div>';
  html+='</div>';
  html+='<div class="grid2">';
  html+='<div class="metric"><div class="metric-label">RC valid upto</div><div class="metric-val">'+fmt(d.rc_expiry_date)+'</div></div>';
  html+='<div class="metric"><div class="metric-label">Insurance upto</div><div class="metric-val">'+fmt(d.vehicle_insurance_upto)+'</div></div>';
  html+='<div class="metric"><div class="metric-label">Tax upto</div><div class="metric-val">'+fmt(d.vehicle_tax_upto)+'</div></div>';
  html+='<div class="metric"><div class="metric-label">PUC upto</div><div class="metric-val">'+fmt(d.pucc_upto)+'</div></div>';
  html+='</div>';
  html+='<div class="card"><div class="sec">Vehicle details</div>';
  html+='<div class="fr"><span class="fk">Make & model</span>'+v(d.vehicle_manufacturer_name?(d.vehicle_manufacturer_name+' '+(d.model||'')):d.model)+'</div>';
  html+='<div class="fr"><span class="fk">Color</span>'+v(d.vehicle_colour)+'</div>';
  html+='<div class="fr"><span class="fk">Fuel type</span>'+v(d.type)+'</div>';
  html+='<div class="fr"><span class="fk">Body type</span>'+v(d.body_type)+'</div>';
  html+='<div class="fr"><span class="fk">Vehicle class</span>'+v(d.class)+'</div>';
  html+='<div class="fr"><span class="fk">Emission norms</span>'+v(d.norms_type)+'</div>';
  html+='<div class="fr"><span class="fk">Manufactured</span>'+v(d.vehicle_manufacturing_month_year)+'</div>';
  html+='<div class="fr"><span class="fk">Cylinders</span>'+v(d.vehicle_cylinders_no)+'</div>';
  html+='<div class="fr"><span class="fk">Engine capacity</span>'+v(d.vehicle_cubic_capacity?parseFloat(d.vehicle_cubic_capacity).toFixed(0)+' cc':null)+'</div>';
  html+='<div class="fr"><span class="fk">Seating capacity</span>'+v(d.vehicle_seat_capacity)+'</div>';
  html+='<div class="fr"><span class="fk">Gross weight</span>'+v(d.gross_vehicle_weight?d.gross_vehicle_weight+' kg':null)+'</div>';
  html+='<div class="fr"><span class="fk">Unladen weight</span>'+v(d.unladen_weight?d.unladen_weight+' kg':null)+'</div>';
  html+='<div class="fr"><span class="fk">Wheelbase</span>'+v(d.wheelbase?d.wheelbase+' mm':null)+'</div>';
  html+='</div>';
  html+='<div class="card"><div class="sec">Registration details</div>';
  html+='<div class="fr"><span class="fk">Registration no.</span>'+v(reg)+'</div>';
  html+='<div class="fr"><span class="fk">Registration date</span>'+v(fmt(d.reg_date))+'</div>';
  html+='<div class="fr"><span class="fk">RTO</span>'+v(d.reg_authority)+'</div>';
  html+='<div class="fr"><span class="fk">Chassis no.</span>'+v(d.chassis)+'</div>';
  html+='<div class="fr"><span class="fk">Engine no.</span>'+v(d.engine)+'</div>';
  html+='<div class="fr"><span class="fk">RC status</span>'+v(rcStatus,isNoc?'fv-warn':'fv-ok')+'</div>';
  html+='<div class="fr"><span class="fk">Commercial use</span>'+v(d.is_commercial?'Yes':'No')+'</div>';
  html+='<div class="fr"><span class="fk">Financer</span>'+v(d.rc_financer,'fv-muted')+'</div>';
  html+='<div class="fr"><span class="fk">Blacklist status</span>'+v(isBlacklisted?d.blacklist_status:'Clear',isBlacklisted?'':'fv-ok')+'</div>';
  html+='</div>';
  html+='<div class="card"><div class="sec">Insurance</div>';
  html+='<div class="fr"><span class="fk">Company</span>'+v(d.vehicle_insurance_company_name)+'</div>';
  html+='<div class="fr"><span class="fk">Policy no.</span>'+v(d.vehicle_insurance_policy_number)+'</div>';
  html+='<div class="fr"><span class="fk">Valid upto</span>'+v(fmt(d.vehicle_insurance_upto))+'</div>';
  html+='</div>';
  html+='<div class="card"><div class="sec">PUC</div>';
  html+='<div class="fr"><span class="fk">PUC number</span>'+v(d.pucc_number)+'</div>';
  html+='<div class="fr"><span class="fk">Valid upto</span>'+v(fmt(d.pucc_upto))+'</div>';
  html+='</div>';
  document.getElementById('results').innerHTML=html;
  document.getElementById('results').style.display='block';
}
async function lookup(){
  const reg=document.getElementById('reg').value.trim().toUpperCase();
  const btn=document.getElementById('btn');
  const spin=document.getElementById('spin');
  document.getElementById('err').style.display='none';
  document.getElementById('results').style.display='none';
  if(!reg){showErr('Enter a registration number.');return;}
  btn.disabled=true;spin.style.display='block';
  try{
    const r=await fetch('/lookup?reg='+encodeURIComponent(reg));
    const d=await r.json();
    if(d.error||d.type==='validation_error'||d.type==='authentication_error'){showErr(d.message||d.error||JSON.stringify(d));return;}
    render(d);
  }catch(e){showErr('Error: '+e.message);}
  finally{btn.disabled=false;spin.style.display='none';}
}
function showErr(m){const e=document.getElementById('err');e.textContent=m;e.style.display='block';}
document.getElementById('reg').addEventListener('input',function(){this.value=this.value.toUpperCase();});
document.getElementById('reg').addEventListener('keydown',e=>{if(e.key==='Enter')lookup();});
</script>
</body>
</html>"""

@app.get("/", response_class=HTMLResponse)
async def home():
    return HTML

@app.get("/lookup")
async def lookup(reg: str = Query(...)):
    reg = reg.strip().upper()
    vid = "VRC_" + uuid.uuid4().hex[:10].upper()
    async with httpx.AsyncClient(timeout=15) as client:
        resp = await client.post(
            CF_API_URL,
            json={"verification_id": vid, "vehicle_number": reg},
            headers={
                "Content-Type": "application/json",
                "x-client-id": CF_CLIENT_ID,
                "x-client-secret": CF_CLIENT_SECRET,
                "x-api-version": "2023-08-01",
            }
        )
    return resp.json()
